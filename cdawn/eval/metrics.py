"""Metrics computed ONLY from logged events (docs/02 §4). Used live by the console and post-run by
the batch harness, so a number on screen and a number in the report are the same computation.

Inputs: autonomy-side `events` (what the system knew/did) and judge-side `judge` records (truth).
"""

from __future__ import annotations

import math
from collections import defaultdict

import numpy as np

DISTURBANCE_KINDS = ("uav_failure", "radio_out", "gcs_outage", "battery_fault")


class LiveMetrics:
    """Incremental: feed events/judge records as they arrive; read `summary()` any time."""

    def __init__(self, scoring: dict, types: list[str], deadline_s: float):
        self.prio = {k: float(v) for k, v in scoring["priority"].items()}
        self.match_r = float(scoring["match_radius_m"])
        self.unconf = float(scoring["unconfirmed_credit"])
        self.late = float(scoring["late_credit"])
        self.tau = float(scoring["tau_find_s"])
        self.types = types
        self.deadline = deadline_s
        self.sites: dict[int, dict] = {}            # index -> truth
        self.spawn_t: dict[int, float] = {}
        self.reports: list[dict] = []               # gcs_report events
        self.images: dict[str, dict] = {}           # key -> gcs_image_complete
        self.t_last_topo = None
        self.air_time = 0.0
        self.conn_time = 0.0
        self.down: dict[str, float] = {}            # drone -> outage start
        self.downtime = 0.0
        self.outages = 0
        self.longest = 0.0
        self.reallocs = 0
        self.planned_reallocs = 0
        self.role_log: list[dict] = []
        self.pending: list[dict] = []               # disturbances awaiting recovery
        self.recoveries: list[dict] = []
        self.collisions = 0
        self.geofence = 0
        self.ooc = 0
        self.sep_viol = 0
        self.min_sep = math.inf
        self.longest_sortie = 0.0
        self.overtime = 0
        self.overtime_tolerated = 0
        self.lost_detect: dict[str, float] = {}
        self.t = 0.0

    # ---------------------------------------------------------------- ingest
    def judge(self, r: dict) -> None:
        ev = r["ev"]
        if ev == "site_layout":
            self.sites[r["index"]] = r
        elif ev == "site_spawned":
            self.spawn_t[r["index"]] = r["t"]
        elif ev == "collision":
            self.collisions += 1
        elif ev == "geofence_exit":
            self.geofence += 1
        elif ev == "out_of_charge":
            self.ooc += 1
        elif ev == "separation_violation":
            self.sep_viol += 1
        elif ev == "sortie":
            self.longest_sortie = max(self.longest_sortie, float(r["duration_s"]))
        elif ev == "sortie_overtime":              # 05 W3.2: pad to pad longer than T_MAX_BATTERY
            if r.get("tolerated"):
                self.overtime_tolerated += 1
            else:
                self.overtime += 1

    def event(self, e: dict) -> None:
        ev = e.get("ev")
        t = e.get("t", self.t)
        self.t = max(self.t, t or 0.0)
        if ev == "gcs_report":
            self.reports.append(e)
        elif ev == "gcs_image_complete":
            self.images[e["key"]] = e
        elif ev == "topology":
            if self.t_last_topo is not None:
                dt = t - self.t_last_topo
                air, conn = set(e["airborne"]), set(e["connected"])
                self.air_time += dt * len(air)
                self.conn_time += dt * len(conn & air)
                for n in air - conn:
                    if n not in self.down:
                        self.down[n] = t
                        self.outages += 1
                    self.downtime += dt
                for n in list(self.down):
                    if n in conn or n not in air:
                        self.longest = max(self.longest, t - self.down.pop(n))
            self.t_last_topo = t
        elif ev == "role_change":
            frm, to = e.get("from") or "", e.get("to") or ""
            if frm.startswith("relay") or to.startswith("relay"):
                self.reallocs += 1
                if e.get("planned"):
                    self.planned_reallocs += 1
                self.role_log.append(e)
            for p in self.pending:
                if p["kind"] == "uav_failure" and p.get("task") and to.endswith(p["task"]) and "t_rec" not in p:
                    p["t_rec"] = t
        elif ev == "disturbance" and e.get("kind") in DISTURBANCE_KINDS:
            self.pending.append({"kind": e["kind"], "t0": t, "drone": e.get("drone")})
        elif ev == "drone_lost_detected":
            self.lost_detect[e["drone"]] = t
            for p in self.pending:
                if p.get("drone") == e["drone"] and "t_det" not in p:
                    p["t_det"] = t
                    p["task"] = e.get("last_task")
        elif ev == "battery_fault_detected":
            for p in self.pending:
                if p["kind"] == "battery_fault" and p.get("drone") == e["drone"] and "t_det" not in p:
                    p["t_det"] = t
        elif ev == "disturbance" and e.get("kind") == "gcs_restored":
            for p in self.pending:
                if p["kind"] == "gcs_outage" and "t_det" not in p:
                    p["t_det"] = t
        elif ev == "plan_status":
            for p in list(self.pending):
                if "t_det" in p and "t_rec" not in p and t > p["t_det"]:
                    p["t_rec"] = t                  # the next planning cycle after detection
                if "t_rec" in p:
                    self.recoveries.append({**p, "recovery_s": round(p["t_rec"] - p["t0"], 2),
                                            "detect_s": round(p["t_det"] - p["t0"], 2) if "t_det" in p else None})
                    self.pending.remove(p)
        elif ev == "mission_end":
            if e.get("min_sep_m") is not None:
                self.min_sep = min(self.min_sep, e["min_sep_m"])
            self.safety_interventions = e.get("safety_interventions")     # brief B02 step 3
            self.safety_interventions_acting = e.get("safety_interventions_acting")
            home = e.get("home")
            self.all_home = None if home is None else all(home.values())

    # ---------------------------------------------------------------- scoring
    def match(self) -> list[dict]:
        """Greedy match of GCS reports to truth: by marker id when given, else nearest same-class site."""
        used: set[int] = set()
        out = []
        thermal_types = {"survivor", "signal_fire"}
        struct_types = {"wreckage", "tent", "crate"}
        by_id = {s["marker_id"]: i for i, s in self.sites.items()}
        for r in sorted(self.reports, key=lambda r: r["t"]):
            idx = None
            if r.get("marker_id") is not None and r["marker_id"] in by_id:
                idx = by_id[r["marker_id"]]
                if idx in used:
                    idx = None
                else:
                    s = self.sites[idx]
                    if math.dist(s["xy"], r["xy"]) > self.match_r:
                        out.append({**r, "match": None, "why": "position_error",
                                    "err_m": round(math.dist(s["xy"], r["xy"]), 2)})
                        continue
            else:
                cls = thermal_types if r.get("type_class") == "thermal" else struct_types
                cands = [(math.dist(s["xy"], r["xy"]), i) for i, s in self.sites.items()
                         if i not in used and s["type"] in cls and i in self.spawn_t]
                cands = [c for c in cands if c[0] <= self.match_r]
                idx = min(cands)[1] if cands else None
            if idx is None:
                out.append({**r, "match": None, "why": "no_site"})
                continue
            used.add(idx)
            s = self.sites[idx]
            img = self.images.get(r["key"])
            lat = img["latency_s"] if img else None
            out.append({**r, "match": idx, "type": s["type"], "err_m": round(math.dist(s["xy"], r["xy"]), 2),
                        "spawn_t": self.spawn_t.get(idx), "img_latency_s": lat,
                        "in_deadline": bool(lat is not None and lat <= self.deadline)})
        return out

    def summary(self) -> dict:
        m = self.match()
        hits = [x for x in m if x.get("match") is not None]
        spawned = [i for i in self.spawn_t]
        w_all = sum(self.prio.get(self.sites[i]["type"], 1.0) for i in spawned) or 1.0
        score = 0.0
        for h in hits:
            w = self.prio.get(h["type"], 1.0)
            f = math.exp(-max(h["t_detect"] - (h["spawn_t"] or 0.0), 0.0) / self.tau)
            g = 1.0 if h["in_deadline"] else (self.late if h["img_latency_s"] is not None else self.late * 0.5)
            u = 1.0 if h.get("marker_id") is not None else self.unconf
            score += w * f * g * u
        ttf = [h["t_detect"] - h["spawn_t"] for h in hits if h["spawn_t"] is not None]
        lat = [h["img_latency_s"] for h in hits if h["img_latency_s"] is not None]
        rec = [r["recovery_s"] for r in self.recoveries]
        return {
            "t": self.t,
            "sites_spawned": len(spawned), "sites_found": len(hits),
            "completion_rate": len(hits) / len(spawned) if spawned else None,
            "false_reports": sum(1 for x in m if x.get("match") is None),
            "in_deadline": sum(1 for h in hits if h["in_deadline"]),
            "priority_score": round(score / w_all, 4),
            "spawn_to_detect_mean_s": round(float(np.mean(ttf)), 1) if ttf else None,
            "detect_to_gcs_p50_s": round(float(np.percentile(lat, 50)), 2) if lat else None,
            "detect_to_gcs_p95_s": round(float(np.percentile(lat, 95)), 2) if lat else None,
            "geoloc_err_mean_m": round(float(np.mean([h["err_m"] for h in hits])), 2) if hits else None,
            "connectivity": round(self.conn_time / self.air_time, 4) if self.air_time > 0 else None,
            "downtime_s": round(self.downtime, 1), "outages": self.outages, "longest_outage_s": round(self.longest, 1),
            "relay_reallocations": self.reallocs, "planned_reallocations": self.planned_reallocs,
            "recovery_mean_s": round(float(np.mean(rec)), 1) if rec else None, "recoveries": len(rec),
            "collisions": self.collisions, "geofence_exits": self.geofence, "out_of_charge": self.ooc,
            "separation_violations": self.sep_viol,
            "longest_sortie_s": round(self.longest_sortie, 1),
            "sortie_overtime": self.overtime, "sortie_overtime_tolerated": self.overtime_tolerated,
            "safety_interventions": getattr(self, "safety_interventions", None),
            "safety_interventions_acting": getattr(self, "safety_interventions_acting", None),
            "all_home": getattr(self, "all_home", None),
        }


def from_logs(events: list[dict], judge: list[dict], scoring: dict, types: list[str], deadline: float) -> dict:
    lm = LiveMetrics(scoring, types, deadline)
    for r in judge:
        lm.judge(r)
    for e in events:
        lm.event(e)
    return lm.summary()
