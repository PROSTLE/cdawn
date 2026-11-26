"""One MAVLink link per drone, for the organisers' simulator (docs/10 §4, plan step W1.2).

Everything about the drone comes from the manifest (`VehicleSpec`: endpoint, system id, spawn
pose); nothing here is typed as a literal (docs/04).

Frames. `uavsim` starts every ArduPilot with its home at the world origin (the forest centre,
MAN §1), so `LOCAL_POSITION_NED` is already in world coordinates: east = x, north = y, down = −z
(S4). The link converts to ENU once, here, and everything above it works in ENU.

Time. Every deadline is in **simulation seconds**, read from the autopilot's `time_boot_ms`,
which advances with simulation time because SITL runs in lock-step with Gazebo (MAN §9). The
wall clock is used for one thing only: noticing that no message has arrived at all for
`stall_wall_s`, which is how a frozen lock-step simulation shows itself (simulation time stops,
so it cannot measure its own stall). It never decides behaviour.

Never RTL (S6): home is the forest centre, so RTL flies into the forest. `set_mode` refuses every
return-to-launch mode and `command_long` refuses the return-to-launch command. To come home, fly
to the spawn pose from the manifest and land there (`land_here` once above the pad).
"""

from __future__ import annotations

import math
import time
from bisect import bisect_left
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

from pymavlink import mavutil

from cdawn.config.manifest import VehicleSpec

ML = mavutil.mavlink
MS_PER_S = 1000.0          # unit conversion: MAVLink time_boot_ms <-> seconds

# Return-to-launch in every form ArduCopter offers. Refused by set_mode / command_long (S6).
FORBIDDEN_MODE_IDS = frozenset({ML.COPTER_MODE_RTL, ML.COPTER_MODE_SMART_RTL, ML.COPTER_MODE_AUTO_RTL})
FORBIDDEN_COMMANDS = frozenset({ML.MAV_CMD_NAV_RETURN_TO_LAUNCH})

ACK_OK = (ML.MAV_RESULT_ACCEPTED,)
ACK_RETRYABLE = (ML.MAV_RESULT_TEMPORARILY_REJECTED, ML.MAV_RESULT_IN_PROGRESS)

# Velocity-only setpoint in LOCAL_NED: ignore position, acceleration, yaw rate (and yaw unless given).
_IGNORE_POS = (ML.POSITION_TARGET_TYPEMASK_X_IGNORE | ML.POSITION_TARGET_TYPEMASK_Y_IGNORE
               | ML.POSITION_TARGET_TYPEMASK_Z_IGNORE)
_IGNORE_VEL = (ML.POSITION_TARGET_TYPEMASK_VX_IGNORE | ML.POSITION_TARGET_TYPEMASK_VY_IGNORE
               | ML.POSITION_TARGET_TYPEMASK_VZ_IGNORE)
_IGNORE_ACC = (ML.POSITION_TARGET_TYPEMASK_AX_IGNORE | ML.POSITION_TARGET_TYPEMASK_AY_IGNORE
               | ML.POSITION_TARGET_TYPEMASK_AZ_IGNORE)
_IGNORE_YAW = ML.POSITION_TARGET_TYPEMASK_YAW_IGNORE
_IGNORE_YAW_RATE = ML.POSITION_TARGET_TYPEMASK_YAW_RATE_IGNORE


class LinkError(RuntimeError):
    """Base class for link failures."""


class WrongVehicle(LinkError):
    """The endpoint answered with a system id other than the manifest's."""


class ForbiddenCommand(LinkError):
    """A command the rules forbid (RTL, S6)."""


class CommandRejected(LinkError):
    """The autopilot answered a command with a refusal."""


class LinkTimeout(LinkError):
    """A condition was not met within its deadline in simulation seconds."""


class LinkStalled(LinkError):
    """No message at all for `stall_wall_s`: the simulation or the link has stopped."""


def ned_to_enu(n: float, e: float, d: float) -> tuple[float, float, float]:
    return (e, n, -d)


