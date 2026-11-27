# A GCS outage no longer reads as the drones' silence (2026-11-27, 07 D246)

**Every number here is the twin's** (`cdawn/twin`, world `uavsim_forest_1000`), on the development Mac (macOS arm64,
`.venv`). No `uavsim` flight was started. Before: `origin/main` `d0bf69a`. After: branch `gcs-outage-silence` (the
same plus 07 D246). Runs: `eval_results/flights_1km_20261127/run_one.sh` (`fly_twin_combo.py`, flight A's layout,
fleet 24, conveyor) with the exact inject files of that folder, each on both trees. The raw `twin_logs_*` are not
committed (11 MB each).

## The fault (finding 1 of `../flights_1km_20261127/README.md`)

During a `gcs_outage` the GCS is not stepped and hears nothing (twin `Simulation.step`, the `uavsim` runner's
`_gcs_step`). On its return, `t - t_tel` for every drone included the outage. At 690.2 s, after the outage of
600–690 s, the conveyor rule `silent_on_pad` judged `uav_0`, `uav_17`, `uav_20` and `uav_21` lost (silence 90.2 s: the
outage's own length). Their telemetry cleared it 2 ms later (`drone_recovered` at 690.202 s). The runner had the same
class of fault with its own stalls (07 D231).

## The fix (`cdawn/autonomy/gcs.py`)

The GCS records each stretch of mission time in which it was not stepped for longer than one telemetry period (an
outage, or a stalled runner tick) and logs `gcs_resumed` with `down_s`. `GCSBrain.silence_s(f, t)` is the time since
the drone's last telemetry less the time the GCS was down. The loss rules use it:
- conveyor mode: `silent_on_pad` and the airborne silence before `_chain_says_lost` (`_conveyor_turns`);
- frontier mode: `silent_while_route_expected` and `out_of_contact`. `silent_past_endurance` keeps the full time,
  since the battery drains whether the GCS listens or not;
- the measured telemetry delivery behind `silence_limit_s` (07 D149) leaves out gaps that span GCS downtime: a short
  outage would otherwise read as radio loss and raise the limit;
- the `silence_s` of every `drone_lost_detected` is the counted silence.

A drone whose radio really goes off is still judged lost once the GCS, up again, has listened for it past the limit.
Test: `tests/test_gcs_outage_silence.py` (500 m mirror, outage 90 s). On `d0bf69a` it fails: 13 pad drones are judged
lost at the GCS's return, silence 90.6 s.

## Results (twin, flight A's layout, n = 1 each)

| run | inject | tree | sites | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | hard-constraint events | false loss alarms | events against before |
|---|---|---|---|---|---|---|---|---|---|---|
| q1_outage | outage 600–690 s, R_COMM 50 | before | 7 | 6 | 0.7935 | 25.0 | 1174.6 | 0 | 4 (`silent_on_pad`, 690.2 s) | — |
| q1_outage | outage 600–690 s, R_COMM 50 | after | 7 | 6 | 0.7935 | 25.0 | 1174.6 | 0 | **0** | see below |
| q1_none | none, R_COMM 50 | before / after | 8 / 8 | 6 / 6 | 0.8264 / 0.8264 | 25.0 | 1174.6 | 0 / 0 | 0 / 0 | **identical** (6624 events) |
| q3_a | switch off entry 12 at 900 s, R_COMM 100 | before / after | 9 / 9 | 9 / 9 | 0.7658 / 0.7658 | 21.86 | 1174.4 | 0 / 0 | 0 / 0 | **identical** (6751 events) |
| q3_b | switch off entry 24 at 1500 s, R_COMM 100 | before / after | 9 / 9 | 6 / 6 | 0.6792 / 0.6792 | 21.86 | 1174.4 | 0 / 0 | 0 / 0 | **identical** (6797 events) |

The "before" records equal the committed `../flights_1km_20261127/twin/twin_*.json` except `run_dir`.

**q1_outage, after against before** (`compare_q1_outage.txt`): the four `drone_lost_detected` and four
`drone_recovered` are gone, and `gcs_resumed` (`down_s` 90.2) is new. After that, two small differences that the
twin's random draws explain (mechanism not traced; plans sent 5098 in both): marker 8's estimated position moved 1.5 m
(−358.82, −484.20 → −358.48, −482.76), and the image of the report held through the outage finished 6 ms sooner.
Every report reaches the GCS at the same time, and sites, reports inside 10 s and route to the mast are unchanged.

## Do the alarms cause the lost site and the connectivity? No (`windows.txt`, `windows.py`)

- **Route to the mast:** the whole difference is the outage window. From 600 to 690 s the GCS is off the air, so
  0.0084 against 0.7536 undisturbed. Before 600 s both runs are at 0.7514; after 690 s 0.8525 against 0.8524. The fix
  changes none of it.
- **The site:** marker 7 is missing. In the undisturbed run, `uav_18` saw it at 1605.2 s on outer-search piece 20001
  (ordered 1211.0 s) and reported it at 2200.2 s. The outage restarts the GCS's 2 s planning cycle at 690.2 s instead
  of 690.0 s. From then on the 10 s outer-search check falls at x0.2 s instead of x1.0 s. At 1210.2 s no drone yet
  qualifies (2 candidates), and at 1220.2 s `uav_18` is given piece 20000 instead (another area, launch 1231.0 s
  against 1224.0 s), which does not pass over marker 7. This holds with or without the alarms. One layout and one
  seed, so a phase effect of the planning grid, not a systematic cost of outages. Marker 0, seen during the outage,
  is reported at 826.6 s by store-and-forward instead of 670.8 s.

## Reproduce

```bash
cd eval_results/flights_1km_20261127
./run_one.sh q1_outage --rcomm 50 --inject inject/inject_q1_outage.jsonl
./run_one.sh q1_none --rcomm 50
./run_one.sh q3_a --rcomm 100 --inject inject/inject_q3_a.jsonl
./run_one.sh q3_b --rcomm 100 --inject inject/inject_q3_b.jsonl
# on both trees; then, from this folder:
python compare_events.py <before>/twin/twin_logs_<tag>/*/events.jsonl <after>/twin/twin_logs_<tag>/*/events.jsonl
python windows.py <run>/twin/twin_logs_q1_outage/*/events.jsonl
```

`before/` and `after/` hold each run's record (`twin_<tag>.json`) and printout (`<tag>.out`).
