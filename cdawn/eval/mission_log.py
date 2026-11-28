"""The mission log the organisers ask every run to hand in (03 S71: `uavsim/docs/LOGGING.md` at
`meity_grand_challenge` `1c84ba1`; 07 D241), written live beside the run by the `uavsim` runner and, when asked, by
the twin.

    <run>/mission_log/
        mission.jsonl    one JSON object per line: `kind` + fields, `sim_time` (simulated seconds), `vehicle`
                         (manifest name) wherever a drone is involved, positions as {"enu": [x, y, z]}
        images/          for every `report`: the camera frame the reporting drone decoded the marker in, unchanged,
                         and a copy with the marker outlined (`*_marked.png`)
        README.md        what is logged, in which format and how to read it (S71 (e))

Records (S71 (b)):

- `mission`  `event` start / end / abort, `note`. `abort` when the run stops early (an error, an interrupt).
- `report`   one per site the GCS claims, when it decides the site is found (its first report of that marker
             reached it): `marker_id`, `image`, `vehicles` (the drones the report was relayed through, in relay
             order; empty when the reporting drone reached the GCS directly), `vehicle` (the drone that saw it),
             `route` (vehicle, relays, GCS).
- `comms`    every message our radio model delivers between two of our processes (a drone's software, the GCS),
             end to end, with the drones it hopped through in `route`; plus one `beacon` record per drone per
             `mission.telemetry_log_period_s` for the position broadcasts its neighbours heard (a broadcast every
             tick would be ~10 records per drone per second), plus the panel's direct channel (`switch_route`).
- `command`  (optional in S71) every COMMAND_LONG the runner sends a drone, and one record per drone per
             `mission.telemetry_log_period_s` with the last velocity or position setpoint and how many were sent.

Logging only: nothing here draws a random number, sends a packet or changes a command, and no agent or GCS reads
it. The writer lives outside `cdawn.twin` so the `uavsim` runner may use it (05 W2.1).
"""

from __future__ import annotations

import json
import math
import re
import struct
import zlib
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from .recorder import _default, code_version

SCHEMA = "meity_grand_challenge@1c84ba1:uavsim/docs/LOGGING.md"
DIRNAME = "mission_log"
FILENAME = "mission.jsonl"
CLOCK_SAMPLES = 200              # camera-stamp offsets kept for the median (a logging choice, not a world value)
NORMAL_ENDS = ("duration", "all_home_after_launch_cutoff", "all_home_after_line_end", "schedule_only",
               "twin_duration")

# the summary of each packet kind our radio model carries (cdawn/autonomy/observations.py `Packet`)


def _xy(v) -> str:
    try:
        return f"({float(v[0]):.1f}, {float(v[1]):.1f})"
    except (TypeError, ValueError, IndexError):
        return "(?)"


def summarise(pkt) -> str:
    """A short readable description of one packet (S71: `summary`)."""
    k, p = pkt.kind, pkt.payload
    try:
        if k == "telemetry":
            pos = p.get("pos") or (math.nan,) * 3
            return (f"telemetry: {p.get('state')}, battery {100.0 * float(p.get('battery_frac', math.nan)):.0f} %, "
                    f"at ({pos[0]:.1f}, {pos[1]:.1f}, {pos[2]:.1f}) m" +
                    (f", task {p.get('task_kind')}:{p.get('task')}" if p.get("task") else ""))
        if k == "coverage":
            return f"coverage: {len(p.get('samples', []))} camera footprint samples"
        if k == "canopy":
            return f"canopy heights: {len(p.get('cells', []))} cells"
        if k == "candidate":
            return f"candidate {p.get('kind')} ({p.get('status')}) at {_xy(p.get('xy'))}"
        if k == "report":
            mid = p.get("marker_id")
            what = f"marker {mid}" if mid is not None else str(p.get("type_class"))
            return f"site report: {what} at {_xy(p.get('xy'))}, seen at {float(p.get('t_detect')):.2f} s"
        if k == "image":
            return f"image chunk {int(p.get('chunk')) + 1} of {p.get('n')} of report {p.get('key')}"
        if k == "plan":
            task = getattr(p, "task", None)
            parts = [f"plan v{getattr(p, 'version', '?')}",
                     f"task {task.kind}:{task.key}" if task is not None else "no task",
                     f"{len(getattr(p, 'known_ids', []) or [])} sites known"]
            if getattr(p, "bridge", None) is not None:
                parts.append(f"bridge order entry {getattr(p.bridge, 'entry', '?')}")
            if getattr(p, "excursion", None) is not None:
                parts.append("outer-search order")
            if getattr(p, "takeoff_clear", False) or getattr(p, "land_clear", False):
                parts.append("apron clearance")
            return ", ".join(parts)
    except Exception:                                   # a summary must never stop a run
        pass
    return f"{k} ({pkt.nbytes} B)"


