"""The uavsim runner against a fake fleet (05 W2.1): fake ArduCopters that obey GUIDED, arm, take-off,
velocity setpoints and land, sharing one simulated clock. No simulator, no camera. Checks that our
unchanged autonomy launches the drones one by one, flies them, brings them home on the battery and
lands each on its own pad, with no RTL ever sent. Skipped where pymavlink is not installed."""

from __future__ import annotations

import math
from collections import deque

import numpy as np
import pytest

pytest.importorskip("pymavlink")

from pymavlink import mavutil  # noqa: E402

from cdawn.backends.uavsim import runner as R  # noqa: E402
from cdawn.backends.uavsim.link import MavLink  # noqa: E402
from cdawn.config.manifest import parse_manifest  # noqa: E402

ML = mavutil.mavlink
DT = 0.1                      # fake world step, simulated seconds per blocking receive
PADS = [(-356.0, -15.0), (-356.0, -9.0)]


def enc(msg, src):
    return ML.MAVLink(None).parse_char(msg.pack(ML.MAVLink(None, srcSystem=src, srcComponent=1)))


class World:
    def __init__(self):
        self.t = 30.0
        self.drones: list["FakeCopter"] = []

    def tick(self):
        self.t = round(self.t + DT, 6)
        for d in self.drones:
            d.physics()


class Mav:
    def __init__(self, d):
        self.d = d

    def command_long_send(self, sysid, comp, cmd, conf, *p):
        self.d.command(cmd, p)

    def set_position_target_local_ned_send(self, tb, sysid, comp, frame, mask, x, y, z, vx, vy, vz, *rest):
        if mask & ML.POSITION_TARGET_TYPEMASK_VX_IGNORE:   # position target: fly to it (P-controller, 2 m/s cap)
            err = np.array([y, x, -z]) - self.d.pos
            v = 0.8 * err
            h = float(np.hypot(v[0], v[1]))
            if h > 2.0:
                v[:2] *= 2.0 / h
            self.d.vel_sp = v
        else:
            self.d.vel_sp = np.array([vy, vx, -vz])         # NED → ENU
        self.d.t_sp = self.d.w.t

    def param_request_read_send(self, *a):
        pass


class FakeCopter:
    def __init__(self, w: World, sysid: int, pad):
        self.w, self.sysid = w, sysid
        self.pos = np.array([pad[0], pad[1], 0.195])
        self.vel = np.zeros(3)
        self.vel_sp = np.zeros(3)
        self.t_sp = -1e9
        self.mode, self.armed = ML.COPTER_MODE_STABILIZE, False
        self.takeoff_to: float | None = None
        self.landing = False
        self.q: deque = deque()
        self.mav = Mav(self)
        self.commands: list[int] = []
        self.landed_at: list[tuple] = []
        self.max_alt = 0.0
        w.drones.append(self)
        self.hb()

    def hb(self):
        base = ML.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED | (ML.MAV_MODE_FLAG_SAFETY_ARMED if self.armed else 0)
        self.q.append(enc(ML.MAVLink_heartbeat_message(ML.MAV_TYPE_QUADROTOR, ML.MAV_AUTOPILOT_ARDUPILOTMEGA,
                                                       base, self.mode, 4, 3), self.sysid))

    def command(self, cmd, p):
        self.commands.append(cmd)
        ok = ML.MAV_RESULT_ACCEPTED
        if cmd == ML.MAV_CMD_DO_SET_MODE:
            self.mode = int(p[1])
        elif cmd == ML.MAV_CMD_COMPONENT_ARM_DISARM:
            ok = ok if self.mode == ML.COPTER_MODE_GUIDED else ML.MAV_RESULT_FAILED
            self.armed = self.armed or ok == ML.MAV_RESULT_ACCEPTED
        elif cmd == ML.MAV_CMD_NAV_TAKEOFF:
            self.takeoff_to = float(p[6])
        elif cmd == ML.MAV_CMD_NAV_LAND:
            self.landing, self.mode = True, ML.COPTER_MODE_LAND
        self.q.append(enc(ML.MAVLink_command_ack_message(cmd, ok), self.sysid))
        self.hb()

    def physics(self):
        if not self.armed:
            self.vel[:] = 0
        elif self.landing:                                  # LAND: brake sideways, then descend
            self.vel = np.array([self.vel[0] * 0.7, self.vel[1] * 0.7, -1.0])
            if self.pos[2] <= 0.2:
                self.pos[2], self.armed, self.landing, self.vel = 0.195, False, False, np.zeros(3)
                self.landed_at.append(tuple(self.pos[:2]))
        elif self.takeoff_to is not None and self.pos[2] < self.takeoff_to - 0.1:
            self.vel = np.array([0.0, 0.0, 2.5])
        else:
            self.takeoff_to = None
            target = self.vel_sp if self.w.t - self.t_sp < 3.0 else np.zeros(3)
            self.vel = self.vel + np.clip(target - self.vel, -0.5, 0.5)       # 5 m/s² response
        self.pos = self.pos + self.vel * DT
        self.max_alt = max(self.max_alt, self.pos[2])
        tb = int(self.w.t * 1000)
        n, e, dn = self.pos[1], self.pos[0], -self.pos[2]
        self.q.append(enc(ML.MAVLink_local_position_ned_message(tb, n, e, dn, self.vel[1], self.vel[0],
                                                                -self.vel[2]), self.sysid))
        self.q.append(enc(ML.MAVLink_attitude_message(tb, 0, 0, 0, 0, 0, 0), self.sysid))
        if int(self.w.t * 10) % 10 == 0:
            self.hb()
            on = ML.MAV_LANDED_STATE_ON_GROUND if not self.armed else ML.MAV_LANDED_STATE_IN_AIR
            self.q.append(enc(ML.MAVLink_extended_sys_state_message(0, on), self.sysid))
            self.q.append(enc(ML.MAVLink_gps_raw_int_message(0, 3, 0, 0, 0, 0, 0, 0, 0, 10), self.sysid))
            fl = ML.ESTIMATOR_POS_HORIZ_ABS | ML.ESTIMATOR_PRED_POS_HORIZ_ABS
            self.q.append(enc(ML.MAVLink_ekf_status_report_message(fl, 0, 0, 0, 0, 0), self.sysid))

    # the connection interface MavLink uses
    def recv_match(self, blocking=False, timeout=None):
        if not self.q and blocking:
            self.w.tick()
        return self.q.popleft() if self.q else None

    def mode_mapping(self):
        return {v: k for k, v in mavutil.mode_mapping_acm.items()}

    def close(self):
        pass


