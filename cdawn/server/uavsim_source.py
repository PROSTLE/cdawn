"""The console's `uavsim` source (brief B06 step 2; 08 U13, U14; 11 §5 item 9).

One console for both simulators. In `uavsim` mode the server does not simulate anything: it **tails the runner's live
`events.jsonl`** (`cdawn/backends/uavsim/runner.py`: `provenance`, `drone_ready`, `conveyor_schedule`, `state`,
`topology`, and the GCS's own events: `gcs_report`, `gcs_image_complete`, `plan_status`, `drone_lost_detected`,
`role_change`, `emergency_task`, `disturbance`, ...) and **sends panel commands to the runner's `--panel-port`**
(`POST /command`, `cdawn/backends/uavsim/inject.py`), so the same 3D view and panel work on both.

Rules (B06 step 2, 11 §1): every value shown comes from the log. A panel field with no logged source is sent as
`None` and drawn as "not logged in uavsim". The few values derived here are derived from logged values only and say
so: heading and ground speed from successive logged positions, the closest pair of airborne drones from logged
positions (our telemetry; the judges' number comes from the pose log afterwards, `tools/uavsim_bag_check.py`). The
runner's port stays bound to 127.0.0.1: the console runs beside it and is watched from elsewhere over an SSH tunnel.

    CDAWN_UAVSIM_RUN=<the runner's --out> CDAWN_UAVSIM_PANEL=<its --panel-port> python -m cdawn.server
"""

from __future__ import annotations

import json
import math
import socket
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from pathlib import Path

import numpy as np

from ..config import load_scenario
from ..eval.metrics import LiveMetrics
from ..twin.roles import ROLE
from . import compliance, sitrep
from .app import ber_loss, hand_overs, organiser_look, recovery_payload, slots_held

RUN_ENV = "CDAWN_UAVSIM_RUN"
PANEL_ENV = "CDAWN_UAVSIM_PANEL"
LAG_ENV = "CDAWN_LAG_LOG"            # optional: a JSONL file that gets one line per state record (step 2's lag numbers)
FORWARDED = ("fail_uav", "radio", "set_param", "emergency", "gcs_outage")   # what inject.py applies (07 D156, B06)
PANEL_COMMANDS = FORWARDED + ("fail_role",)   # fail_role: the console picks the drone from the log, sends fail_uav
POLL_S = 0.1                         # wall s between reads of the runner's log
PROBE_TIMEOUT_S = 0.5
NOT_LOGGED = "not logged in uavsim"


def panel_answers(port: int, host: str = "127.0.0.1", timeout: float = PROBE_TIMEOUT_S) -> bool:
    """U14: is a runner's panel endpoint listening? A TCP connect, nothing sent."""
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def role_from_log(status: str, state: str | None, task_kind: str | None) -> str:
    """`cdawn.twin.roles.role_of` on logged fields (the same rule, same labels; tests/test_server_uavsim.py checks
    the two agree)."""
    if status != "ok":
        return "FAIL"
    if state in ("PAD_READY", "CHARGING"):
        return "PAD"
    if state in ("RETURNING", "HOLDING", "LANDING"):
        return "RTN"
    if state == "MULE":
        return "MUL"
    if state == "EXCURSION":
        return "EXC"
    if state == "CONFIRM":
        return "CNF"
    if task_kind is None:
        return "IDL"
    return ROLE.get(task_kind, "IDL")


class LogTail:
    """Complete lines appended to a file since the last read; waits for the file to appear."""

    def __init__(self, path: Path):
        self.path = path
        self.pos = 0
        self.buf = b""

    def read(self) -> tuple[list[dict], float | None]:
        try:
            with open(self.path, "rb") as f:
                mtime = self.path.stat().st_mtime
                f.seek(self.pos)
                chunk = f.read()
                self.pos = f.tell()
        except FileNotFoundError:
            return [], None
        self.buf += chunk
        *lines, self.buf = self.buf.split(b"\n")
        out = []
        for ln in lines:
            ln = ln.strip()
            if ln:
                try:
                    out.append(json.loads(ln))
                except json.JSONDecodeError:
                    continue
        return out, mtime


