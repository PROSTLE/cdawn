"""Failure and disturbance injection on the organisers' fleet (plan step W2.3, brief B05 step 1; docs/10 §3).

The evaluators' control panel (S25) sends `{"cmd": ...}` messages; `cdawn/server/app.py::Controller.command`
applies them to the twin. Here the same messages are applied to the `uavsim` runner, on its own tick, and each is
logged as the twin's `disturbance` event (`{"t", "ev": "disturbance", "kind", ...}`). We command only our own
aircraft and our own software: never the world, the sites or another process's simulator state (S17), and never RTL
(S6). Detection is always from silence: the GCS learns nothing from this module except what the panel itself issued
(the switch-off command, 07 D145).

Commands (the panel's names and fields):
- `fail_uav {name}`: **switch off** (07 D145). The drone goes radio silent at once and never launches again. The
  GCS, which issued the command, plans its landing route on open ground and hands it over the panel's channel
  (`GCSBrain.take_switch_routes`, handed to `Agent.switch_route` by the runner each tick, as the twin does); the
  agent flies it (`LANDING_OUT`) and the pilot lands it with ArduPilot at the route's spot. Outside conveyor mode
  there is no route: the drone lands where it is (NAV_LAND) and stays silent.
- `radio {name, on}`: the drone's radio off or on (no beacons in or out, no packets, not connected).
- `set_param {name: ber | r_comm | r_safe | t_max_battery_min | loss, value}`: the live parameters, as the twin's
  `set_param` (for `T_MAX_BATTERY` each battery is rescaled with the twin's floor rule; `loss` is the panel's packet
  loss on every link, a share 0..1, `Network.loss`, brief B06 step 6).
- `gcs_outage {on}`: the GCS radio goes silent (no packet in or out of the GCS node) and the GCS waits, as the
  twin's `gcs_outage`; `on: false` restores it (brief B06). Logged `gcs_outage` / `gcs_restored`.
- `emergency {x, y}`: the GCS gets a priority region. No site is placed: that would change the world (S17).

Sources, applied in order of arrival at the next tick:
- a schedule file (`--inject FILE`): JSON lines, each a panel message plus `"t"` in mission seconds (conveyor mode:
  from `t_start`, as `--duration`; otherwise runner time);
- an optional local HTTP endpoint (`--panel-port N`): `POST /command` with the panel message as the JSON body, so a
  panel or `python -m cdawn.backends.uavsim.inject send ...` can drive a live run. Bound to 127.0.0.1 only.
"""

from __future__ import annotations

import json
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

PARAMS = {"ber": "ber", "r_comm": "r_comm_m", "r_safe": "r_safe_m"}


def load_schedule(path: str | Path) -> list[dict]:
    """A schedule file: one JSON object per line (blank lines and `#` comments skipped), each with `t` and `cmd`."""
    out = []
    for i, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        msg = json.loads(line)
        if "t" not in msg or "cmd" not in msg:
            raise ValueError(f"{path}:{i}: each line needs 't' (mission seconds) and 'cmd'")
        out.append(msg)
    return sorted(out, key=lambda m: float(m["t"]))


