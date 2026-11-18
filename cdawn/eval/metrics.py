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
        self.emerg_covered: dict[int, float] = {}
        self.overtime = 0
        self.overtime_tolerated = 0
        self.lost_detect: dict[str, float] = {}
        self.t = 0.0
        # conveyor mode (B02 step 7, 07 D121): the schedule the GCS logged, slots held per state row, the steps
        self.conv: dict | None = None
        self.conv_n: list[tuple[float, int]] = []    # (from t, slots in force): a live T_MAX_BATTERY drop shortens it
        self.held: list[tuple[float, int]] = []      # (t, drones on station) per state row
        self.failures: list[float] = []             # uav_failure times
        self.losses: list[dict] = []                # uav_failure events: drone, phase, slot (B04 step 0 (a))
        self.steps_flown = 0
        self.steps_handed = 0
        self.turns_withheld = 0
        self.turns_missed = 0
        self.handovers = 0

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
        elif ev == "emergency_covered":            # 02 section 4: marked -> first footprint over it (B04 step 5)
            self.emerg_covered.setdefault(r["index"], float(r["t"]))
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
        if ev == "conveyor_schedule" and self.conv is None:
            self.conv = e
            self.conv_n = [(0.0, int(e["n_slots"]))]
        elif ev == "conveyor_entry":
            self.steps_flown += 1
            self.steps_handed += 1 if e.get("handed") else 0
        elif ev == "conveyor_turn_withheld":
            self.turns_withheld += 1
        elif ev == "conveyor_turn_missed":
            self.turns_missed += 1
        elif ev == "turn_handover":
            self.handovers += 1
        elif ev == "conveyor_tmax" and e.get("n_line") is not None and self.conv is not None:
            if e["n_line"] < self.conv_n[-1][1]:
                self.conv_n.append((t, int(e["n_line"])))
        elif ev == "state" and "drones" in e and self.conv is not None:
            self.held.append((t, sum(1 for d in e["drones"].values() if d.get("state") == "WORKING")))
        if ev == "disturbance" and e.get("kind") == "uav_failure":
            self.failures.append(t)
            self.losses.append({k: e[k] for k in ("t", "drone", "phase", "slot", "slot_kind") if k in e})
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

    def _conveyor_recovery(self) -> list:
        """Per failure (B02 step 7, 07 D121): seconds from the failure until every slot is held again, that is the
        end of the last period-long window before the line's end in which some slot was never held (0: the line
        was never short). None if the line stayed short until its end. Replaces the old planner's
        `recovery_mean_s`, which counted to the next planning cycle (9 s where the chain took 460 s)."""
        if self.conv is None or not self.held:
            return []
        P = float(self.conv["period_s"])
        end = self.conv.get("line_end_s") or self.held[-1][0]
        end = min(end, self.held[-1][0])
        n_at = self._n_fn()
        return [r for r in (self._recovery_of(tf, P, end, n_at) for tf in self.failures) if r != "after_end"]

    def _recovery_of(self, tf: float, P: float, end: float, n_at):
        """07 D121 for one failure at tf: seconds, None (never before the line's end) or "after_end"."""
        if tf >= end:
            return "after_end"
        short = _windows_short(self.held, tf, end, P, n_at)
        if not short:
            return 0.0
        if short[-1][1] + P > end + 1e-9:
            return None
        return round(short[-1][1] - tf, 1)

    def _n_fn(self):
        def n_at(t: float) -> int:
            n = self.conv_n[0][1]
            for t0, k in self.conv_n:
                if t0 <= t:
                    n = k
            return n
        return n_at

    def conveyor_losses(self) -> list[dict] | None:
        """Every injected loss with where it was on the line and 07 D121's recovery for it (brief B04 step 0 (a)):
        `recovery_s` in seconds, or `never` true when the line stayed short until its end, or `after_line_end` true
        when the loss came after the line's end."""
        if self.conv is None:
            return None
        if not self.held:
            return [dict(x) for x in self.losses]
        P = float(self.conv["period_s"])
        end = min(self.conv.get("line_end_s") or self.held[-1][0], self.held[-1][0])
        n_at = self._n_fn()
        out = []
        for x in self.losses:
            r = self._recovery_of(x["t"], P, end, n_at)
            out.append({**x, "recovery_s": r if isinstance(r, float) else None, "never": r is None,
                        "after_line_end": r == "after_end"})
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
        conv_rec = self._conveyor_recovery()
        if self.conv is not None:                      # the conveyor's own measure replaces the old planner's
            rec = [r for r in conv_rec if r is not None]
        # 02 section 4 (brief B04 step 5): marked -> the first drone's sensor footprint over it; the GCS's report of the
        # survivor there (the measure before) stays beside it as `emergency_report_s`
        emerg_rep = [h["t"] - h["spawn_t"] for h in hits
                     if h["spawn_t"] is not None and self.sites[h["match"]].get("emergency")]
        marked = {i: self.spawn_t[i] for i in self.spawn_t if self.sites.get(i, {}).get("emergency")}
        emerg = [self.emerg_covered[i] - t0 for i, t0 in marked.items() if i in self.emerg_covered and t0 is not None]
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
            "relay_reallocations": self.steps_flown if self.conv is not None else self.reallocs,
            "planned_reallocations": (self.steps_flown - self.steps_handed) if self.conv is not None
            else self.planned_reallocs,
            "recovery_mean_s": round(float(np.mean(rec)), 1) if rec else None, "recoveries": len(rec),
            "conveyor_recovery_s": conv_rec if self.conv is not None else None,
            "conveyor_losses": self.conveyor_losses(),
            "conveyor_steps": None if self.conv is None else {
                "flown": self.steps_flown, "handed_over": self.steps_handed, "withheld": self.turns_withheld,
                "missed": self.turns_missed, "handovers_planned": self.handovers},
            "emergency_response_s": round(float(np.mean(emerg)), 1) if emerg else None,
            "emergency_report_s": round(float(np.mean(emerg_rep)), 1) if emerg_rep else None,
            "emergencies": len(marked), "emergencies_covered": len(emerg),
            "collisions": self.collisions, "geofence_exits": self.geofence, "out_of_charge": self.ooc,
            "separation_violations": self.sep_viol,
            "longest_sortie_s": round(self.longest_sortie, 1),
            "sortie_overtime": self.overtime, "sortie_overtime_tolerated": self.overtime_tolerated,
            "safety_interventions": getattr(self, "safety_interventions", None),
            "safety_interventions_acting": getattr(self, "safety_interventions_acting", None),
            "all_home": getattr(self, "all_home", None),
        }


def _windows_short(held, t0: float, t1: float, period: float, n_at) -> list[tuple[float, float]]:
    """Period-long windows from t0 to t1 in which some slot was never held: drones slide between slot points
    and the entrant and the leaver are off station during a step, but every period has a rest after its step,
    so the most drones on station in any window one period long equals the slots exactly when no slot is a hole
    (as `conveyor_harness.Harness.full_since`)."""
    out, a = [], t0
    while a + period <= t1 + 1e-9:
        top = max((k for t, k in held if a <= t < a + period), default=0)
        if top < n_at(a):
            out.append((a, a + period))
        a += period
    return out


def from_logs(events: list[dict], judge: list[dict], scoring: dict, types: list[str], deadline: float) -> dict:
    lm = LiveMetrics(scoring, types, deadline)
    for r in judge:
        lm.judge(r)
    for e in events:
        lm.event(e)
    return lm.summary()