def enu_to_ned(x: float, y: float, z: float) -> tuple[float, float, float]:
    return (y, x, -z)


def yaw_ned_to_enu(yaw_ned: float) -> float:
    """NED yaw (0 = north, clockwise) → ENU yaw (0 = east, counter-clockwise), wrapped to (−π, π]."""
    return _wrap(math.pi / 2 - yaw_ned)


def _wrap(a: float) -> float:
    return math.atan2(math.sin(a), math.cos(a))


@dataclass
class PoseSample:
    t: float                                     # simulation seconds (autopilot boot time)
    pos: tuple[float, float, float]              # ENU, metres, world frame
    vel: tuple[float, float, float]              # ENU, m/s


@dataclass
class AttitudeSample:
    t: float
    roll: float                                  # rad, ENU body convention as reported
    pitch: float
    yaw: float                                   # ENU yaw, rad


@dataclass
class Telemetry:
    """Latest state of one drone, stamped with simulation time."""

    t: float | None = None
    pos: tuple[float, float, float] | None = None
    vel: tuple[float, float, float] | None = None
    roll: float | None = None
    pitch: float | None = None
    yaw: float | None = None
    rel_alt_m: float | None = None               # GLOBAL_POSITION_INT.relative_alt (above home)
    armed: bool = False
    custom_mode: int | None = None
    mode: str | None = None
    landed_state: int | None = None
    gimbal_pitch_deg: float | None = None        # from GIMBAL_DEVICE_ATTITUDE_STATUS when sent
    gps_fix: int | None = None                   # GPS_RAW_INT.fix_type (3 = 3D fix)
    ekf_flags: int | None = None                 # EKF_STATUS_REPORT.flags
    heartbeats: int = 0
    statustext: deque = field(default_factory=lambda: deque(maxlen=200))   # (t, text), newest last


