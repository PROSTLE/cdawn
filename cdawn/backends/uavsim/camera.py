"""Camera frames from the organisers' simulator, each stamped with its capture time (docs/10 §4, W1.3).

One ROS 2 subscription per drone, on the camera topic the **manifest** gives for that drone and
on nothing else (fair play, S17: no Gazebo world, scene or pose topics). A frame carries the
capture time from the image header (simulation time, stamped by Gazebo); the runner pairs it
with the drone's pose at that time through `MavLink.pose_at` / `attitude_at`.

`rclpy` exists only inside the organisers' container, so it is imported when a feed starts; the
frame conversion and the bounded queue are plain Python and are tested anywhere.
"""

from __future__ import annotations

import threading
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Iterable

import numpy as np

from cdawn.config.manifest import VehicleSpec

CAMERA_KIND = "camera.rgb"
NS_PER_S = 1e9                                    # unit conversion: ROS time stamps are nanoseconds

# sensor_msgs/Image encodings we can read, as (channels, numpy dtype, channel order).
_ENCODINGS = {
    "rgb8": (3, np.uint8, "rgb"), "bgr8": (3, np.uint8, "bgr"),
    "rgba8": (4, np.uint8, "rgb"), "bgra8": (4, np.uint8, "bgr"),
    "mono8": (1, np.uint8, "mono"), "8UC1": (1, np.uint8, "mono"), "8UC3": (3, np.uint8, "bgr"),
}


class CameraError(RuntimeError):
    pass


@dataclass
class Frame:
    vehicle: str
    t: float                      # capture time, simulation seconds (image header stamp)
    gray: np.ndarray              # H x W, uint8: what the ArUco decoder needs
    width: int
    height: int
    seq: int                      # per-vehicle count of frames received, from 0
    rgb: np.ndarray | None = None  # H x W x 3 uint8 view of the received colour image (mission log only, 07 D229)


def stamp_s(msg: Any) -> float:
    st = msg.header.stamp
    return float(st.sec) + float(st.nanosec) / NS_PER_S


def gray_from_image_msg(msg: Any) -> np.ndarray:
    """sensor_msgs/Image → H x W uint8 grey, honouring `step` (row padding) and the encoding."""
    return frame_arrays(msg)[0]


def frame_arrays(msg: Any) -> tuple[np.ndarray, np.ndarray | None]:
    """sensor_msgs/Image → (H x W uint8 grey, H x W x 3 RGB view or None for a mono image). The RGB array is a view
    of the received buffer (no copy); only the mission log reads it (07 D229)."""
    enc = str(msg.encoding)
    if enc not in _ENCODINGS:
        raise CameraError(f"unsupported image encoding {enc!r}")
    ch, dtype, order = _ENCODINGS[enc]
    h, w, step = int(msg.height), int(msg.width), int(msg.step)
    buf = np.frombuffer(bytes(msg.data), dtype=dtype)
    if buf.size < h * step:
        raise CameraError(f"image data has {buf.size} bytes, header says {h} x {step}")
    rows = buf[: h * step].reshape(h, step)[:, : w * ch]
    img = rows.reshape(h, w, ch) if ch > 1 else rows.reshape(h, w)
    if ch == 1:
        return np.ascontiguousarray(img), None
    # ITU-R BT.601 luma, the weights OpenCV's cvtColor uses
    r, g, b = (img[..., 0], img[..., 1], img[..., 2]) if order == "rgb" else (img[..., 2], img[..., 1], img[..., 0])
    y = 0.299 * r.astype(np.float32) + 0.587 * g.astype(np.float32) + 0.114 * b.astype(np.float32)
    rgb = img[..., :3] if order == "rgb" else img[..., 2::-1]
    return np.clip(y + 0.5, 0, 255).astype(np.uint8), rgb


@dataclass
class FrameQueue:
    """Bounded per-vehicle queue. When full, the oldest frame is dropped and counted (the detector
    budget is per simulated second, docs/10 §6.9: falling behind must show, not block)."""

    maxlen: int
    received: int = 0
    dropped: int = 0
    taken: int = 0
    _q: deque = field(default_factory=deque)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def put(self, frame: Frame) -> None:
        with self._lock:
            self.received += 1
            if len(self._q) >= self.maxlen:
                self._q.popleft()
                self.dropped += 1
            self._q.append(frame)

    def take_all(self) -> list[Frame]:
        with self._lock:
            out = list(self._q)
            self._q.clear()
            self.taken += len(out)
            return out

    def stats(self) -> dict[str, int]:
        with self._lock:
            return {"received": self.received, "dropped": self.dropped, "taken": self.taken,
                    "queued": len(self._q)}


def camera_topic(vehicle: VehicleSpec) -> str:
    """The drone's camera topic, from the manifest only."""
    s = vehicle.sensor(CAMERA_KIND)
    if s is None or not s.topic:
        raise CameraError(f"{vehicle.name}: the manifest declares no {CAMERA_KIND} topic")
    return s.topic


class CameraFeed:
    """ROS 2 subscriptions to each drone's manifest camera topic, spun in a background thread."""

    def __init__(self, vehicles: Iterable[VehicleSpec], *, queue_len: int, node_name: str = "cdawn_camera"):
        self.vehicles = list(vehicles)
        self.topics = {v.name: camera_topic(v) for v in self.vehicles}
        self.queues = {v.name: FrameQueue(queue_len) for v in self.vehicles}
        self.errors: list[str] = []
        self._node_name = node_name
        self._node = None
        self._executor = None
        self._thread: threading.Thread | None = None
        self._seq = {v.name: 0 for v in self.vehicles}

    def start(self) -> None:
        import rclpy
        from rclpy.executors import SingleThreadedExecutor
        from rclpy.qos import qos_profile_sensor_data
        from sensor_msgs.msg import Image

        if not rclpy.ok():
            rclpy.init()
        self._node = rclpy.create_node(self._node_name)
        allowed = set(self.topics.values())
        for name, topic in self.topics.items():
            assert topic in allowed                                    # S17: manifest camera topics only
            self._node.create_subscription(Image, topic, self._callback(name), qos_profile_sensor_data)
        self._executor = SingleThreadedExecutor()
        self._executor.add_node(self._node)
        self._thread = threading.Thread(target=self._executor.spin, name="cdawn-camera", daemon=True)
        self._thread.start()

    def _callback(self, name: str):
        def on_image(msg: Any) -> None:
            try:
                gray, rgb = frame_arrays(msg)
                f = Frame(name, stamp_s(msg), gray, int(msg.width), int(msg.height), self._seq[name], rgb)
                self._seq[name] += 1
                self.queues[name].put(f)
            except Exception as e:                                     # never kill the spin thread
                self.errors.append(f"{name}: {type(e).__name__}: {e}")
        return on_image

    def take(self, vehicle: str) -> list[Frame]:
        return self.queues[vehicle].take_all()

    def stats(self) -> dict[str, dict[str, int]]:
        return {n: q.stats() for n, q in self.queues.items()}

    def stop(self) -> None:
        if self._executor is not None:
            self._executor.shutdown()
        if self._node is not None:
            self._node.destroy_node()
        try:
            import rclpy
            if rclpy.ok():
                rclpy.shutdown()
        except Exception:
            pass
