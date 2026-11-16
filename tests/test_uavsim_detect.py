"""Camera frames and ArUco decoding for the organisers' simulator (05 W1.3, W1.4; docs/10 §4).
Offline: fake image messages and markers drawn by OpenCV. Decoder tests skip without OpenCV."""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
import pytest

from cdawn.backends.uavsim import camera as C
from cdawn.backends.uavsim import detect as D
from cdawn.config.geometry import CameraModel
from cdawn.config.manifest import SensorSpec, VehicleSpec

W, H = 64, 48                                   # small check images; the real size comes from the frame


def img_msg(arr: np.ndarray, encoding: str, pad: int = 0, sec: int = 12, nsec: int = 500_000_000):
    h, w = arr.shape[:2]
    ch = 1 if arr.ndim == 2 else arr.shape[2]
    step = w * ch + pad
    rows = np.zeros((h, step), dtype=np.uint8)
    rows[:, : w * ch] = arr.reshape(h, w * ch)
    return SimpleNamespace(encoding=encoding, height=h, width=w, step=step, data=rows.tobytes(),
                           header=SimpleNamespace(stamp=SimpleNamespace(sec=sec, nanosec=nsec)))


def test_rgb_and_bgr_with_row_padding_give_the_same_grey():
    rng = np.random.default_rng(1)
    rgb = rng.integers(0, 256, (H, W, 3), dtype=np.uint8)
    g1 = C.gray_from_image_msg(img_msg(rgb, "rgb8", pad=7))
    g2 = C.gray_from_image_msg(img_msg(rgb[..., ::-1].copy(), "bgr8", pad=3))
    assert g1.shape == (H, W) and g1.dtype == np.uint8
    assert np.array_equal(g1, g2)
    pure_red = np.zeros((H, W, 3), np.uint8)
    pure_red[..., 0] = 255
    assert int(C.gray_from_image_msg(img_msg(pure_red, "rgb8"))[0, 0]) == round(0.299 * 255)


def test_mono_and_bad_encoding():
    m = np.arange(H * W, dtype=np.uint8).reshape(H, W)
    assert np.array_equal(C.gray_from_image_msg(img_msg(m, "mono8", pad=5)), m)
    with pytest.raises(C.CameraError):
        C.gray_from_image_msg(img_msg(m, "16UC1"))


def test_stamp_is_simulation_seconds_from_the_header():
    m = img_msg(np.zeros((H, W), np.uint8), "mono8", sec=7, nsec=250_000_000)
    assert C.stamp_s(m) == pytest.approx(7.25)


def test_queue_drops_oldest_and_counts():
    q = C.FrameQueue(maxlen=3)
    for i in range(5):
        q.put(C.Frame("d", float(i), np.zeros((1, 1), np.uint8), 1, 1, i))
    got = q.take_all()
    assert [f.seq for f in got] == [2, 3, 4]
    assert q.stats() == {"received": 5, "dropped": 2, "taken": 3, "queued": 0}


def test_camera_topic_comes_from_the_manifest_only():
    v = VehicleSpec("d0", 1, (0.0, 0.0, 0.0, 0.0), "x", (), (SensorSpec("camera.rgb", "/d0/cam/image", 10.0),))
    assert C.camera_topic(v) == "/d0/cam/image"
    bare = VehicleSpec("d1", 2, (0.0, 0.0, 0.0, 0.0), "x", (), ())
    with pytest.raises(C.CameraError):
        C.camera_topic(bare)


# ------------------------------------------------------------------ geometry

CAM = CameraModel.from_fov(W * 10, H * 10, 2.0)


def test_centre_pixel_is_straight_below():
    x, y = D.ground_point_nadir(CAM, CAM.cx, CAM.cy, (10.0, -5.0, 20.0), 0.7, 0.0)
    assert (x, y) == pytest.approx((10.0, -5.0))


@pytest.mark.parametrize("yaw, up, right", [
    (0.0, (1.0, 0.0), (0.0, -1.0)),              # facing east: image-up is east, image-right is south
    (math.pi / 2, (0.0, 1.0), (1.0, 0.0)),       # facing north: up is north, right is east
])
def test_image_axes_map_to_heading(yaw, up, right):
    h = 20.0
    d = 40.0                                      # pixels off centre
    xu, yu = D.ground_point_nadir(CAM, CAM.cx, CAM.cy - d, (0.0, 0.0, h), yaw, 0.0)
    xr, yr = D.ground_point_nadir(CAM, CAM.cx + d, CAM.cy, (0.0, 0.0, h), yaw, 0.0)
    m = d * h / CAM.fx
    assert (xu, yu) == pytest.approx((up[0] * m, up[1] * m))
    assert (xr, yr) == pytest.approx((right[0] * m, right[1] * m))


def test_ground_below_camera_is_rejected():
    with pytest.raises(ValueError):
        D.ground_point_nadir(CAM, 0.0, 0.0, (0.0, 0.0, 0.5), 0.0, 1.0)


# ------------------------------------------------------------------ decoding (needs OpenCV)

def _scene_with_marker(cv2, marker_id: int, side_px: int, at: tuple[int, int], size=(480, 640)):
    img = np.full(size, 255, np.uint8)
    m = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), marker_id, side_px)
    x, y = at
    img[y:y + side_px, x:x + side_px] = m
    return img


def test_decoder_finds_manifest_ids_and_ignores_others():
    cv2 = pytest.importorskip("cv2")
    dec = D.ArucoDecoder("4x4_50", ids=list(range(10)))
    img = _scene_with_marker(cv2, 7, 40, (300, 200))
    dets = dec.decode(img)
    assert [d.marker_id for d in dets] == [7]
    assert dets[0].centre_px == pytest.approx((300 + 20 - 0.5, 200 + 20 - 0.5), abs=1.0)
    assert dets[0].side_px == pytest.approx(40, abs=2)
    assert dec.decode(_scene_with_marker(cv2, 33, 40, (100, 100))) == []
    assert dec.rejected_ids == 1


def test_decoder_reads_a_marker_as_small_as_at_twenty_metres():
    cv2 = pytest.importorskip("cv2")
    # MAN §6: a 3 m plate is about 31 px at 20 m; the black marker (2.4 m) about 25 px
    dec = D.ArucoDecoder("4x4_50", ids=list(range(10)))
    assert [d.marker_id for d in dec.decode(_scene_with_marker(cv2, 3, 25, (50, 400)))] == [3]


def test_unknown_dictionary_or_parameter_is_an_error():
    pytest.importorskip("cv2")
    with pytest.raises(ValueError):
        D.ArucoDecoder("9x9_1", ids=[0])
    with pytest.raises(ValueError):
        D.ArucoDecoder("4x4_50", ids=[0], params={"noSuchParameter": 1})


def test_marker_obs_sigma_grows_with_height():
    det = D.MarkerDetection(4, (CAM.cx, CAM.cy), np.zeros((4, 2)), 30.0)
    low = D.marker_obs("d", 1.0, det, CAM, (0.0, 0.0, 15.0), 0.0, 0.0, 1.0, 0.2)
    high = D.marker_obs("d", 1.0, det, CAM, (0.0, 0.0, 35.0), 0.0, 0.0, 1.0, 0.2)
    assert low.marker_id == 4 and low.est_xy == pytest.approx((0.0, 0.0))
    assert 0.2 < low.sigma_m < high.sigma_m
