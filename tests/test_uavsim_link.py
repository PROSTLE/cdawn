"""MAVLink link for the organisers' simulator (05 W1.2, docs/10 §4), tested offline against a fake
connection that speaks real MAVLink-encoded messages. Skipped where pymavlink is not installed
(the twin's Docker image does not carry it)."""

from __future__ import annotations

import math
from collections import deque

import pytest

pytest.importorskip("pymavlink")

from pymavlink import mavutil  # noqa: E402

from cdawn.backends.uavsim import link as L  # noqa: E402
from cdawn.config.manifest import SensorSpec, VehicleSpec  # noqa: E402

ML = mavutil.mavlink
SYSID = 3
ENDPOINT = "udp" + ":127.0.0.1:1"          # not a real port: the fake never opens it


def vehicle(sysid: int = SYSID) -> VehicleSpec:
    return VehicleSpec(name="drone_x", sysid=sysid, spawn_enu=(-10.0, 5.0, 0.2, 0.0), mavlink=ENDPOINT,
                       extra_out=(), sensors=(SensorSpec("camera.rgb", "/drone_x/cam", 10.0),))


def encode(msg, src: int = SYSID, comp: int = ML.MAV_COMP_ID_AUTOPILOT1):
    """Round-trip through the real encoder/decoder so headers (source system) are genuine."""
    buf = msg.pack(ML.MAVLink(None, srcSystem=src, srcComponent=comp))
    return ML.MAVLink(None).parse_char(buf)


class FakeMav:
    def __init__(self, conn: "FakeConn"):
        self.conn = conn
        self.commands: list[tuple] = []
        self.setpoints: list[tuple] = []

    def command_long_send(self, sysid, compid, command, confirmation, *p):
        self.commands.append((command, p))
        self.conn.on_command(command, p)

    def set_position_target_local_ned_send(self, *a):
        self.setpoints.append(a)

    def param_request_read_send(self, sysid, compid, name, index):
        self.conn.q.append(encode(ML.MAVLink_param_value_message(name, 7.0, ML.MAV_PARAM_TYPE_REAL32, 1, 0),
                                  src=self.conn.sysid))


class FakeConn:
    """Answers commands like ArduCopter: ack, mode change, arming; time advances `dt` per message."""

    def __init__(self, sysid: int = SYSID, dt: float = 0.1, ack_result: int = ML.MAV_RESULT_ACCEPTED,
                 silent: bool = False):
        self.sysid = sysid
        self.mav = FakeMav(self)
        self.q: deque = deque()
        self.t_ms = 1000
        self.dt_ms = int(dt * 1000)
        self.ack_result = ack_result
        self.custom_mode = ML.COPTER_MODE_STABILIZE
        self.armed = False
        self.silent = silent
        self.pos_ned = (-15.0, -356.0, 0.0)
        self.closed = False
        self.heartbeat()

    def heartbeat(self):
        base = ML.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED | (ML.MAV_MODE_FLAG_SAFETY_ARMED if self.armed else 0)
        self.q.append(encode(ML.MAVLink_heartbeat_message(ML.MAV_TYPE_QUADROTOR, ML.MAV_AUTOPILOT_ARDUPILOTMEGA,
                                                          base, self.custom_mode, ML.MAV_STATE_STANDBY, 3),
                             src=self.sysid))

    def on_command(self, command, p):
        if self.ack_result == ML.MAV_RESULT_ACCEPTED:
            if command == ML.MAV_CMD_DO_SET_MODE:
                self.custom_mode = int(p[1])
            elif command == ML.MAV_CMD_COMPONENT_ARM_DISARM:
                self.armed = bool(p[0])
        self.q.append(encode(ML.MAVLink_command_ack_message(command, self.ack_result), src=self.sysid))
        self.heartbeat()

    def recv_match(self, blocking=False, timeout=None):
        if self.silent:
            return None
        if self.q:
            return self.q.popleft()
        if not blocking:
            return None
        self.t_ms += self.dt_ms
        n, e, d = self.pos_ned
        return encode(ML.MAVLink_local_position_ned_message(self.t_ms, n, e, d, 1.0, 2.0, -0.5), src=self.sysid)

    def mode_mapping(self):
        return {v: k for k, v in mavutil.mode_mapping_acm.items()}

    def close(self):
        self.closed = True


def connected(**kw) -> tuple[L.MavLink, FakeConn]:
    conn = FakeConn(**kw)
    link = L.MavLink(vehicle(), source_system=250, conn=conn)
    link.connect()
    return link, conn


