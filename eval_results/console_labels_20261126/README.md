# Console drone labels in `uavsim` and the twin (2026-11-26)

Display-only fix in `web/` (07 change log 2026-11-26): badges show the drone's trailing number for either naming,
names read `UAV-N`, and a drone at rest on the ground and not failed (`PAD_READY`, `CHARGING`, `LANDED_OUT`) carries
no badge unless selected or hovered. "Before" is `origin/main` at `0f7bbf6`; "after" is the commit of this branch's fix.
Screens at 1280 x 720, compact labels.

**`uavsim`**: console pointed at a copy of `eval_results/uavsim_b14_20261124/flight_b2/events.jsonl.gz` (1 km forest,
B14 flight B2) cut at mission time 2180.5 s (35:50 on the console clock): 16 airborne, drones 16, 17, 18, 19, 20 and 22 landed out, 4
charging, 23 on its pad. To load in reasonable time on a busy Mac the copy kept every record other than `state`
and `topology` records, every 20th of those two, and the last 20 `state` and last 5 `topology` records; labels depend only on the latest
state. The panel port was a local listener with no runner behind it (commands were not used).
- `uavsim_before_3d.jpg`, `uavsim_before_map.jpg`: 24-character `ardupilot_iris_gimbal_N` pills piled by the GCS;
  swarm list truncated ("ardupilot_iris_gi").
- `uavsim_after_3d.jpg`, `uavsim_after_map.jpg`: number badges, `UAV-N` in the swarm list. In the 3D view the page drew
  16 badges, exactly the airborne drones (0–3, 5–15, 21); none for 4, 16–20, 22, 23.
- `uavsim_after_selected_landed_out.jpg`: landed-out UAV-16 selected gets its tag back; the card's name tooltip reads
  `ardupilot_iris_gimbal_16`.

**Twin**: `python -m cdawn.server`, default world (`uavsim_forest_1000`), launched at x40 and paused at the end of the
mission (40:01 / 40:02). Two live runs, one per code version; they differ in detail (the console's clock-paced loop),
not in what the labels show.
- `twin_before_map.jpg`, `twin_before_3d.jpg`: landed-out drones 18, 19, 20, 22, 23 carry badges by the GCS.
- `twin_after_map.jpg`, `twin_after_3d.jpg`: the same five are plain dots; the airborne line's badges are unchanged.

> **2026-12-02 (07 D273):** the console screenshots this file names were removed from the repository (an old design of the page); the logs and text records stay. To see one: `git show 42ac437:<its path>`.