# ------------------------------------------------------------------ images (no dependency beyond numpy and zlib)

def write_png(path: Path, img: np.ndarray) -> None:
    """An 8-bit greyscale (H x W) or RGB (H x W x 3) PNG."""
    a = np.ascontiguousarray(img, dtype=np.uint8)
    h, w = a.shape[:2]
    colour = 2 if a.ndim == 3 else 0
    raw = b"".join(b"\x00" + a[r].tobytes() for r in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, colour, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    path.write_bytes(png)


def outlined(img: np.ndarray, corners: Iterable, colour=(255, 40, 40), width: int = 2) -> np.ndarray:
    """An RGB copy of `img` with the polygon `corners` (pixels, x right, y down) drawn on it."""
    out = np.stack([img] * 3, axis=-1) if img.ndim == 2 else np.array(img[..., :3], dtype=np.uint8, copy=True)
    out = np.ascontiguousarray(out)
    h, w = out.shape[:2]
    pts = [tuple(map(float, c)) for c in corners]
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for s in np.linspace(0.0, 1.0, n + 1):
            x, y = int(round(x0 + s * (x1 - x0))), int(round(y0 + s * (y1 - y0)))
            out[max(0, y - width):min(h, y + width + 1), max(0, x - width):min(w, x + width + 1)] = colour
    return out


def synthetic_marker(marker_id: int, dictionary: str, side_px: int = 200) -> np.ndarray:
    """The twin has no camera images: the ArUco marker the site carries, drawn from its dictionary (OpenCV when
    present, else a plain grey tile), on a white margin. Labelled `image_source: twin_synthetic` in the log."""
    try:
        import cv2
        d = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, "DICT_" + dictionary.upper()))
        gen = getattr(cv2.aruco, "generateImageMarker", None) or getattr(cv2.aruco, "drawMarker")
        m = gen(d, int(marker_id), side_px)
    except Exception:
        m = np.full((side_px, side_px), 128, np.uint8)
    pad = side_px // 4
    return np.pad(m, pad, constant_values=255)