class NoCamera:
    errors: list = []

    def start(self):
        pass

    def take(self, name):
        return []

    def stats(self):
        return {}

    def stop(self):
        pass


def manifest():
    vehicles = [{"name": f"d{i}", "sysid": i + 1, "spawn": {"enu": [x, y, 0.195, 0, 0, 0]},
                 "endpoints": {"mavlink": "fake"},
                 "capabilities": {"sensors": [{"kind": "camera.rgb", "ros": {"topic": f"/d{i}/cam"}}]}}
                for i, (x, y) in enumerate(PADS)]
    return parse_manifest({"world": {"name": "rescue", "origin": {"latitude_deg": 0.0, "longitude_deg": 0.0}},
                           "roi": {"mission_extent_enu": [-250, 250, -250, 250]},
                           "gcs": {"pose_enu": [-365, 0, 0, 0, 0, 0], "pads": 24},
                           "targets": {"roi_count": 10, "marker": {"dictionary": "4x4_50", "size_m": 3.0,
                                                                    "ids": list(range(10))}},
                           "vehicles": vehicles}, "<test>")


@pytest.fixture
def short_battery(tmp_path):
    p = tmp_path / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 4\n", encoding="utf-8")
    return str(p)


def test_runner_launches_flies_returns_and_lands_on_own_pads(short_battery, tmp_path):
    w = World()
    m = manifest()
    copters = {v.name: FakeCopter(w, v.sysid, v.spawn_enu) for v in m.vehicles}
    links = {v.name: MavLink(v, source_system=250, conn=copters[v.name]) for v in m.vehicles}
    r = R.Runner(scenario="uavsim_forest_500", out=tmp_path / "run", manifest=m, params_path=short_battery,
                 links=links, feed=NoCamera(), decoder=object())
    r.connect()
    launch_until = r.t + 60.0
    while r.t < 900.0:
        r.step(allow_launch=r.t < launch_until)
        if r.t >= launch_until and r.all_home():
            break
    s = r.finish("test")
    assert r.all_home(), s["phases"]
    for name, c in copters.items():
        assert c.max_alt > 10.0, f"{name} never climbed"
        assert c.landed_at, f"{name} never landed"
        x, y = c.landed_at[-1]
        assert math.dist((x, y), m.vehicle(name).spawn_enu[:2]) < 0.5, f"{name} landed off centre at {x, y}"
        assert ML.MAV_CMD_NAV_RETURN_TO_LAUNCH not in c.commands
    ends = [e for e in r.rec.events if e.get("ev") == "sortie_end"]
    assert len(ends) >= len(copters) and all(e["how"] == "landed" for e in ends)
    assert all(e["duration_s"] <= 4 * 60 for e in ends)          # sortie cap: T_MAX_BATTERY 4 min
    takeoffs = sorted(e["t"] for e in r.rec.events if e.get("ev") == "pilot_takeoff")
    assert len(takeoffs) >= 2 and takeoffs[1] > takeoffs[0]      # one after the other, never together