class Injector:
    """Applies panel messages to a `Runner` (see the module docstring). The runner calls `tick(t)` once per step,
    before its agents step, so a command takes effect in the same tick it is due."""

    def __init__(self, runner, schedule: list[dict] | None = None, t0: float = 0.0):
        self.r = runner
        self.pending = list(schedule or [])
        self.t0 = t0                       # schedule times are relative to this (the runner's t_start)
        self.live: "queue.Queue[dict]" = queue.Queue()
        self.applied: list[dict] = []
        self._server: ThreadingHTTPServer | None = None

    # ---------------------------------------------------------------- sources
    def submit(self, msg: dict) -> None:
        """A live command (thread-safe): applied at the runner's next tick."""
        self.live.put(dict(msg))

    def serve(self, port: int) -> int:
        """Listen on 127.0.0.1:`port` (0: any free port) for `POST /command`. Returns the port."""
        inj = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):                                  # noqa: N802 (http.server's name)
                if self.path != "/command":
                    self.send_error(404)
                    return
                try:
                    msg = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                    if not isinstance(msg, dict) or "cmd" not in msg:
                        raise ValueError("body must be a JSON object with 'cmd'")
                except ValueError as e:
                    self.send_error(400, str(e))
                    return
                inj.submit(msg)
                body = json.dumps({"queued": True, "cmd": msg["cmd"]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):                          # quiet: the runner's log is the record
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", port), H)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self._server.server_address[1]

    def close(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    # ---------------------------------------------------------------- the tick
    def tick(self, t: float) -> None:
        while self.pending and self.t0 + float(self.pending[0]["t"]) <= t + 1e-9:
            self.apply(t, self.pending.pop(0))
        while True:
            try:
                msg = self.live.get_nowait()
            except queue.Empty:
                break
            self.apply(t, msg)

    def apply(self, t: float, msg: dict) -> dict:
        c = msg.get("cmd")
        try:
            if c == "fail_uav":
                res = self.switch_off(t, msg["name"])
            elif c == "radio":
                res = self.radio(t, msg["name"], bool(msg.get("on", False)))
            elif c == "set_param":
                res = self.set_param(t, msg["name"], float(msg["value"]))
            elif c == "emergency":
                res = self.emergency(t, float(msg["x"]), float(msg["y"]))
            elif c == "gcs_outage":
                res = self.gcs_outage(t, bool(msg.get("on", True)))
            else:
                res = {"error": f"unknown command {c}"}
        except (KeyError, ValueError) as e:
            res = {"error": f"{type(e).__name__}: {e}"}
        if "error" in res:
            self.r.rec.event({"t": round(t, 3), "ev": "inject_refused", "cmd": c, "msg": msg, **res})
        self.applied.append({"t": t, "msg": msg, **res})
        return res

    def _disturb(self, t: float, kind: str, **kw) -> dict:
        rec = {"t": round(t, 3), "ev": "disturbance", "kind": kind, **kw}
        if self.r.t_start is not None:
            rec["mission_t"] = round(t - self.r.t_start, 3)
        self.r.rec.event(rec)
        return {"ok": True}

    # ---------------------------------------------------------------- commands
    def switch_off(self, t: float, name: str) -> dict:
        r = self.r
        if name not in r.agents:
            return {"error": f"no drone {name}"}
        if name in r.switched_off:
            return {"error": f"{name} already switched off"}
        ag = r.agents[name]
        where = r.slot_of(name)
        r.switched_off.add(name)
        r.radio_off.add(name)
        r.net.drop_node_queue(name)
        if r.conveyor is not None and getattr(ag, "conv", None) is not None:
            ag.switch_off(t)                              # 07 D145: the agent keeps its schedule until the route
            r.gcs.switch_off(name, t)                     # the GCS issued it: judged lost now, route planned there
            return self._disturb(t, "uav_failure", drone=name, mode="switch_off", **where)
        r.pilots[name].land_here = True                  # no route outside conveyor mode: down where it is
        ag.state = "FAILED"
        return self._disturb(t, "uav_failure", drone=name, mode="switch_off_land_here", **where)

    def radio(self, t: float, name: str, on: bool) -> dict:
        r = self.r
        if name not in r.agents:
            return {"error": f"no drone {name}"}
        if name in r.switched_off and on:
            return {"error": f"{name} is switched off"}
        if on:
            r.radio_off.discard(name)
        else:
            r.radio_off.add(name)
            r.net.drop_node_queue(name)
        return self._disturb(t, "radio_on" if on else "radio_out", drone=name)

    def set_param(self, t: float, name: str, value: float) -> dict:
        r = self.r
        if name == "t_max_battery_min":
            got = r.live.set("t_max_battery_s", value * 60.0)
            for n, ag in r.agents.items():
                pil, L = r.pilots.get(n), r.links[n]
                airborne = pil is not None and pil.airborne and L.tel.pos is not None
                # the twin's rule (`Simulation.set_param`): a drone whose new budget is below its own return
                # trigger keeps the trigger level, so it turns home at once instead of running flat
                need = ag.energy_home_j(tuple(L.tel.pos)) if airborne else 0.0
                r.batt[n].rescale_capacity(r.power, got, ag.cfg.k_safety * need)
            self._disturb(t, "param", name="T_MAX_BATTERY", value=got / 60.0)
            return {"value": got / 60.0}
        if name == "loss":                       # the panel's packet loss on every link (11 §3), share 0..1
            r.net.loss = got = min(max(value, 0.0), 1.0)
            self._disturb(t, "param", name="loss", value=got)
            return {"value": got}
        if name not in PARAMS:
            return {"error": f"unknown parameter {name}"}
        got = r.live.set(PARAMS[name], value)
        self._disturb(t, "param", name=name, value=got)
        return {"value": got}

    def gcs_outage(self, t: float, on: bool) -> dict:
        """The twin's `Simulation.gcs_outage`: the GCS node drops off the radio and its brain waits until restored."""
        self.r.gcs_up = not on
        return self._disturb(t, "gcs_outage" if on else "gcs_restored")

    def emergency(self, t: float, x: float, y: float) -> dict:
        self.r.gcs.emergency(x, y, t)
        return self._disturb(t, "emergency", x=round(x, 1), y=round(y, 1))


def send(port: int, msg: dict[str, Any], host: str = "127.0.0.1") -> dict:
    """Post one panel message to a running runner's endpoint."""
    import urllib.request
    req = urllib.request.Request(f"http://{host}:{port}/command", data=json.dumps(msg).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Send one control-panel command to a running uavsim runner.")
    ap.add_argument("action", choices=("send",))
    ap.add_argument("port", type=int)
    ap.add_argument("message", help='the panel message, e.g. \'{"cmd": "fail_uav", "name": "ardupilot_iris_gimbal_7"}\'')
    a = ap.parse_args()
    print(json.dumps(send(a.port, json.loads(a.message))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