def test_frames_ned_enu_and_yaw():
    assert L.ned_to_enu(1.0, 2.0, 3.0) == (2.0, 1.0, -3.0)
    assert L.enu_to_ned(*L.ned_to_enu(1.0, 2.0, 3.0)) == (1.0, 2.0, 3.0)
    assert L.yaw_ned_to_enu(0.0) == pytest.approx(math.pi / 2)        # north
    assert L.yaw_ned_to_enu(math.pi / 2) == pytest.approx(0.0)        # east


def test_position_is_world_enu_from_local_ned():
    link, conn = connected()
    link.wait_until(lambda: link.tel.pos is not None, 5.0, "pos")
    # home is the forest centre (MAN §1): NED (-15, -356) is ENU (-356, -15), on the apron
    assert link.tel.pos == pytest.approx((-356.0, -15.0, 0.0))
    assert link.tel.vel == pytest.approx((2.0, 1.0, 0.5))


def test_rtl_is_refused_in_every_form_and_never_sent():
    link, conn = connected()
    names = {v: k for k, v in mavutil.mode_mapping_acm.items()}
    for mid in L.FORBIDDEN_MODE_IDS:
        with pytest.raises(L.ForbiddenCommand):
            link.set_mode(mavutil.mode_mapping_acm[mid])
    with pytest.raises(L.ForbiddenCommand):
        link.command_long(ML.MAV_CMD_NAV_RETURN_TO_LAUNCH)
    assert conn.mav.commands == []
    assert names                                                       # mapping was usable


def test_wrong_system_id_is_rejected():
    conn = FakeConn(sysid=SYSID + 1)
    link = L.MavLink(vehicle(), source_system=250, conn=conn)
    with pytest.raises(L.WrongVehicle):
        link.connect()


def test_mode_arm_and_ack_flow():
    link, conn = connected()
    link.set_mode("GUIDED")
    assert link.tel.custom_mode == ML.COPTER_MODE_GUIDED and link.tel.mode == "GUIDED"
    link.arm()
    assert link.tel.armed
    sent = [c for c, _ in conn.mav.commands]
    assert sent == [ML.MAV_CMD_DO_SET_MODE, ML.MAV_CMD_COMPONENT_ARM_DISARM]


def test_refusal_raises():
    link, conn = connected(ack_result=ML.MAV_RESULT_DENIED)
    with pytest.raises(L.CommandRejected):
        link.gimbal_pitch(-90.0)


def test_deadline_is_simulation_time_not_wall_time():
    link, conn = connected(dt=0.5)
    link.wait_until(lambda: link.t is not None, 5.0, "time")
    t0 = link.t
    with pytest.raises(L.LinkTimeout):
        link.wait_until(lambda: False, 3.0, "never")
    # the timeout fired after about 3 s of simulation time, however fast the wall clock ran
    assert 3.0 < link.t - t0 <= 3.0 + 2 * 0.5


def test_silence_is_a_stall():
    conn = FakeConn(silent=True)
    link = L.MavLink(vehicle(), source_system=250, conn=conn, stall_wall_s=0.05, poll_wall_s=0.01)
    with pytest.raises(L.LinkStalled):
        link.connect()


def test_velocity_setpoint_is_ned_velocity_only():
    link, conn = connected()
    link.wait_until(lambda: link.t is not None, 5.0, "time")
    link.velocity_enu(1.0, 2.0, 3.0)
    a = conn.mav.setpoints[-1]
    frame, mask = a[3], a[4]
    vn, ve, vd = a[8], a[9], a[10]
    assert frame == ML.MAV_FRAME_LOCAL_NED
    assert (vn, ve, vd) == (2.0, 1.0, -3.0)
    assert mask & ML.POSITION_TARGET_TYPEMASK_X_IGNORE and not mask & ML.POSITION_TARGET_TYPEMASK_VX_IGNORE
    assert mask & ML.POSITION_TARGET_TYPEMASK_YAW_IGNORE


def test_pose_interpolation_in_simulation_time():
    link, _ = connected()
    link.poses.extend([L.PoseSample(10.0, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
                       L.PoseSample(11.0, (10.0, -2.0, 4.0), (1.0, 0.0, 0.0))])
    p = link.pose_at(10.25)
    assert p.pos == pytest.approx((2.5, -0.5, 1.0))
    assert link.pose_at(5.0).t == 10.0 and link.pose_at(99.0).t == 11.0


def test_parameter_read():
    link, _ = connected()
    assert link.param_get("FENCE_ENABLE") == 7.0
    assert link.params["FENCE_ENABLE"] == 7.0
