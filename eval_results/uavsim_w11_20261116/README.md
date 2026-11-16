# W1.1 — the organisers' simulator, one drone flown by hand (2026-11-16)

First run of the organisers' `uavsim` stack on the team's simulator machine. Plumbing only: no
C-DAWN code ran. Plan step 05 W1.1; spec 10 §2.

## Machine and container

- Host: the team's GPU workstation (x86-64, 24 cores, 64 GB RAM, NVIDIA RTX A4000 16 GB, driver
  580, Ubuntu 24.04 host). Docker only: nothing installed on the host.
- Organisers' repo `meity_grand_challenge` at `d42d39e` (the pinned commit; upstream unchanged).
- Image `theamanansari/meity-uav-challenge:latest`, digest
  `sha256:fffd75d1b83d5d8f554bc6a6597360ce28b2c62a2a47eae97ae6db0aa8e0b22b`, built 2026-10-13,
  amd64, 31 layers, 5.2 GB compressed / 18 GB on disk.
- Container started with the flags of their `start_container.sh` (`--network host --gpus all`,
  repo mounted at `/workspace`) minus the X11 display mount; their `.devcontainer/postCreate.sh`
  built the four Gazebo plugins without errors. The set-up container was saved locally as
  `cdawn/meity-uav-challenge:w1-20261116` so the next start skips the build.
- Scenario: [`w1_one_drone_headless.yaml`](w1_one_drone_headless.yaml), a copy of their
  `scenarios/forest_rescue.yaml` with three changes only: `name`, `fleet.count: 1`,
  `gazebo.headless: true` (the machine has no display over SSH; `uavsim` then starts
  `gz sim -s --headless-rendering`).

## Versions inside the container

| Item | Value |
|---|---|
| Python | 3.10.12 |
| numpy / scipy | 2.2.6 / 1.8.0 — scipy warns it needs numpy < 1.25; do not rely on scipy in the backend |
| OpenCV | 5.0.0; `cv2.aruco.ArucoDetector` present, the old `cv2.aruco.detectMarkers` function absent |
| pymavlink | 2.4.50 |
| ROS 2 | Humble, `rclpy` imports after `source /opt/ros/humble/setup.bash` |
| Gazebo | Harmonic, `gz sim` 8.15.0 |
| Rendering | software: the image sets `LIBGL_ALWAYS_SOFTWARE=1` and `NVIDIA_DRIVER_CAPABILITIES` is empty, so the GPU is visible for compute but cameras render on the CPU |

## What was done and measured

`uavsim up` → MAVProxy console (`tmux` window `ardupilot_iris_gimbal_0`): `mode guided`,
`arm throttle`, `takeoff 20`, hover, `mode land` (no RTL, `[S6]`) → `uavsim down` → `uavsim review`.

| Measured | Value |
|---|---|
| Ready to arm after `uavsim up` returned | about 3 s |
| Hover after take-off | `relative_alt` 20.000 m, ground speed ≈ 0 |
| Landing | `LAND` to disarm in about 48 s; latitude and longitude identical to the take-off point (own pad, spawn −356, −15), `relative_alt` 0 |
| Real-time factor, 1 drone, camera on, software rendering | 1.00 (three `/stats` samples: 0.99995, 1.00010, 1.00001) |
| Camera frames | 98 frames in 10 s wall clock at RTF 1.0 ≈ 9.8 Hz (manual: 10 Hz). ROS 2 topic from the manifest: `/ardupilot_iris_gimbal_0/gimbal_cam/image_raw` |
| `uavsim review` | 186.8 s sim, 1784 pose samples; airborne 98 s, flown 40 m, max altitude 20.0 m, first up 35 s, last down 133 s; `code None` |
| Hand-in archive | `cdawn_20261116T063118Z.tar.gz`, 98 247 bytes, sha256 `344d058229a4443a7c5a37cd116d37cb92c9c9b06103a0ebb3c1bd534408e3f9` |

Track map: [`tracks.png`](tracks.png) (the drone stays on the apron west of the forest).

## Not in this folder, on purpose

The `.tar.gz` is **not committed**: its `run_info.json` records the host name of the machine,
which identifies the institution, and this repository is public (07 D53). It is kept on the
simulator machine and on the team's Mac; the sha256 above identifies it.

## Not measured yet

- Real-time factor with 4, 12, 24 drones (W1/W2).
- Camera rendering on the GPU (`NVIDIA_DRIVER_CAPABILITIES=all`, `LIBGL_ALWAYS_SOFTWARE=0`) as a
  speed-up for our own runs. The organisers' machine is expected to use their defaults.
- The W1.1 gate also asks for a teammate to repeat the setup from 10 §2 alone: not done.

Warnings seen and left alone: on `uavsim down`, one `mavproxy.py` and one `ruby` process were
still alive (killed afterwards inside the container); MAVProxy could not download SRTM terrain
(`'utf-8' codec can't decode`), harmless on flat ground.