class UavsimController:
    """The twin `Controller`'s interface (`init_payload`, `state_payload`, `slow_payload`, `command`, `version`) on a
    runner's log."""

    backend = "uavsim"
    replay: dict | None = None            # {"speed"} when tools/replay_uavsim.py plays a finished flight (07 D269)

    def __init__(self, run_dir: str | Path, panel_port: int, start_thread: bool = True):
        self.run_dir = Path(run_dir)
        self.port = int(panel_port)
        self.lock = threading.RLock()
        self.tail = LogTail(self.run_dir / "events.jsonl")
        self.version = time.time()
        self.judge_view = False
        self.prov: dict | None = None
        self.sc = None
        self.metrics: LiveMetrics | None = None
        self.t0: float | None = None          # the runner's t_start: mission time 0
        self.t_last = 0.0
        self.pads: dict[str, list] = {}
        self.order: list[str] = []
        self.state: dict | None = None
        self.topo: dict | None = None
        self.feas: dict | None = None
        self.plan: dict = {}
        self.status: dict[str, str] = {}
        self.track: dict[str, deque] = {}     # name -> last two (t, pos) for heading and speed
        self.found: list[dict] = []
        self.img_lat: dict = {}
        self.emergencies: list[dict] = []
        self.disturbances: list[dict] = []
        self.min_sep: float | None = None        # closest airborne pair over the run, from logged positions
        self.air_since: dict[str, float] = {}    # drone -> mission time its current sortie began (phase AIR)
        self.longest_sortie = 0.0
        self.sortie_over = 0
        self.fence_exits = 0
        self.outside: dict[str, bool] = {}
        self.img_t: dict = {}                    # image key -> mission time it was complete at the GCS
        self.gcs_schedule: dict | None = None    # the GCS's own `conveyor_schedule` record (07 D269)
        self.replay = self._replay_note()        # a finished flight played back by tools/replay_uavsim.py, or None
        self.fence_wait: list = []               # airborne positions read before the fence was known
        self.end: dict | None = None             # 07 D253: the runner's `mission_end` (mission time, why)
        self.had_air = False                     # some drone has been in phase AIR
        self.t_down: float | None = None         # the first logged state with none in the air after one was
        self.n_air = 0                           # drones in phase AIR in the last logged state
        self._build_lock = threading.Lock()
        self._auto_static = start_thread         # build the static world in the background once the log names it
        from .organiser_forest import load as load_forest
        self._forest = load_forest()              # read once at start-up (U15)
        self.params: dict = {}
        self.log: list[dict] = []
        self.seq = 0
        self.lag: deque = deque(maxlen=600)
        self.state_read_wall: float | None = None
        self.state_mtime: float | None = None
        self._lag_file = None
        self.prev_poll = time.time()          # wall time of the last read that found the file's end
        self._static: tuple | None = None     # (version, the static world) built once, outside the lock
        import os
        if os.environ.get(LAG_ENV):
            self._lag_file = open(os.environ[LAG_ENV], "a", encoding="utf-8")
        self.poll()
        if start_thread:
            threading.Thread(target=self._loop, daemon=True).start()

    def _replay_note(self) -> dict | None:
        """`replay.json` beside the log: written by `tools/replay_uavsim.py`, never by a runner (07 D269)."""
        try:
            d = json.loads((self.run_dir / "replay.json").read_text(encoding="utf-8"))
            return {"speed": float(d["speed"])}
        except (OSError, ValueError, KeyError, TypeError):
            return None

    # ------------------------------------------------------------------ reading the log
    def _loop(self) -> None:
        while True:
            self.poll()
            time.sleep(POLL_S)

    def mission_t(self, t: float | None) -> float:
        if t is None:
            return self.t_last
        return float(t) - (self.t0 or 0.0)

    def poll(self) -> int:
        """Read what the runner appended. A record read now was not there at the previous read, so the runner wrote
        it after `prev_poll`: `read - prev_poll` bounds the write-to-read lag from above (step 2's lag numbers)."""
        lines, mtime = self.tail.read()
        now = time.time()
        if lines:
            with self.lock:
                for e in lines:
                    self._take(e, now, mtime)
                if len(self.log) > 600:
                    self.log = self.log[-600:]
        self.prev_poll = now
        return len(lines)

    def _take(self, e: dict, now: float, mtime: float | None) -> None:
        from .app import describe
        ev = e.get("ev")
        if ev == "provenance":
            self.prov = e
            self.sc = load_scenario(e["scenario"])
            self.metrics = LiveMetrics(self.sc.section("scoring"), list(self.sc.get("sites.types")),
                                       self.sc.num("comms.report_deadline_s"))
            p = e.get("params") or {}
            self.params = {"r_safe_m": p.get("R_SAFE"), "r_comm_m": p.get("R_COMM"),
                           "t_max_battery_s": p.get("T_MAX_BATTERY_s"), "ber": 0.0, "loss": 0.0,
                           "r_comm_ceiling_m": self.sc.num("comms.r_comm_ceiling_m")}
            self.feas = e.get("feasibility")
            self.version = time.time()
            if self._auto_static:                # seconds of work: never in the reader
                threading.Thread(target=self._ensure_static, daemon=True).start()
            return
        if self.metrics is not None and ev != "drone_ready":
            self.metrics.event({**e, "t": self.mission_t(e.get("t"))} if "t" in e else e)
        if ev == "drone_ready":
            n = e["drone"]
            if n not in self.pads:
                self.order.append(n)
                self.status[n] = "ok"
            self.pads[n] = list(e.get("pad") or e.get("pos") or [0.0, 0.0, 0.0])
            if self.t0 is None or e["t"] > self.t0:
                self.t0 = float(e["t"])          # connect() sets t_start just after the last drone is ready
            return
        if ev == "conveyor_schedule":
            if "t_start" in e:                   # the runner's record; the GCS logs one of its own without it
                self.t0 = float(e["t_start"])
            elif self.gcs_schedule is None:
                self.gcs_schedule = e
            self._join_schedules()
            return
        if ev == "feasibility":
            self.feas = {k: v for k, v in e.items() if k not in ("t", "ev")}
            return
        if "t" in e:
            self.t_last = self.mission_t(e["t"])
        if ev == "state" and "drones" not in e:
            return                               # one drone's change of state (agent.py), not the fleet: it emptied the view
        if ev == "state":
            self.state = e
            self.state_read_wall, self.state_mtime = now, mtime
            for n, d in (e.get("drones") or {}).items():
                if d.get("pos") is not None:
                    self.track.setdefault(n, deque(maxlen=2)).append((float(e["t"]), d["pos"]))
            self._compliance_step(e)
            self._emergency_step(e)
            rec = {"t": round(self.mission_t(e["t"]), 2), "mtime": mtime, "read": now, "prev_poll": self.prev_poll,
                   "airborne": sum(1 for d in (e.get("drones") or {}).values() if d.get("phase") == "AIR")}
            self.lag.append(rec)
            if self._lag_file:
                self._lag_file.write(json.dumps(rec) + "\n")
                self._lag_file.flush()
            return
        if ev == "topology":
            self.topo = e
            if e.get("feasibility"):             # B05's logging of 07 D166: in every topology record
                self.feas = e["feasibility"]
            if e.get("params"):
                self.params = {**self.params, **e["params"]}
            else:
                self.params = {**self.params, "r_comm_m": e.get("r_comm", self.params.get("r_comm_m")),
                               "ber": e.get("ber", self.params.get("ber"))}
            return
        if ev == "mission_end":                  # 07 D253: the runner has stopped; the run is over
            self.end = {"t": round(self.mission_t(e.get("t")), 1), "why": e.get("why")}
            why = str(e.get("why") or "")
            self.seq += 1
            self.log.append({"id": self.seq, "t": self.end["t"], "cat": "tasking",
                             "text": "Run over: every drone is down" if why.startswith("all_home") else f"Run over: the runner stopped ({why or 'no reason logged'})"})
            return
        if ev == "plan_status":
            self.plan = {k: v for k, v in e.items() if k not in ("t", "ev")}
            return
        if ev == "disturbance":
            from .app import disturbance_record
            self.disturbances.append(disturbance_record(e, self.mission_t(e.get("t"))))
            if e.get("kind") == "uav_failure" and e.get("drone") in self.status:
                self.status[e["drone"]] = "switched_off" if str(e.get("mode", "")).startswith("switch_off") else "failed"
            if e.get("kind") == "param" and e.get("name") == "loss":   # a runner whose topology lacks it
                self.params = {**self.params, "loss": e.get("value")}
            if e.get("kind") == "emergency":           # the twin's shape: the map reads x and y (07 D250)
                self.emergencies.append({"x": e.get("x"), "y": e.get("y"), "t": round(self.mission_t(e["t"]), 1)})
        elif ev == "autopilot_silent" and e.get("drone") in self.status:
            self.status[e["drone"]] = "failed"
        elif ev == "gcs_report":
            self.found.append(e)
        elif ev == "gcs_image_complete":
            self.img_lat[e.get("key")] = e.get("latency_s")
            self.img_t[e.get("key")] = self.mission_t(e.get("t"))
        if ev == "inject_refused":
            text, cat = f"Runner refused panel command {e.get('cmd')}: {e.get('error')}", "disturbance"
        else:
            d = describe({**e, "t": self.mission_t(e.get("t"))})
            if not d:
                return
            text, cat = d
            if ev == "gcs_image_complete" and not any(f.get("key") == e.get("key") for f in self.found):
                text = f"Later sighting of a reported site: {text}"      # 07 D269: no report of its own (S71)
        self.seq += 1
        self.log.append({"id": self.seq, "t": round(self.mission_t(e.get("t")), 1), "text": text, "cat": cat})

    def _join_schedules(self) -> None:
        """07 D269: the log holds two schedule records, and `metrics.py` keeps the first it reads, the runner's, which has
        no line end: every loss then read "never recovered" once the drones had landed. The GCS's record carries the line's
        end, on the runner's clock (`first_step_s` is `t_start` plus the first step), so it is put on mission time here."""
        g = self.gcs_schedule
        if g is None or self.t0 is None or self.metrics is None or self.metrics.conv is None:
            return
        end = g.get("line_end_s")
        self.metrics.conv = {**self.metrics.conv, **g, "line_end_s": None if end is None else round(self.mission_t(end), 3)}

    def _emergency_step(self, e: dict) -> None:
        """07 D250: an emergency not yet covered is covered at the first logged `state` in which an airborne drone's RGB
        footprint is over it, by the twin judge's geometry (`rgb_footprint_over`, the scenario's camera, heading from
        the last two logged positions, height above `uavsim.ground_z_m`). Read at the log's state period, so up to one
        period later than the twin's per-step judge."""
        open_ = [m for m in self.emergencies if "covered_t" not in m and m.get("x") is not None]
        if not open_ or self.sc is None:
            return
        from ..config.geometry import CameraModel
        from ..twin.sensors import rgb_footprint_over
        from .app import emergency_covered_text
        if getattr(self, "_cam", None) is None:
            self._cam = CameraModel.from_fov(int(self.sc.get("sensors.rgb.width_px")),
                                             int(self.sc.get("sensors.rgb.height_px")), self.sc.num("sensors.rgb.hfov_rad"))
        t, z0 = self.mission_t(e["t"]), self.sc.num("uavsim.ground_z_m")
        for n, d in (e.get("drones") or {}).items():
            pos = d.get("pos")
            if d.get("phase") != "AIR" or pos is None:
                continue
            tr = self.track.get(n)
            vel = (0.0, 0.0)
            if tr and len(tr) == 2 and tr[1][0] > tr[0][0]:
                (ta, a), (tb, b) = tr
                vel = ((b[0] - a[0]) / (tb - ta), (b[1] - a[1]) / (tb - ta))
            for m in open_:
                if "covered_t" not in m and t >= m["t"] and \
                        rgb_footprint_over(self._cam, float(pos[2]) - z0, pos, vel, float(m["x"]), float(m["y"])):
                    m["covered_t"], m["covered_by"] = round(t, 1), n
                    self.seq += 1
                    self.log.append({"id": self.seq, "t": round(t, 1), "cat": "detection",
                                     "text": emergency_covered_text(float(m["x"]), float(m["y"]), n, t - m["t"])})

    def _compliance_step(self, e: dict) -> None:
        """Running numbers for the lights from one logged `state` (our telemetry): closest airborne pair, sortie
        times from the pilot's phase (AIR = airborne), fence exits against the fence the static world carries."""
        t = self.mission_t(e["t"])
        air = {}
        for n, d in (e.get("drones") or {}).items():
            if d.get("phase") == "AIR" and d.get("pos") is not None:
                air[n] = d["pos"]
                self.air_since.setdefault(n, t)
            elif n in self.air_since:
                self.longest_sortie = max(self.longest_sortie, t - self.air_since.pop(n))
        self.n_air = len(air)
        if air:
            self.had_air, self.t_down = True, None
        elif self.had_air and self.t_down is None:
            self.t_down = round(t, 1)
        names = list(air)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                dd = math.dist(air[names[i]], air[names[j]])
                self.min_sep = dd if self.min_sep is None or dd < self.min_sep else self.min_sep
        self.fence_wait.append(air)
        self._fence_flush()

    def _fence_flush(self) -> None:
        """Fence exits, counted in log order once the static world (which carries the fence) exists."""
        st = self._static[1] if self._static else {}
        # 07 D263: the organisers' geofence (boxes whose union it is) when the static world carries it, else the box
        boxes = st.get("fence_boxes") or ([st["fence"][:4]] if st.get("fence") else None)
        if not boxes:
            return
        for air in self.fence_wait:
            for n, p in air.items():
                out = not any(b[0] <= p[0] <= b[1] and b[2] <= p[1] <= b[3] for b in boxes)
                if out and not self.outside.get(n):
                    self.fence_exits += 1
                self.outside[n] = out
            for n in list(self.outside):
                if n not in air:
                    self.outside[n] = False
        self.fence_wait = []

    # ------------------------------------------------------------------ payloads
    def ready(self) -> bool:
        with self.lock:
            return self.prov is not None and bool(self.pads)

    def _ensure_static(self) -> None:
        """The twin's static world for display (terrain, trees, pads, camera: `uavsim_forest_1000` mirrors the
        organisers' world, CLAUDE.md §3.1), built once per runner log and never under the reader's lock: it takes
        seconds, and a browser connecting stalled the reader 2-4 s when it was (B06 step 2).
        07 D269: built without a line. The runner has already logged the line it flies, and designing it again only to
        draw the world took minutes on the 1 km forest wherever the design cache is not at hand (our console image).
        What a line would add to the static world is put back below: the mode, and the conveyor's geofence (07 D263)."""
        from ..autonomy import geofence
        from .app import static_init
        from ..twin.sim import Simulation
        with self._build_lock:
            with self.lock:
                p = dict(self.prov or {})
                fleet = len(self.order) or int(p.get("fleet") or 1)
                mode = "conveyor" if self.feas and self.feas.get("mode") == "conveyor" else self.sc.opt("policy.mode", "frontier")
                version = self.version
            if self._static is not None and self._static[0] == version:
                return
            pr = p.get("params") or {}
            over = {"R_SAFE": pr.get("R_SAFE"), "R_COMM": pr.get("R_COMM"),
                    "T_MAX_BATTERY": (pr.get("T_MAX_BATTERY_s") or 0) / 60.0 or None}
            sim = Simulation(p.get("scenario", "uavsim_forest_1000"), seed=int(p.get("seed") or 0), fleet=fleet,
                             log_dir=False, params_override={k: v for k, v in over.items() if v} or None,
                             overrides={"policy": {"mode": "frontier"}})
            st = static_init(sim)
            st["policy_mode"] = mode
            shape = geofence.from_scenario(sim.sc, sim.manifest) if mode == "conveyor" else None
            st["fence_boxes"] = [list(b) for b in shape.boxes] if shape is not None else None
            built = (version, st)
            with self.lock:
                self._static = built
                self._fence_flush()

    def init_payload(self) -> dict:
        """The static world with the fleet, pads, parameters and feasibility the runner logged laid over it."""
        self._ensure_static()
        with self.lock:
            p = dict(self.prov or {})
            out = dict(self._static[1])
            self.n_sites = out["n_sites"]
            out.update({
                "backend": "uavsim", "version": self.version, "run_dir": str(self.run_dir),
                "seed": p.get("seed"), "code_version": p.get("code_version"),
                "params_source": str(p.get("params_path", "runner provenance")),
                "fleet": [{"name": n, "sysid": i + 1, "pad": self.pads[n]} for i, n in enumerate(self.order)],
                "pads": [self.pads[n] for n in self.order],
                "params": {**out["params"], **{k: v for k, v in self.params.items() if v is not None}},
                "feasibility": self._feasibility(),
                "commands": list(PANEL_COMMANDS),
                # U15: their 726 trees from their own files (display only); the twin's forest if they are not found
                "fuel_trees": None if "error" in self._forest else self._forest,
                "organiser_look": organiser_look(out["extent"]),
                "trees_note": self._forest.get("error") or "the organisers' forest (roi_forest.sdf / .yaml)",
            })
            return out

    def _feasibility(self) -> dict:
        from .app import feasibility_line
        f = dict(self.feas or {})
        f.setdefault("fleet", len(self.order))
        if self.params.get("r_comm_m") is not None and f:
            f["line"] = feasibility_line(f, float(self.params["r_comm_m"]))
        return f

    def _drone(self, n: str, d: dict, z_ground: float, t: float | None = None) -> dict:
        pos = d.get("pos")
        tr = self.track.get(n)
        yaw = d.get("yaw")
        speed = None
        if tr and len(tr) == 2 and tr[1][0] > tr[0][0]:
            (ta, a), (tb, b) = tr
            vx, vy = (b[0] - a[0]) / (tb - ta), (b[1] - a[1]) / (tb - ta)
            speed = round(math.hypot(vx, vy), 1)
            if yaw is None and speed > 0.3:
                yaw = math.atan2(vy, vx)
        st = self.status.get(n, "ok")
        return {"name": n, "sysid": self.order.index(n) + 1 if n in self.order else None,
                "pos": pos if pos is not None else self.pads.get(n), "yaw": yaw, "speed": speed,
                "state": d.get("state"), "role": role_from_log(st, d.get("state"), d.get("task_kind")),
                "task": d.get("task"), "tethered": None, "batt": d.get("batt"), "status": st,
                "radio": d.get("radio", True), "connected": d.get("connected"), "hops": d.get("hops"),
                "agl": None if pos is None else round(float(pos[2]) - z_ground, 1), "fault": False,
                "confirm": None, "waypoints": None, "phase": d.get("phase"), "slot": d.get("slot"),
                "sortie_s": (round(t - self.air_since[n], 1)                 # this sortie so far, from the pilot's AIR phase
                             if t is not None and n in self.air_since else None)}

    def ended(self) -> bool:
        """07 D253: the run is over once the runner logs `mission_end`, or (a log cut short) once every drone is on the
        ground after `mission.duration_s`, as the runner itself ends (`all_home_after_line_end`)."""
        if self.end is not None:
            return True
        return (self.sc is not None and self.had_air and self.n_air == 0
                and self.t_last >= self.sc.num("mission.duration_s"))

    def state_payload(self, since: int) -> dict:
        with self.lock:
            z0 = self.sc.num("uavsim.ground_z_m") if self.sc is not None else 0.0
            st = self.state or {"t": None, "drones": {}}
            tm = self.mission_t(st["t"]) if st.get("t") is not None else None
            drones = [self._drone(n, d, z0, tm) for n, d in (st.get("drones") or {}).items()]
            air = [d for d in drones if d["phase"] == "AIR" and d["pos"] is not None]
            types = self.sc.get("sites.types") if self.sc is not None else []
            found = [{"xy": f["xy"], "marker_id": f.get("marker_id"), "type_class": f.get("type_class"),
                      "type": (types[f["marker_id"] % len(types)] if types and f.get("marker_id") is not None
                               and f["marker_id"] >= 0 else None),
                      "t": round(self.mission_t(f.get("t_detect")), 1), "lat": f.get("latency_s"),
                      "drone": f.get("drone"), "img_lat": self.img_lat.get(f.get("key"))} for f in self.found]
            topo = self.topo or {}
            out = {
                "type": "state", "backend": "uavsim", "t": round(self.mission_t(st.get("t")), 2) if st.get("t") is not None else 0.0,
                "paused": False, "speed": None, "drones": drones,
                "links": topo.get("links", []), "links_logged": "links" in topo,
                "slots": [], "found": found, "candidates": [],
                "status": self.plan, "params": {**self.params}, "gcs_up": topo.get("gcs_up"),
                "wind": [0.0, 0.0], "emergencies": self.emergencies, "apron": None,
                "log": [x for x in self.log if x["id"] > since][-80:],
                "judge_view": False, "disturbances": self.disturbances[-8:],
                # the closest pair of the run so far, as the twin's (07 D269); it was this instant's
                "min_sep": None if self.min_sep is None else round(self.min_sep, 2), "replay": self.replay, "min_sep_source": "our telemetry",
                "state_age_s": None if self.state_mtime is None else round(time.time() - self.state_mtime, 2),
                "ended": self.ended(), "up": len(air), "t_down": self.t_down,
                "end_why": None if self.end is None else self.end["why"],
            }
            if out["ended"]:                   # 07 D253: the end-of-run report lists every disturbance of the run
                out["run_disturbances"] = list(self.disturbances)
            return out

    def _own_counts(self, m: dict) -> dict:
        """The report numbers from our own log. `metrics.py` matches reports to the true sites, which a runner's log does
        not hold (03 S17), so here it counted no report as a hit: 0 inside the deadline and a priority score of 0 whatever
        was flown. A report counts by its own image's latency (07 D268); what needs the truth is None, not 0."""
        lat = [self.img_lat[f["key"]] for f in self.found if self.img_lat.get(f.get("key")) is not None]
        pc = lambda q: round(float(np.percentile(lat, q)), 2) if lat else None   # noqa: E731
        return {**m, "in_deadline": sum(1 for v in lat if v <= self.metrics.deadline),
                "detect_to_gcs_p50_s": pc(50), "detect_to_gcs_p95_s": pc(95),
                **{k: None for k in ("priority_score", "completion_rate", "sites_spawned", "sites_found", "false_reports",
                                     "spawn_to_detect_mean_s", "geoloc_err_mean_m")}}

    def slow_payload(self) -> dict:
        with self.lock:
            m = self._own_counts(self.metrics.summary()) if self.metrics is not None else {}
            topo = self.topo or {}
            feas = self._feasibility()
            live = {"r_comm_m": self.params.get("r_comm_m") or 0.0, "ber": self.params.get("ber") or 0.0,
                    "r_comm_ceiling_m": self.params.get("r_comm_ceiling_m") or 0.0}
            st = self.state_payload(0)
            rep = sitrep.render(self.t_last, self.plan, m, live, feas, self.found, self.log[-12:],
                                int(getattr(self, "n_sites", 0) or 0), slots_held(st["drones"], airborne=st["up"]))
            p = self.params
            pos = {d["name"]: d["pos"] for d in st["drones"] if d["pos"] is not None}
            if self._static:
                g = self._static[1]["gcs"]
                pos["GCS"] = (g[0], g[1], g[2] + self._static[1]["gcs_antenna_m"])
            flying = [self.t_last - t0 for t0 in self.air_since.values()]
            longest = max([self.longest_sortie, *flying])
            # 07 D269: one report per site, as the organisers' log has it (S71); a later sighting's image is not a report
            imgs = [k for k in (f.get("key") for f in self.found) if self.img_lat.get(k) is not None]
            last = max(imgs, key=lambda k: self.img_t.get(k, 0.0), default=None)
            t_max = p.get("t_max_battery_s") or 0.0
            lights = compliance.lights(
                r_comm=p.get("r_comm_m") or 0.0, r_safe=p.get("r_safe_m") or 0.0, t_max_s=t_max,
                deadline_s=self.metrics.deadline if self.metrics else 0.0,
                hop=compliance.longest_hop(topo.get("links", []), pos), min_sep=self.min_sep,
                sep_events=0 if self.min_sep is None or self.min_sep >= (p.get("r_safe_m") or 0.0) else 1,
                longest_sortie_s=longest, sortie_events=0 if longest <= t_max else 1,
                fence_exits=self.fence_exits, outside_now=sum(1 for v in self.outside.values() if v),
                last_img_s=None if last is None else self.img_lat[last], in_deadline=m.get("in_deadline", 0),
                images=len(self.found), source="our telemetry")
            return {"type": "slow", "t": self.t_last, "metrics": m, "net": topo.get("network", {}),
                    "net_logged": "network" in topo, "belief": None, "known": None, "belief_max": 0, "belief_ref": 0,
                    "sitrep": rep, "roles": hand_overs(self.log),
                    "store_forward": topo.get("queued"), "feasibility": feas, "run_dir": str(self.run_dir),
                    **recovery_payload(self.metrics), "compliance": lights,
                    "ber_loss": ber_loss(self.sc, float(p.get("ber") or 0.0)) if self.sc is not None else None}

    # ------------------------------------------------------------------ commands
    def command(self, msg: dict) -> dict:
        c = msg.get("cmd")
        if self.replay is not None:
            return {"error": "this is a replay of a finished flight: nothing can be changed in it"}
        if c == "judge_view":
            return {"error": "judge view is twin-only: the runner's log holds no ground truth"}
        if c == "fail_role":                     # the twin's rule: the first airborne drone in that role
            pick = [d["name"] for d in self.state_payload(0)["drones"]
                    if d["phase"] == "AIR" and d["status"] == "ok" and d["role"] == msg.get("role")]
            if not pick:
                return {"error": f"no airborne {msg.get('role')} to switch off"}
            msg = {"cmd": "fail_uav", "name": pick[0]}
            c = "fail_uav"
        if c == "set_param":                     # 07 D215: as the twin, from the line the runner started with
            from .app import r_safe_refusal
            self._ensure_static()
            err = r_safe_refusal(msg, float(self._static[1]["console"]["r_safe_live_max_m"]))
            if err:
                return {"error": err}
        if c not in FORWARDED:
            return {"error": f"{c} is twin-only: the uavsim runner does not take it"}
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/command", data=json.dumps(msg).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=PROBE_TIMEOUT_S * 10) as resp:
                body = json.loads(resp.read() or b"{}")
        except (urllib.error.URLError, OSError) as e:
            return {"error": f"runner's panel port {self.port} did not take it: {e}"}
        return {"ok": True, "queued": bool(body.get("queued")), "note": "applied at the runner's next tick; "
                "a refusal appears in the log"}
