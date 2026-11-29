# 10 · Running in the organisers' simulator — backend spec

Status: **spec v1 · 2026-11-15 · the environment ran on 2026-11-16 (§2); `link.py`, `camera.py`, `detect.py` and `runner.py` are built (W1.2–W2.1): our agents and GCS flew 4 drones there (`eval_results/uavsim_w21_20261116/`); `inject.py` is built (brief B05 step 1, 2026-11-19; fake-fleet tests only until B05's switch-off flight).** Packages W1, W2, W9 in
[05](05_PLAN.md) build it. Facts `[S#]` are in [03](03_SOURCE_OF_TRUTH.md). Upstream files were read
at `uavsim@a09359a` and `meity_grand_challenge@d42d39e`; anything marked **check** was not verified
on a running system and is the first thing to confirm in W1.1.

Needs: **Ubuntu 22.04 on x86-64, Docker**, 10–20 GB disk; an NVIDIA GPU with the container toolkit
is strongly recommended by the organisers' README (camera rendering). It does not run on the
team's arm64 Mac.

---

## 1. What the organisers give us

| Thing | Fact | Source |
|---|---|---|
| Container | Image `theamanansari/meity-uav-challenge:latest`: ROS 2 Humble, Gazebo Harmonic, ArduPilot SITL (Copter 4.7.1), PX4 SITL, MAVROS, tmux. `start_container.sh` mounts the fork at `/workspace`, `--network host`, `--gpus all` | `meity_grand_challenge/README.md`, `start_container.sh`, `.devcontainer/Dockerfile` |
| Where our code goes | "`test/` — your controller / mission code goes here" | `meity_grand_challenge/README.md` |
| Start and stop | `./run_sim.sh` → `uavsim up scenarios/forest_rescue.yaml`; `./stop_sim.sh` → `uavsim down`. `--seed N` replays a layout (judges' use); `--team NAME` names the log | MAN §3, §10 |
| World | 500 m × 500 m flat forest, GCS at x = −365 m, 24 pads 6 m apart, 10 sites, time-dependent appearance | `[S1][S2][S5][S12]` |
| Fleet | One block in the scenario file: `fleet: [{type: ardupilot_iris_gimbal, count: N}]`, up to 24. The shipped default is 4. `uavsim spawn` adds drones to a running run | MAN §4.2, `scenarios/forest_rescue.yaml` |
| Per drone *i* | sysid *i*+1; MAVLink `udp:127.0.0.1:14650+10i` (one listener only); second output (`endpoints.extra_out`) `127.0.0.1:14651+10i`, the reference scenario's `{extra_port}` (was `14750+i` here until 2026-11-24). **Read them from the manifest, never type them** | `[S7]` |
| Camera | ROS 2 `/<drone>/gimbal_cam/image_raw`, 640 × 480, 2.0 rad horizontal, 10 Hz of simulation time. Nadir: `MAV_CMD_DO_MOUNT_CONTROL` pitch −90 | `[S8]` |
| Manifest | `/tmp/uavsim/rescue/manifest.json`: world origin, extent, GCS pose, marker spec, vehicles with spawn pose, endpoints, sensor topics. No site positions | `[S9]` |
| Frames | Gazebo ENU; MAVLink local NED with north = y, east = x, down = −z. **Home is the forest centre, not the pad: RTL flies into the forest** | `[S4][S6]` |
| Clock | Scenario has `ros2: {bridge: true, clock: true}`; the simulation runs at roughly 0.3× real time with a full fleet; ArduPilot is in lock-step | `scenarios/forest_rescue.yaml`, `[S10]` |
| Run log | Poses of every moving model at 10 Hz of simulation time, `ground_truth.json`, packed to `uavsim_runs/<team>_<time>.tar.gz` by `uavsim down`. **That archive is what is handed in** | `[S11][S49]` |
| Judges' review | `uavsim review`: per-drone flight times and distance, closest two airborne vehicles (3D), closest airborne pass over each marker | `uavsim/uavsim/review.py`, `[S47]` |
| Rules | Own camera, own telemetry, manifest only. No Gazebo world, scene or pose topics, no `ground_truth.json` during a run, no world SDF. Do not change the world, placement or logging | `[S17]` |

Not provided by the simulator, so **we** provide them on top: a radio model, a battery limit of
`T_MAX_BATTERY`, failure and disturbance injection, the control panel `[S25]`.

## 2. Environment (W1.1)

**One command (2026-11-29):** `scripts/run_uavsim.sh` does every step below and the flight itself, from the host; guide in [RUN_IN_UAVSIM.md](RUN_IN_UAVSIM.md) (not yet run on the organisers' machine as one command). The steps below are what it automates.

```bash
git clone https://github.com/<our fork>/meity_grand_challenge && cd meity_grand_challenge
chmod +x start_container.sh run_sim.sh stop_sim.sh
./start_container.sh          # first run pulls the image and builds the plugins
./run_sim.sh                  # from the host: uavsim up scenarios/forest_rescue.yaml
./stop_sim.sh
```

Inside the container, fly one drone by hand first (MAN §3): `tmux attach -t uavsim-rescue`, then
`mode guided`, `arm throttle`, `takeoff 20`. Then `./bin/uavsim review`.

**On a machine with no display (over SSH), as done on 2026-11-16** (W1.1, evidence
`eval_results/uavsim_w11_20261116/README.md`). The scripts above use `docker run -it` and mount
X11, which an SSH session without a display cannot use, so run the same steps by hand:

```bash
cd meity_grand_challenge                       # at d42d39e
docker pull theamanansari/meity-uav-challenge:latest
chmod -R a+rwX .        # container runs as uid 1000; do this only inside a private (700) home folder
docker run -d --name meity_uav_challenge --network host --gpus all -e QT_X11_NO_MITSHM=1 \
       -v "$PWD:/workspace" -w /workspace theamanansari/meity-uav-challenge:latest sleep infinity
docker exec meity_uav_challenge bash .devcontainer/postCreate.sh      # builds the plugins
mkdir -p test/scenarios && cp ../cdawn/eval_results/uavsim_w11_20261116/w1_one_drone_headless.yaml test/scenarios/
docker exec -it meity_uav_challenge bash -c "source /opt/ros/humble/setup.bash && cd uavsim && \
       ./bin/uavsim up ../test/scenarios/w1_one_drone_headless.yaml --team hackatoons"
docker exec -it meity_uav_challenge tmux attach -t uavsim-rescue     # Ctrl-b w → the drone's window
#   mode guided · arm throttle · takeoff 20 · mode land        (never RTL)
docker exec -it meity_uav_challenge bash -c "source /opt/ros/humble/setup.bash && cd uavsim && \
       ./bin/uavsim down ../test/scenarios/w1_one_drone_headless.yaml && ./bin/uavsim review"
```

The headless scenario is the organisers' `forest_rescue.yaml` with `name`, `fleet.count: 1` and
`gazebo.headless: true` changed; with `headless: true`, `uavsim` starts
`gz sim -s --headless-rendering`. If `docker pull` fails with "no such host" for
`production.cloudfront.docker.com`, the local DNS is at fault, not Docker Hub: copy the image with
`skopeo` from a container given a working `--dns` server (and the host's `/etc/ssl/certs` mounted).

Measured (2026-11-16 unless marked **check**):

| Item | Value |
|---|---|
| Reference machine (CPU, RAM, GPU, OS) | x86-64, 24 cores, 64 GB, NVIDIA RTX A4000 16 GB (driver 580), Ubuntu 24.04 host, Docker with the NVIDIA runtime. Ubuntu 24.04 is fine: everything runs in the 22.04 container |
| Image | `sha256:fffd75d1b83d5d8f554bc6a6597360ce28b2c62a2a47eae97ae6db0aa8e0b22b` (built 2026-10-13; the tag `latest` can move, so check the digest again before W9) |
| Camera rendering on GPU or software | **Software** with the organisers' defaults: the image sets `LIBGL_ALWAYS_SOFTWARE=1` and `NVIDIA_DRIVER_CAPABILITIES` is empty. GPU rendering for our own runs: **check** |
| Real-time factor against fleet size (B03 step 1, measured 2026-11-16) | All drones airborne, every camera decoded: 1 drone **1.00**; 4 **0.957** (repeat 0.960); 8 **0.670**; 12 **0.450**; 16 **0.317**; 23 **0.199**; 23 with 5 on pads 0.138. Command → first response median 0.75 s at 4 and at 23 drones. A drone on its pad costs far more than one in the air: 16 drones run at 0.120 with 12 on pads (fit, estimate: wall s per sim s ≈ 0.116 + 0.187 × airborne + 0.615 × on pads). The Gazebo server stays at 2.4–2.7 cores, the machine ≤ 18 % busy. GPU camera rendering gave no gain (earlier, 4 drones). The W2.1 figure 0.33 for 4 drones was the runner's progress print; `eval_results/uavsim_scale_20261116/` |
| Python version in the container; `numpy`, `scipy` versions | Python 3.10.12; numpy 2.2.6; scipy 1.8.0, which **fails to import** with that numpy. Our autonomy needs scipy: scipy 1.15.3 in `test/cdawn_deps`, first on our `PYTHONPATH` only (07 D56); `PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH` keeps ROS 2's entries |
| Installing our dependencies (B03 step 3, 2026-11-17) | `bash scripts/install_in_container.sh` (default target `/workspace/test/cdawn_deps`; only scipy 1.15.3, `requirements-uavsim.txt`), then `source /opt/ros/humble/setup.bash` and `export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH`. Tested from a fresh container: `eval_results/w25_packaging_20261117/` |
| Image digest on the simulator machine (2026-11-17) | `sha256:d72f77cf9d841cfb351b0e49cce279803fde94f1bb1784b9334eef20e04d098f` (id and repository digest; created 2026-10-13), Docker Hub publishes `fffd75d1…` (pushed 2026-10-14) for the tag; verified 2026-11-17: the contents are the published image's — all 31 layer ids (`rootfs.diff_ids` of Docker Hub's config `sha256:4ca40d4a…dac5a7` against `docker image inspect` on the machine) are identical; only the manifest digest differs, because `skopeo` re-packed the manifest. For a later check compare layer ids, not digests |
| OpenCV version and which ArUco API it has | OpenCV 5.0.0: `cv2.aruco.ArucoDetector` only; the old `cv2.aruco.detectMarkers` function is absent |
| `pymavlink` version; `rclpy` importable with `source /opt/ros/humble/setup.bash` | pymavlink 2.4.50; `rclpy` imports |
| Camera frames per second of simulation time actually received | ≈ 9.8 Hz at RTF 1.0 on the Gazebo topic with nothing else running (W1.1); **8.4 per simulated second on the ROS 2 topic** while our code flew and decoded (W1.4, `eval_results/uavsim_w14_20261116/`). ROS 2 topic `/ardupilot_iris_gimbal_0/gimbal_cam/image_raw`, encoding read from each message |
| Autopilot safety parameters (W1.4) | `FENCE_ENABLE 0`; if enabled, `FENCE_ACTION 1` (RTL) with `FENCE_RADIUS 150` m around the forest centre, which would RTL into the forest from the apron: read these at start-up on the organisers' machine too. `BATT_FS_LOW_ACT 0`, `FS_GCS_ENABLE 0`, `WP_YAW_BEHAVIOR 2`, `MNT1_DEFLT_MODE 3` |
| Camera time stamp against autopilot time (W1.4) | the image header stamp is 0.07–0.17 s ahead of `time_boot_ms` at processing; pairing by stamp gives a 0.20 m along-track bias at 8 m/s. Align the clocks in `runner.py` (W2.1) |
| Run archive contents | `run_info.json` (records the **host name**: never commit an archive to this public repo, 07 D53), `ground_truth.json`, `roi_schedule.json`, `scenario.yaml`, `bag/`, `SHA256SUMS`. `uavsim review` prints `code None`: how the `code` field is filled is **check** (W2.5) |
| Fleets above 10 drones (B03, 2026-11-16) | The reference scenario's `backends.ardupilot.extra_out: ["127.0.0.1:1475{index}"]` gives invalid ports from drone 10 on (147510…) and MAVProxy for those drones dies. Our copies set `extra_out: []` (we do not use MAVROS; 07 D77). `uavsim up` with 16 drones took 10 wall minutes | **Fixed upstream since `meity_grand_challenge` `f837dfa` / `1c84ba1`:** the reference scenario now sets `extra_out: ["127.0.0.1:{extra_port}"]`, `{extra_port}` = 14651 + 10·index, unique at any fleet size `[S7]`; our copies keep `[]` (no MAVROS).
| Landing on the apron with the D62 procedure (B03 step 2) | From over the pad on the return layer (45 m) to disarm: **34.25–37.0 s** (12 landings), of which descent at 2 m/s 23.75–31.0 s, centring 0.25 s, ArduCopter LAND from 1.5 m 4.75–5.5 s; take-off command → 25 m clear of the next pad's climb 17.5–18.5 s. Every drone within 0.02 m of its pad centre (`eval_results/uavsim_apron_20261116/`) |

## 3. The seam: what the backend replaces

The autonomy does not know which simulator it flies in. `cdawn/twin/sim.py::Simulation.step` is the
reference loop; the `uavsim` runner does the same things with real inputs.

| Each tick the loop does | Twin (`cdawn/twin/sim.py`) | `uavsim` runner (to build) |
|---|---|---|
| Clock | `t += dt` | simulation time from the `/clock` topic (or SITL time); **never wall-clock** |
| Drone state → `OwnState` | truth physics | MAVLink `LOCAL_POSITION_NED`, `ATTITUDE`, rangefinder or position z; NED → ENU `[S4]`; battery from **our** model (§5) |
| Neighbour beacons → `Beacon` | positions of radio neighbours | the same: our `Network` built from telemetry positions decides who hears whom |
| `Agent.step(t, dt, own, beacons, connected)` → `SafeSetpoint` | applied to the kinematic model | `SafeSetpoint.vel` → `SET_POSITION_TARGET_LOCAL_NED` velocity; `landing` → descend on the own pad, then `MAV_CMD_NAV_LAND` |
| Sensor observations → `Agent.on_obs` | `cdawn/twin/sensors.py` | camera frames → ArUco → `MarkerObs` (and `CandidateObs` kind `plate` if kept) |
| `GCSBrain.step(t)` → plan packets | same | same object, same code |
| `Network.rebuild/send/step` | same | same object: range, bit-error rate, retries, store-and-forward |
| Recorder | `events.jsonl`, `judge.jsonl` | `events.jsonl` only; truth comes from `ground_truth.json` **after** `uavsim down` |
| Truth checks | `_truth_checks` | none during the run; `uavsim review` and our metrics afterwards |

Types are in `cdawn/autonomy/observations.py` and `cdawn/autonomy/safety.py` (`SafeSetpoint`).
Reuse `Agent`, `GCSBrain`, `SafetyLayer`, `Airspace` (all `cdawn/autonomy`), `Network`
(`cdawn/comms/network.py`) and `Recorder` unchanged. If the backend needs a change in any of them,
make the change so that the twin uses it too.

The event log is `cdawn/eval/recorder.py::EventRecorder` (moved there 2026-11-16, W2.1 step 1), which
every backend uses; the truth log (`judge.jsonl`) is added only by `cdawn/twin/recorder.py::Recorder`,
which the fair-play audit keeps out of `cdawn/backends/uavsim*`.

**Conveyor mode in the runner (brief B08, 07 D103).** `--policy-mode conveyor` (or `policy.mode:
conveyor` in the scenario) attaches the twin's clock schedule (`schedule_from_scenario`) to every
agent, its origin moved to `t_start`: the runner's clock (the latest SITL time over the drones'
links) at the end of `connect()`. Step 1's take-off is at mission time 0, and `--duration` and
`--launch-until` count from `t_start`. After `--launch-until` a drone on its pad gets no further
turn (`conveyor_turn_withheld`); a drone in the air flies out its turn. `--schedule-only` connects,
prints the schedule and stops. One process runs every agent on one clock; the drones' own clocks
differ by `clock_spread_s` (logged in each `state` event). After the run,
`tools/uavsim_conveyor_check.py` compares the pose log with the schedule, and
`tools/uavsim_bag_check.py --r-comm R --gcs X Y Z --layers 20,45 --top N` gives the route to the
mast, the height held on each layer and the closest encounters from poses alone.

## 4. Modules to write

`cdawn/backends/uavsim/` (the fair-play audit already lists `cdawn/backends/uavsim*`, 04 §3):

| File | Does | Must never |
|---|---|---|
| `link.py` | One `pymavlink` connection per drone from the manifest endpoint; check the heartbeat's system id against the manifest; request message rates explicitly; telemetry cache stamped with simulation time; `pose_at(t)` interpolation; commands: GUIDED, arm, take-off, velocity setpoint, gimbal nadir, land; every command waits for its acknowledgement with a timeout | Send RTL `[S6]`; share a UDP port; use wall-clock timeouts |
| `camera.py` | `rclpy` subscription per drone on the manifest topic; frame record = image, capture time, pose at that time; bounded queue, drops counted | Subscribe to any topic that is not a camera topic in the manifest `[S17]` (assert it) |
| `detect.py` | ArUco decode with the dictionary and ids from the manifest; shim over both OpenCV APIs; pixel → ground position through the camera model (`cdawn/config/geometry.py`), gimbal nadir, vehicle attitude, flat ground | Contain a marker size, image size or field of view as a literal (04) |
| `runner.py` | The loop of §3; start-up sequence; clean shutdown that lands every drone | Read `ground_truth.json`, pose topics or the run log |
| `inject.py` | Our own disturbances on our own aircraft: land-and-silence a drone, radio off (drop its packets in `Network`), parameter changes | Touch the world or another process's simulator state |

**`inject.py` as built (brief B05 step 1, 07 D156).** It takes the control panel's own messages (the `{"cmd": ...}`
format `cdawn/server/app.py::Controller.command` applies to the twin): `fail_uav {name}` (switch off), `radio {name, on}`,
`set_param {name: ber | r_comm | r_safe | t_max_battery_min, value}`, `emergency {x, y}`. Each is applied at the start of
the runner's next tick and logged as the twin's `disturbance` event (with `mission_t`); a bad or unknown one is logged
as `inject_refused` and changes nothing. Sources: `--inject FILE` (JSON lines, each a panel message plus `t` in mission
seconds) and `--panel-port N` (`POST /command` on 127.0.0.1 only; `python -m cdawn.backends.uavsim.inject send N '<json>'`
posts one). **Switch off** follows B04's D145 path, as the twin's `fail_uav`: the drone is radio silent at once (no
beacons in or out, nothing sent, not connected), `Agent.switch_off` and `GCSBrain.switch_off` run, the GCS's landing
route reaches the agent over the panel's channel (`take_switch_routes` → `Agent.switch_route`, each tick, logged as
`switch_route_handed`), the agent flies it (`LANDING_OUT`) and the pilot centres over the route's spot and lands there
with NAV_LAND, as over its pad (`sortie_end` `how: landed_out`, `spot_err_m`). It never launches again and its battery is
not swapped off its pad. A drone given up after a `T_MAX_BATTERY` drop (07 D142) lands through the same pilot path
(`LANDING_OUT` with the agent's `conv_out` spot). Outside conveyor mode there is no route: switch off lands the drone
where it is. `emergency` gives the GCS a priority region and places no site (that would change the world, S17).

**A silent failure: the evaluators stop a drone's SITL process (brief B05 step 3, 07 D157).** Nothing tells our code.
`runner.py` reads each drone's own autopilot clock (`time_boot_ms`); a drone whose autopilot has sent nothing for
`uavsim.autopilot_silent_s` (3 s of simulation time; healthy links spread at most 0.25 s in a 19-drone flight) while the
others' clocks run has failed as an aircraft. Its companion computer and radio share its power, so the runner stops its
agent and its radio (`radio_off`), logs `autopilot_silent` for the record, and stops waiting for it at the end
(`all_home` leaves it out; `mission_end` lists `autopilot_dead`). The other drones and the GCS learn of it only from radio
silence (07 D146): on the fake fleet the GCS judged it lost 10.8 s after its autopilot stopped (`chain_neighbours_lost_it`).
The runner's clock blocks on the first drone that still answers, so the first drone can fail too. The detection must
come before `stall_wall_s` (30 wall s): 3 simulation s is about 20 wall s at the 20-drone real-time factor of 0.148.
Out of our hands: what Gazebo does with the airframe (B05 step 3's probe flight answers it).

Plus `tools/uavsim_one_drone.py` (W1.2 gate), `requirements.txt`, `scripts/run_in_container.sh`.

Console: `cdawn/server/app.py` gets a `--backend uavsim` option and drives the runner instead of
the twin; the browser side does not change.

## 5. What we overlay on the real simulator

| Overlay | Rule | Why |
|---|---|---|
| Radio | A packet passes only if `cdawn/comms` says so from the real positions, the live `R_COMM` and the live bit-error rate. The GCS process only knows what arrived over this model | `[S21][S22][S24][S25]` |
| Battery | The same `RotorPowerModel` and `Battery` as the twin, driven by measured velocity; **and** the sortie time cap (W3.2). The SITL battery is logged, not trusted (03 C6) | `[S20][S22]` |
| Failures | From the control panel through `inject.py`. Detection is always from silence, never from the injection call | `[S25]`, 00 §5 Q2 |
| Time | Every timeout, deadline and latency in simulation seconds | `[S10][S28]` |

## 6. Known traps

1. **RTL** flies into the forest `[S6]`. Return = fly to the spawn pose from the manifest, descend, land.
2. **One listener per UDP port** `[S7]`. The runner owns every drone's link; the console reads the
   runner's cache.
3. **Pads are 6 m apart and the judges measure airborne pairs in 3D** `[S47]`. Take-offs and
   landings are sequenced by the existing apron logic; verify it against `uavsim review`.
4. **Lock-step:** one stalled ArduPilot instance freezes the whole simulation (MAN §9).
   `uavsim verify <scenario> --live` names it.
5. **The organisers' sample client `test/test.py` has the wrong ports** `[S19]`; `test/swarm_repl.py`
   has the right scheme. Use neither's literals.
6. **First start downloads tree models** and may time out; run `uavsim down` and `up` again (MAN §2.4).
7. **Always end with `uavsim down`**: it closes and packs the run log `[S11]`.
8. **Camera before nadir command** looks forward at the landing gear `[S8]`: command nadir before
   using frames.
9. **Frame rate in wall-clock terms falls with fleet size** `[S10]`: the detector budget is per
   simulated second.

## 7. Gates

W1 and W2 in 05; checks B6.1–B6.6 in [06](06_VERIFICATION_CHECKLIST.md).

## 8. What to measure on real frames (feeds the twin)

| Measurement | Feeds |
|---|---|
| Decode rate against height and ground speed (W1.5) | `sensors.rgb.decode_calibration`; search height and sweep speed in W3.3. **Measured** (run 1, `eval_results/uavsim_w15_20261116/`): per frame 15 m 0.92–0.99, 20 m 0.59–0.68, 25 m 0.02–0.08, 30 m 0, 35 m 0.04–0.06; speed 0–10 m/s makes no difference (no motion blur). The twin's curve says 0.967 to 30 m. Run 2 (marker 1): 0.90–0.99 across the whole footprint width at 18–20 m, 0.55 at the image edge at 15 m. Run 3 (markers 4, 5, 8): 20 m 0.86–0.99, 25 m 0.00–0.38. Five markers: 20 m reliable (one marker 0.59–0.68), 25 m not |
| Position error of a decoded marker against truth, by height | `scoring.match_radius_m` argument; whether 08 I7 is needed |
| Velocity-setpoint tracking: lag, overshoot, speed actually reached | `vehicle.a_max_mps2`, `vehicle.v_max_mps`; formation spacing margins. **First measurement** (W1.2, 5 m/s cap, 20 m): 90 % of 5 m/s in 2.25–3.0 s, peak 5.05 m/s (`eval_results/uavsim_w12_20261116/`). Not yet at 10 m/s or with turns under load |
| Marker position from real frames (W1.4) | `scoring.match_radius_m`; 08 I7 not needed. **Measured:** hovering at 20 m, mean estimate 0.06–0.07 m from the plate centre (3 markers); every decode median 0.20 m, p95 1.44 m, max 1.91 m; at up to 8 m/s median 0.54 m; 0 wrong ids (`eval_results/uavsim_w14_20261116/`) |
| Autopilot position estimate against truth | geolocation error budget (W1.4); `scoring.match_radius_m`. **First measurement** (W1.2): horizontal mean 0.16 m, max 0.22 m; vertical 0.01 m; `time_boot_ms` within 0.2 s of the judges' log time |
| Real-time factor against fleet size | fleet choice (W5.3), rehearsal time budget |
