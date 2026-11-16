# W1.2 — one drone flown by our code in the organisers' simulator (2026-11-16)

Plan step 05 W1.2, check 06 B6.1. First time C-DAWN code flew in `uavsim`. Same machine,
container and one-drone headless scenario as W1.1 ([`../uavsim_w11_20261116/`](../uavsim_w11_20261116/README.md)).

## What ran

`tools/uavsim_one_drone.py` (default arguments: height 20 m, square side 40 m, speed cap 5 m/s,
gain 0.8 /s, arrival tolerance 1 m, setpoint every 0.1 s of simulation time), using
`cdawn/backends/uavsim/link.py`, inside the organisers' container, code synced from this
repository's working tree before commit (`link.py`, the tool and `tests/test_uavsim_link.py`
as committed with this folder):

connect to the manifest endpoint, system id checked → message rates requested → GUIDED → arm →
take off to 20 m → gimbal to −90° → square east, north, west, back over the pad, on velocity
setpoints → settle over the spawn point → `MAV_CMD_NAV_LAND` → disarmed. No RTL anywhere (S6).

Run log `cdawn_20261116T064754Z`, layout seed 512196906; archive sha256
`dc5e4a774d1715b32ec435df74e61d1e61ccf2185616bb41ce5636754b70c1e2` (not committed, 07 D53).

## Results

| Check | Result | File |
|---|---|---|
| Tool exit code (landed within 1 m of spawn by our telemetry) | **0, PASS**: 0.25 m | `summary.json` |
| Judges' view, `uavsim review` | airborne 90 s, flown 211 m, max altitude 20.0 m, over forest 0 s | `tracks.png` |
| Back on its own pad, from the judges' pose log (`tools/uavsim_pad_check.py`, organisers' loader) | **ON PAD**: start (−356.00, −15.00), end (−356.01, −14.75, 0.20), offset **0.25 m**, pad radius 1.6 m (`uavsim.site.SiteLayout`) | `pad_check.json` |
| Gimbal after the nadir command (`GIMBAL_DEVICE_ATTITUDE_STATUS`) | pitch −89.96° | `summary.json` |
| Autopilot position estimate against the judges' truth (`tools/uavsim_ekf_vs_truth.py`, 172 ticks) | horizontal mean 0.16 m, p95 0.22 m, max 0.22 m; vertical mean 0.01 m | `ekf_vs_truth.json` |
| Autopilot boot time against the judges' log time | offset −0.2 s: `time_boot_ms` is simulation time to within 0.2 s | same |
| Velocity setpoint tracking (5 m/s cap) | 90 % of 5 m/s reached 2.25–3.0 s after each leg starts; peak 5.05 m/s (1 % overshoot) | `link.jsonl` (ticks) |
| Timeline, simulation seconds | connected 6.4, armed 27.4 (pre-arm checks settling; one "Arm: Gyros inconsistent" refusal, retried), airborne at 20 m 38.9, legs 9.3 / 10.0 / 9.8 / 9.8 s, settle 4.0 s, land command 83.6, disarmed 127.4 | `summary.json` |

A first look at `tracks.png` suggested the north-east corner was about 3 m off; the measured
EKF-against-truth error says otherwise (≤ 0.22 m). The drone cuts each corner inside the 1 m
arrival tolerance.

## Not covered here

- The camera frames themselves (W1.3) and marker decoding (W1.4).
- More than one drone, and take-off and landing sequencing on neighbouring pads (W2.1).
- The landing descent from 20 m took about 44 s (ArduCopter LAND speeds); a faster
  controlled descent before `NAV_LAND` is a W2 choice.