def _finite(o):
    """Strict JSON: a NaN or infinity (a MAVLink parameter left unset, an unknown time) becomes null."""
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {k: _finite(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_finite(v) for v in o]
    if isinstance(o, np.floating):
        return _finite(float(o))
    return o


def _safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("_")


# ------------------------------------------------------------------ the log

class MissionLog:
    """One run's `mission_log/` folder. `t` arguments are the backend's clock; `sim_time` = t + the clock offset
    (0 in the twin; in `uavsim` the median of camera header stamp − runner clock, S71 (c))."""

    def __init__(self, run_dir: Path, *, backend: str, gcs_id: str, ground_z: float = 0.0,
                 clock: str, readme: bool = True):
        self.dir = Path(run_dir) / DIRNAME
        (self.dir / "images").mkdir(parents=True, exist_ok=True)
        self.path = self.dir / FILENAME
        self._f = open(self.path, "a", encoding="utf-8")
        self.backend, self.gcs_id, self.ground_z, self.clock = backend, gcs_id, float(ground_z), clock
        self.offset = 0.0
        self._samples: deque = deque(maxlen=CLOCK_SAMPLES)
        self._dirty = False
        self._last = -math.inf
        self.counts: dict[str, int] = defaultdict(int)
        self.images: dict[str, dict] = {}           # image_id -> {"image", "image_marked", "marker_px"}
        self.ended = False
        self.started = False
        if readme:
            (self.dir / "README.md").write_text(README.format(schema=SCHEMA), encoding="utf-8")

    # --- time
    def clock_sample(self, offset_s: float) -> None:
        """One camera frame's header stamp minus the runner's clock when it was taken (uavsim only)."""
        if math.isfinite(offset_s):
            self._samples.append(float(offset_s))
            self._dirty = True
            self.clock = "camera_header_stamp"

    def sim_time(self, t: float) -> float:
        if self._dirty:
            self.offset, self._dirty = float(np.median(self._samples)), False
        return round(float(t) + self.offset, 3)

    # --- writing
    def _write(self, rec: dict) -> dict:
        # sim_time never runs backwards in the file: the offset estimate settles over the first frames (milliseconds)
        rec["sim_time"] = max(rec["sim_time"], self._last)
        self._last = rec["sim_time"]
        self.counts[rec["kind"]] += 1
        if self._f is not None:
            self._f.write(json.dumps(_finite(rec), default=_default, allow_nan=False) + "\n")
            self._f.flush()
        return rec

    def mission(self, t: float, event: str, note: str, **extra) -> dict:
        if event == "start":
            self.started = True
        if event in ("end", "abort"):
            if self.ended:
                return {}
            self.ended = True
            if not self.started:
                # LOGGING.md: a mission is marked by its start, then `end`, or `abort` with the reason if it stops
                # early. A run that stops before its start was logged (an error while connecting) still opens with one
                self.started = True
                self._write({"kind": "mission", "sim_time": self.sim_time(t), "event": "start",
                             "note": "no mission start was logged before the run stopped", "clock": self.clock})
        return self._write({"kind": "mission", "sim_time": self.sim_time(t), "event": event, "note": note, **extra})

    def end(self, t: float, why: str, **extra) -> dict:
        """`end` for a run that ran its course, `abort` with the reason otherwise (S71 (b))."""
        normal = why in NORMAL_ENDS or why == "test"
        return self.mission(t, "end" if normal else "abort", why, records=dict(self.counts), **extra)

    def comms(self, t: float, frm: str, to: Any, typ: str, summary: str, **extra) -> dict:
        rec = {"kind": "comms", "sim_time": self.sim_time(t), "from": frm, "to": to, "type": typ, "summary": summary}
        if frm != self.gcs_id and isinstance(frm, str):
            rec["vehicle"] = frm
        rec.update(extra)
        return self._write(rec)

    def packet(self, pkt, t: float, t_rx: float) -> dict:
        """One packet our radio model delivered, end to end: the route it actually took (store-and-forward
        included), its latency on the model's clock and its size."""
        route = list(pkt.meta.get("route") or [pkt.src, pkt.dst])
        return self.comms(t, pkt.src, pkt.dst, pkt.kind, summarise(pkt), route=route, relays=route[1:-1],
                          latency_s=round(t_rx - pkt.t_created, 3), bytes=int(pkt.nbytes), channel="radio")

    def command(self, t: float, vehicle: str, msg: str, fields: dict) -> dict:
        return self._write({"kind": "command", "sim_time": self.sim_time(t), "vehicle": vehicle, "msg": msg,
                            "fields": fields})

    def save_frame(self, image_id: str, img: np.ndarray, corners) -> dict:
        """The frame a drone decoded a marker in (written when the drone first decodes that marker, which is the
        moment it sends its report), and a copy with the marker outlined. Returns the paths relative to the log."""
        if image_id in self.images:
            return self.images[image_id]
        stem = _safe(image_id)
        raw, marked = f"images/{stem}.png", f"images/{stem}_marked.png"
        try:
            write_png(self.dir / raw, img)
            write_png(self.dir / marked, outlined(img, corners))
        except Exception as e:                          # a log must never stop a run: the report says what failed
            info = {"image": None, "image_error": f"{type(e).__name__}: {e}"}
            self.images[image_id] = info
            return info
        info = {"image": raw, "image_marked": marked,
                "marker_px": [[round(float(x), 1), round(float(y), 1)] for x, y in corners]}
        self.images[image_id] = info
        return info

    def save_synthetic(self, image_id: str, marker_id: int, dictionary: str) -> dict:
        if image_id in self.images:
            return self.images[image_id]
        stem = _safe(image_id)
        raw = f"images/{stem}.png"
        try:
            write_png(self.dir / raw, synthetic_marker(marker_id, dictionary))
        except Exception as e:
            info = {"image": None, "image_error": f"{type(e).__name__}: {e}"}
            self.images[image_id] = info
            return info
        info = {"image": raw, "image_source": "twin_synthetic"}
        self.images[image_id] = info
        return info

    def report(self, t: float, pkt, found: dict, image: dict | None, z: float | None = None) -> dict:
        """The GCS's claim of a site (S71 (b)): written in the tick its first report of that marker reached the GCS."""
        pl = pkt.payload or {}
        route = list(pkt.meta.get("route") or [pkt.src, pkt.dst])
        xy = found.get("xy") or pl.get("xy") or (math.nan, math.nan)
        rec = {"kind": "report", "sim_time": self.sim_time(t), "marker_id": found.get("marker_id"),
               "image": (image or {}).get("image"), "vehicles": route[1:-1], "vehicle": pl.get("drone", pkt.src),
               "route": route, "position": {"enu": [round(float(xy[0]), 2), round(float(xy[1]), 2),
                                                    round(self.ground_z if z is None else float(z), 2)]},
               # the drone's own decode time: the camera frame's header stamp in uavsim (already sim time), the
               # twin's clock in the twin
               "detect_sim_time": round(float(pl.get("t_detect", math.nan)), 3),
               "type_class": found.get("type_class"), "report_key": found.get("key")}
        for k, v in (image or {}).items():
            if k != "image":
                rec[k] = v
        return self._write(rec)

    def close(self) -> None:
        if self._f is not None:
            self._f.close()
        self._f = None


class BeaconTally:
    """Who heard whose position beacon since the last flush (the beacons themselves are every tick)."""

    def __init__(self):
        self.heard: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    def add(self, sender: str, receiver: str) -> None:
        self.heard[sender][receiver] += 1

    def flush(self, log: MissionLog, t: float, period_s: float) -> None:
        for s in sorted(self.heard):
            rx = self.heard[s]
            log.comms(t, s, "broadcast", "beacon",
                      f"position, velocity and state beacon heard by {len(rx)} drone(s), {sum(rx.values())} receptions "
                      f"in the last {period_s:g} s", heard_by=sorted(rx), channel="radio")
        self.heard.clear()


class SetpointTally:
    """The last setpoint each drone was sent and how many since the last flush (S71 `command`, optional)."""

    def __init__(self):
        self.last: dict[str, tuple] = {}
        self.count: dict[str, int] = defaultdict(int)

    def add(self, vehicle: str, kind: str, enu: tuple, yaw: float | None = None) -> None:
        self.last[vehicle] = (kind, enu, yaw)
        self.count[vehicle] += 1

    def flush(self, log: MissionLog, t: float) -> None:
        for v in sorted(self.count):
            kind, enu, yaw = self.last[v]
            f = {"setpoint": kind, ("velocity_enu_mps" if kind == "velocity" else "position_enu_m"):
                 [round(float(c), 2) for c in enu], "sent_since_last_record": self.count[v]}
            if yaw is not None:
                f["yaw_enu_rad"] = round(float(yaw), 3)
            log.command(t, v, "SET_POSITION_TARGET_LOCAL_NED", f)
        self.count.clear()


def mav_cmd_name(command: int) -> str:
    try:
        from pymavlink.dialects.v20 import ardupilotmega as ml
        e = ml.enums["MAV_CMD"].get(int(command))
        return e.name if e is not None else str(command)
    except Exception:
        return str(command)


def provenance_note(backend: str, scenario: str, fleet: int, params: dict, mode: str) -> str:
    return (f"Team Hackatoons, project C-DAWN, {backend} run, code {code_version()}, scenario {scenario}, policy {mode}, fleet {fleet}, "
            f"R_SAFE {params.get('R_SAFE')} m, R_COMM {params.get('R_COMM')} m, "
            f"T_MAX_BATTERY {params.get('T_MAX_BATTERY_s')} s")



# ------------------------------------------------------------------ checking a log (tests, tools/mission_log_check.py)

KINDS = ("mission", "report", "comms", "command")
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _strict_json(line: str) -> dict:
    def bad(c):
        raise ValueError(f"non-JSON constant {c}")
    return json.loads(line, parse_constant=bad)


def read(run_dir: Path) -> list[dict]:
    """The records of `<run_dir>/mission_log/mission.jsonl` (or of that file itself), strict JSON."""
    p = Path(run_dir)
    p = p if p.is_file() else (p / FILENAME if p.name == DIRNAME else p / DIRNAME / FILENAME)
    return [_strict_json(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def validate(run_dir: Path, names: set[str] | None = None, gcs: str = "GCS") -> tuple[dict, list[str]]:
    """Check one run's mission log against S71 and our own promises (README). Returns (summary, problems); an empty
    problem list is a pass. `names`: the manifest's drone names (taken from the start record when not given)."""
    d = Path(run_dir)
    d = d if d.name == DIRNAME else d / DIRNAME
    bad: list[str] = []
    try:
        recs = read(d)
    except Exception as e:                                   # not JSON Lines at all
        return {}, [f"unreadable: {type(e).__name__}: {e}"]
    if not recs:
        return {}, ["empty log"]
    if not (d / "README.md").is_file():
        bad.append("README.md missing")
    missions = [r for r in recs if r.get("kind") == "mission"]
    starts = [r for r in missions if r.get("event") == "start"]
    if len(starts) != 1:
        bad.append(f"{len(starts)} mission start records")
    names = set(names or (starts[0].get("fleet") if starts else []) or [])
    k0 = next((i for i, r in enumerate(recs) if r.get("kind") != "command"), 0)
    if recs[k0].get("kind") != "mission" or recs[k0].get("event") != "start":
        bad.append("the first record that is not a set-up command is not the mission start")
    last = recs[-1]
    if last.get("kind") != "mission" or last.get("event") not in ("end", "abort") or not last.get("note"):
        bad.append("the last record is not a mission end or abort with a note")
    if len(missions) != 2:
        bad.append(f"{len(missions)} mission records (start and end expected)")
    times = [r.get("sim_time") for r in recs]
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in times):
        bad.append("a record without a finite sim_time")
        times = [x if isinstance(x, (int, float)) else math.nan for x in times]
    back = sum(1 for a, b in zip(times, times[1:]) if b < a)
    if back:
        bad.append(f"sim_time runs backwards {back} times")
    for r in recs:
        if r.get("kind") not in KINDS:
            bad.append(f"unknown kind {r.get('kind')!r}")
        if "vehicle" in r and names and r["vehicle"] not in names:
            bad.append(f"vehicle {r['vehicle']!r} is not a manifest name")
    reports = [r for r in recs if r.get("kind") == "report"]
    for r in reports:
        tag = f"report of marker {r.get('marker_id')}"
        if not isinstance(r.get("marker_id"), int):
            bad.append(f"{tag}: no integer marker_id")
        img = d / str(r.get("image") or "")
        if not r.get("image") or not img.is_file() or img.read_bytes()[:8] != PNG_MAGIC:
            bad.append(f"{tag}: image {r.get('image')!r} missing or not a PNG")
        route = r.get("route") or []
        if not route or route[0] != r.get("vehicle") or route[-1] != gcs or r.get("vehicles") != route[1:-1]:
            bad.append(f"{tag}: vehicle / vehicles / route disagree")
        if names and not set(r.get("vehicles") or []) <= names:
            bad.append(f"{tag}: a relay that is not a manifest name")
        enu = (r.get("position") or {}).get("enu")
        if not (isinstance(enu, list) and len(enu) == 3):
            bad.append(f"{tag}: position is not {{'enu': [x, y, z]}}")
    ids = [r.get("marker_id") for r in reports]
    if len(set(ids)) != len(ids):
        bad.append("more than one report for one marker")
    comms = [r for r in recs if r.get("kind") == "comms"]
    for r in comms:
        if not {"from", "to", "type", "summary"} <= set(r) or not r.get("summary"):
            bad.append(f"comms record without from / to / type / summary at {r.get('sim_time')}")
            continue
        if r["type"] == "beacon":
            if r["to"] != "broadcast" or (names and not set(r.get("heard_by", [])) <= names):
                bad.append(f"beacon record of {r['from']} malformed")
        elif r.get("channel") == "radio":
            rt = r.get("route") or []
            if not rt or rt[0] != r["from"] or rt[-1] != r["to"] or r.get("relays") != rt[1:-1]:
                bad.append(f"comms {r['type']} {r['from']} -> {r['to']}: route disagrees")
    span = max(times[-1] - times[0], 1.0) if times else 1.0
    types: dict[str, int] = defaultdict(int)
    for r in comms:
        types[r["type"]] += 1
    summary = {"records": len(recs), "by_kind": {k: sum(r.get("kind") == k for r in recs) for k in KINDS},
               "reports": [{"marker_id": r.get("marker_id"), "sim_time": r.get("sim_time"), "vehicle": r.get("vehicle"),
                            "vehicles": r.get("vehicles"), "image": r.get("image")} for r in reports],
               "comms_types": dict(types), "comms_per_drone_s": round(len(comms) / span / max(len(names), 1), 3),
               "start": starts[0] if starts else None, "end": last if last.get("kind") == "mission" else None,
               "sim_time_span_s": round(span, 3)}
    return summary, bad

README = """# Team Hackatoons (project C-DAWN) mission log

Written by our software on every run, with no manual step, in the JSON Lines form of the organisers'
`uavsim/docs/LOGGING.md` ({schema}).

| file | what it is |
|---|---|
| `mission.jsonl` | one JSON object per line; `kind` is `mission`, `report`, `comms` or `command` |
| `images/<id>.png` | for each `report`: the camera frame in which the reporting drone decoded the marker, unchanged |
| `images/<id>_marked.png` | the same frame with the marker's outline drawn; `marker_px` in the record gives its corners |

Every record has `sim_time`: simulated seconds. In `uavsim` it is the runner's clock (each drone's ArduPilot
`time_boot_ms`, the lock-step simulation clock) plus the median offset of the drones' camera header stamps to that
clock (tens of milliseconds); the mission start record names the source in `clock`. Records involving a drone carry
`vehicle`, its manifest name. Positions are world ENU metres, `{{"enu": [x, y, z]}}`. The GCS is `GCS`.

- `mission`: `event` `start`, then `end` (the run ran its course; `note` says why it stopped) or `abort` (stopped
  early; `note` gives the reason). The end record counts the records written (`records`).
- `report`: one per site we claim, written when the GCS decides the site is found, i.e. when the first report of
  that marker reaches it over our radio model. `marker_id` (ArUco id), `image` (path in this folder), `vehicle` (the
  drone that saw it), `vehicles` (the drones the report was relayed through, in relay order; empty if it went
  straight to the GCS), `route` (vehicle, relays, `GCS`), `position` (our estimate of the site), `detect_sim_time`.
- `comms`: every message our radio model delivered between our processes (each drone's software and the GCS),
  end to end: `from`, `to`, `type` (`telemetry`, `coverage`, `report`, `image`, `plan`, `candidate`, `canopy`),
  `summary`, `route` (every node it passed, store-and-forward included), `relays`, `latency_s`, `bytes`. Position
  beacons are broadcast every control tick; they are logged as one `type: beacon` record per drone per second,
  with `heard_by`. `channel: panel` marks a message the control panel passed directly (not over the radio).
- `command`: every MAVLink `COMMAND_LONG` sent to a drone (`fields.command` by name), and once per second per
  drone the last `SET_POSITION_TARGET_LOCAL_NED` setpoint with `sent_since_last_record`.

Read it with any JSON Lines reader, for example:

    python3 -c "import json,sys; [print(r['sim_time'], r['kind'], r.get('marker_id', ''), r.get('summary', ''))
                for r in map(json.loads, open(sys.argv[1]))]" mission.jsonl
"""