class MavLink:
    """A MAVLink connection to one drone, built from its manifest entry.

    `conn` may be passed in (tests use a fake); otherwise one is opened on the manifest endpoint.
    Exactly one process may listen on a drone's endpoint (S7): the runner owns every link.
    """

    def __init__(self, vehicle: VehicleSpec, *, source_system: int, source_component: int = 0,
                 conn: Any | None = None, stall_wall_s: float = 30.0, poll_wall_s: float = 0.05,
                 history: int = 4096, log: Callable[[dict], None] | None = None):
        if not vehicle.mavlink:
            raise LinkError(f"{vehicle.name}: the manifest gives no MAVLink endpoint")
        self.vehicle = vehicle
        self.sysid = vehicle.sysid
        self.compid = ML.MAV_COMP_ID_AUTOPILOT1
        self._source = (source_system, source_component or ML.MAV_COMP_ID_MISSIONPLANNER)
        self.conn = conn
        self.stall_wall_s = stall_wall_s
        self.poll_wall_s = poll_wall_s
        self.tel = Telemetry()
        self.poses: deque[PoseSample] = deque(maxlen=history)
        self.attitudes: deque[AttitudeSample] = deque(maxlen=history)
        self._acks: dict[int, tuple[int, float | None]] = {}
        self._last_rx_wall = time.monotonic()
        self._log = log or (lambda event: None)
        self._modes: dict[str, int] = {}
        self.params: dict[str, float] = {}           # autopilot parameters read so far (PARAM_VALUE)
        self.on_setpoint: Callable[[str, tuple, float | None], None] | None = None   # mission log only (07 D241)
        self.ap_msgs = 0                             # messages from this drone's own autopilot so far (07 D232)

    # ------------------------------------------------------------------ connection
    def connect(self) -> None:
        """Open the endpoint (unless a connection was given) and wait for this drone's heartbeat."""
        if self.conn is None:
            self.conn = mavutil.mavlink_connection(self.vehicle.mavlink, source_system=self._source[0],
                                                   source_component=self._source[1])
        self._last_rx_wall = time.monotonic()
        while self.tel.heartbeats == 0:
            self._recv_once()
        mapping = None
        try:
            mapping = self.conn.mode_mapping()
        except Exception:                                      # older pymavlink / fake connection
            mapping = None
        self._modes = dict(mapping) if mapping else {v: k for k, v in mavutil.mode_mapping_acm.items()}
        self._log({"ev": "connected", "vehicle": self.vehicle.name, "sysid": self.sysid,
                   "endpoint": self.vehicle.mavlink})

    @property
    def t(self) -> float | None:
        """Current simulation time, seconds (None until the first timed message)."""
        return self.tel.t

    # ------------------------------------------------------------------ receiving
    def pump(self, block: bool = False) -> int:
        """Read every message waiting (blocking for the first one if asked). Returns the count."""
        n = 0
        if block:
            n += self._recv_once()
        while True:
            msg = self.conn.recv_match(blocking=False)
            if msg is None:
                break
            self._handle(msg)
            n += 1
        return n

    def _recv_once(self) -> int:
        msg = self.conn.recv_match(blocking=True, timeout=self.poll_wall_s)
        if msg is None:
            if time.monotonic() - self._last_rx_wall > self.stall_wall_s:
                raise LinkStalled(f"{self.vehicle.name}: no MAVLink message for {self.stall_wall_s} s "
                                  "(simulation frozen or link lost; `uavsim verify --live` names the stalled drone)")
            return 0
        self._handle(msg)
        return 1

    def _handle(self, msg: Any) -> None:
        self._last_rx_wall = time.monotonic()
        mtype = msg.get_type()
        if mtype == "BAD_DATA":
            return
        src = msg.get_srcSystem()
        if src != self.sysid:
            # MAVProxy's own heartbeat (type GCS) is expected; an autopilot with another id is not.
            if (mtype == "HEARTBEAT" and msg.get_srcComponent() == self.compid
                    and getattr(msg, "type", None) != ML.MAV_TYPE_GCS):
                raise WrongVehicle(f"{self.vehicle.mavlink}: heartbeat from system {src}, "
                                   f"manifest says {self.sysid} ({self.vehicle.name})")
            return
        self.ap_msgs += 1
        tb = getattr(msg, "time_boot_ms", None)
        if tb is not None:
            ts = tb / MS_PER_S
            if self.tel.t is None or ts > self.tel.t:
                self.tel.t = ts
        tel = self.tel
        if mtype == "HEARTBEAT":
            if msg.get_srcComponent() != self.compid:
                return
            tel.heartbeats += 1
            tel.armed = bool(msg.base_mode & ML.MAV_MODE_FLAG_SAFETY_ARMED)
            tel.custom_mode = int(msg.custom_mode)
            tel.mode = next((name for name, mid in self._modes.items() if mid == tel.custom_mode), None) \
                if self._modes else None
        elif mtype == "LOCAL_POSITION_NED":
            pos = ned_to_enu(msg.x, msg.y, msg.z)
            vel = ned_to_enu(msg.vx, msg.vy, msg.vz)
            tel.pos, tel.vel = pos, vel
            self.poses.append(PoseSample(msg.time_boot_ms / MS_PER_S, pos, vel))
        elif mtype == "ATTITUDE":
            tel.roll, tel.pitch, tel.yaw = msg.roll, msg.pitch, yaw_ned_to_enu(msg.yaw)
            self.attitudes.append(AttitudeSample(msg.time_boot_ms / MS_PER_S, tel.roll, tel.pitch, tel.yaw))
        elif mtype == "GLOBAL_POSITION_INT":
            tel.rel_alt_m = msg.relative_alt / MS_PER_S   # mm → m, same factor
        elif mtype == "EXTENDED_SYS_STATE":
            tel.landed_state = int(msg.landed_state)
        elif mtype == "COMMAND_ACK":
            self._acks[int(msg.command)] = (int(msg.result), tel.t)
            self._log({"ev": "ack", "t": tel.t, "command": int(msg.command), "result": int(msg.result)})
        elif mtype == "GIMBAL_DEVICE_ATTITUDE_STATUS":
            w, x, y, z = msg.q
            sinp = 2.0 * (w * y - z * x)
            tel.gimbal_pitch_deg = math.degrees(math.asin(max(-1.0, min(1.0, sinp))))
        elif mtype == "GPS_RAW_INT":
            tel.gps_fix = int(msg.fix_type)
        elif mtype == "EKF_STATUS_REPORT":
            tel.ekf_flags = int(msg.flags)
        elif mtype == "PARAM_VALUE":
            pid = msg.param_id
            pid = pid.decode() if isinstance(pid, bytes) else str(pid)
            self.params[pid.rstrip("\x00")] = float(msg.param_value)
        elif mtype == "STATUSTEXT":
            text = str(msg.text).rstrip("\x00")
            tel.statustext.append((tel.t, text))
            self._log({"ev": "statustext", "t": tel.t, "text": text})

    # ------------------------------------------------------------------ waiting (simulation time)
    def wait_until(self, pred: Callable[[], bool], timeout_sim_s: float, what: str,
                   tick: Callable[[], None] | None = None) -> None:
        """Block until `pred()` holds; fail after `timeout_sim_s` of simulation time.

        `tick` runs after every batch of messages (e.g. to keep re-sending a setpoint).
        """
        while self.tel.t is None:
            self._recv_once()
        t0 = self.tel.t
        while True:
            self.pump(block=True)
            if tick:
                tick()
            if pred():
                return
            if self.tel.t - t0 > timeout_sim_s:
                raise LinkTimeout(f"{self.vehicle.name}: {what} not reached in {timeout_sim_s} s of simulation time")

    def wait_sim(self, seconds: float, tick: Callable[[], None] | None = None) -> None:
        """Let `seconds` of simulation time pass while reading telemetry."""
        while self.tel.t is None:
            self._recv_once()
        t_end = self.tel.t + seconds
        self.wait_until(lambda: self.tel.t >= t_end, seconds + 1.0, f"{seconds} s wait", tick)

    # ------------------------------------------------------------------ commands
    def command_long(self, command: int, *params: float, timeout_sim_s: float = 5.0, attempts: int = 3) -> int:
        """Send a COMMAND_LONG and wait for its acknowledgement. Returns the MAV_RESULT.

        Raises `ForbiddenCommand` for RTL, `CommandRejected` on a refusal, `LinkTimeout` if no
        acknowledgement arrives after `attempts` sends.
        """
        last = None
        for attempt in range(attempts):
            self.send_command(command, *params, confirmation=attempt)
            try:
                self.wait_until(lambda: command in self._acks, timeout_sim_s, f"ack of command {command}")
            except LinkTimeout as e:
                last = e
                continue
            result, _ = self._acks[command]
            if result in ACK_OK:
                return result
            if result in ACK_RETRYABLE:
                last = CommandRejected(f"command {command}: result {result}")
                continue
            raise CommandRejected(f"{self.vehicle.name}: command {command} refused, MAV_RESULT {result}")
        raise last if last else LinkTimeout(f"command {command}: no acknowledgement")

    def param_get(self, name: str, timeout_sim_s: float = 5.0, attempts: int = 3) -> float:
        """Read one autopilot parameter (PARAM_REQUEST_READ → PARAM_VALUE)."""
        self.params.pop(name, None)
        for _ in range(attempts):
            self.conn.mav.param_request_read_send(self.sysid, self.compid, name.encode(), -1)
            try:
                self.wait_until(lambda: name in self.params, timeout_sim_s, f"parameter {name}")
                return self.params[name]
            except LinkTimeout:
                continue
        raise LinkTimeout(f"{self.vehicle.name}: parameter {name} not received")

    def send_command(self, command: int, *params: float, confirmation: int = 0) -> None:
        """Send a COMMAND_LONG without waiting (the runner polls `ack`). Refuses RTL (S6)."""
        if command in FORBIDDEN_COMMANDS:
            raise ForbiddenCommand("return-to-launch flies into the forest (S6): fly to the own pad and land")
        p = list(params) + [0.0] * (7 - len(params))
        self._acks.pop(command, None)
        self.conn.mav.command_long_send(self.sysid, self.compid, command, confirmation, *p[:7])
        self._log({"ev": "command", "t": self.tel.t, "command": command, "params": p[:7], "attempt": confirmation})

    def ack(self, command: int) -> int | None:
        """The MAV_RESULT of the last acknowledgement of `command` since it was sent, or None."""
        a = self._acks.get(command)
        return None if a is None else a[0]

    @property
    def ready_to_fly(self) -> bool:
        """3D GPS fix and an EKF absolute horizontal position: arming should pass pre-arm checks."""
        f = self.tel.ekf_flags
        return (self.tel.gps_fix is not None and self.tel.gps_fix >= ML.GPS_FIX_TYPE_3D_FIX and f is not None
                and bool(f & ML.ESTIMATOR_PRED_POS_HORIZ_ABS) and bool(f & ML.ESTIMATOR_POS_HORIZ_ABS))

    def request_rates(self, rates_hz: Mapping[str, float]) -> None:
        """Ask the autopilot for each message at an explicit rate (MAV_CMD_SET_MESSAGE_INTERVAL)."""
        for name, hz in rates_hz.items():
            msg_id = getattr(ML, f"MAVLINK_MSG_ID_{name}")
            interval_us = 1e6 / hz if hz > 0 else -1
            self.command_long(ML.MAV_CMD_SET_MESSAGE_INTERVAL, msg_id, interval_us)

    def mode_id(self, name: str) -> int:
        if name not in self._modes:
            raise LinkError(f"unknown flight mode {name!r}")
        return self._modes[name]

    def set_mode(self, name: str, timeout_sim_s: float = 5.0) -> None:
        """Switch flight mode and wait until the heartbeat shows it. Refuses RTL in any form (S6)."""
        mid = self.mode_id(name)
        if mid in FORBIDDEN_MODE_IDS:
            raise ForbiddenCommand(f"mode {name}: return-to-launch flies into the forest (S6)")
        self.command_long(ML.MAV_CMD_DO_SET_MODE, ML.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, mid)
        self.wait_until(lambda: self.tel.custom_mode == mid, timeout_sim_s, f"mode {name}")

    def arm(self, timeout_sim_s: float = 60.0, retry_every_sim_s: float = 2.0) -> None:
        """Arm, retrying while the autopilot's pre-arm checks are still settling."""
        while self.tel.t is None:
            self._recv_once()
        t0 = self.tel.t
        while not self.tel.armed:
            try:
                self.command_long(ML.MAV_CMD_COMPONENT_ARM_DISARM, 1)
                self.wait_until(lambda: self.tel.armed, retry_every_sim_s, "armed")
            except (CommandRejected, LinkTimeout):
                if self.tel.t - t0 > timeout_sim_s:
                    raise LinkTimeout(f"{self.vehicle.name}: could not arm in {timeout_sim_s} s "
                                      f"(last messages: {[s for _, s in list(self.tel.statustext)[-3:]]})")
                self.wait_sim(retry_every_sim_s)

    def takeoff(self, rel_alt_m: float) -> None:
        """Take off in GUIDED to `rel_alt_m` above home elevation (the flat ground, MAN §1)."""
        self.command_long(ML.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, math.nan, 0, 0, rel_alt_m)

    def velocity_enu(self, vx: float, vy: float, vz: float, yaw_enu: float | None = None) -> None:
        """Velocity setpoint in the world ENU frame. ArduCopter stops after about 3 s without one."""
        vn, ve, vd = enu_to_ned(vx, vy, vz)
        mask = _IGNORE_POS | _IGNORE_ACC | _IGNORE_YAW_RATE
        yaw_ned = 0.0
        if yaw_enu is None:
            mask |= _IGNORE_YAW
        else:
            yaw_ned = _wrap(math.pi / 2 - yaw_enu)
        tb = int((self.tel.t or 0.0) * MS_PER_S)
        self.conn.mav.set_position_target_local_ned_send(
            tb, self.sysid, self.compid, ML.MAV_FRAME_LOCAL_NED, mask,
            0, 0, 0, vn, ve, vd, 0, 0, 0, yaw_ned, 0)
        if self.on_setpoint is not None:
            self.on_setpoint("velocity", (vx, vy, vz), yaw_enu)

    def position_enu(self, x: float, y: float, z: float) -> None:
        """Position setpoint in the world ENU frame (z up, relative to home elevation)."""
        n, e, d = enu_to_ned(x, y, z)
        mask = _IGNORE_VEL | _IGNORE_ACC | _IGNORE_YAW | _IGNORE_YAW_RATE
        tb = int((self.tel.t or 0.0) * MS_PER_S)
        self.conn.mav.set_position_target_local_ned_send(
            tb, self.sysid, self.compid, ML.MAV_FRAME_LOCAL_NED, mask,
            n, e, d, 0, 0, 0, 0, 0, 0, 0, 0)
        if self.on_setpoint is not None:
            self.on_setpoint("position", (x, y, z), None)

    def gimbal_pitch(self, pitch_deg: float) -> None:
        """Point the gimbal: pitch in degrees, roll and yaw level (MAN §5.2). −90 is nadir."""
        self.command_long(ML.MAV_CMD_DO_MOUNT_CONTROL, pitch_deg, 0, 0, 0, 0, 0,
                          ML.MAV_MOUNT_MODE_MAVLINK_TARGETING)

    def land_here(self) -> None:
        """Land at the current horizontal position (MAV_CMD_NAV_LAND with no target position)."""
        self.command_long(ML.MAV_CMD_NAV_LAND, 0, 0, 0, math.nan, 0, 0, 0)

    @property
    def on_ground(self) -> bool:
        """Disarmed, or the autopilot reports it is on the ground."""
        return (not self.tel.armed) or self.tel.landed_state == ML.MAV_LANDED_STATE_ON_GROUND

    # ------------------------------------------------------------------ history
    def pose_at(self, t: float) -> PoseSample | None:
        """Pose at simulation time `t`, interpolated between samples (clamped at the ends)."""
        return _interp(self.poses, t, _lerp_pose)

    def attitude_at(self, t: float) -> AttitudeSample | None:
        return _interp(self.attitudes, t, _lerp_att)

    def close(self) -> None:
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:
                pass


def _interp(samples: deque, t: float, lerp: Callable[[Any, Any, float], Any]):
    if not samples:
        return None
    times = [s.t for s in samples]
    i = bisect_left(times, t)
    if i <= 0:
        return samples[0]
    if i >= len(samples):
        return samples[-1]
    a, b = samples[i - 1], samples[i]
    span = b.t - a.t
    f = 0.0 if span <= 0 else (t - a.t) / span
    return lerp(a, b, f)


def _lerp3(a: tuple, b: tuple, f: float) -> tuple[float, float, float]:
    return tuple(x + (y - x) * f for x, y in zip(a, b))  # type: ignore[return-value]


def _lerp_pose(a: PoseSample, b: PoseSample, f: float) -> PoseSample:
    return PoseSample(a.t + (b.t - a.t) * f, _lerp3(a.pos, b.pos, f), _lerp3(a.vel, b.vel, f))


def _lerp_angle(a: float, b: float, f: float) -> float:
    return _wrap(a + _wrap(b - a) * f)


def _lerp_att(a: AttitudeSample, b: AttitudeSample, f: float) -> AttitudeSample:
    return AttitudeSample(a.t + (b.t - a.t) * f, _lerp_angle(a.roll, b.roll, f),
                          _lerp_angle(a.pitch, b.pitch, f), _lerp_angle(a.yaw, b.yaw, f))
