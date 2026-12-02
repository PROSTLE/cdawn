# Demo video — working plan

**Plan in one line:** one flight carries the video. `q3h` is the organisers' `uavsim` on the 1 km forest at R_COMM 100,
flown on the hand-in flight code `28a8ae8`, with all four template disturbances plus a second switch-off, and it passes
every hard-constraint check (`eval_results/uavsim_q3h_20261202/`). We replay its log in the console
(`tools/replay_uavsim.py`), cut in the drones' real camera frames, the graphs drawn from the same log and the check
outputs, and add one short twin-console shot of the control panel. `b100` (the same code, no disturbance, the hand-in
log) appears only on the results card. Every shot is captioned with its simulator. Target length **about 4 minutes**.

Edit this file freely as the plan changes. Rewritten 2026-12-02 around `q3h` (the user: use `b100` and `q3h` on the
hand-in code); the `q3f` cut of 2026-12-01 (code `91f002d`, no emergency dispatch) is retired, its graphs stay in
`eval_results/uavsim_q3f_20261201/`.

## 1. What the organisers ask of the video (all of it, with sources)

| Rule | Their words / source | How this plan meets it |
|---|---|---|
| A demonstration video is a required Stage 2 deliverable | PS p. 4 (03 S39, S51, S59) | this file |
| In the report: "Accessible link plus a one-line description. Ideally show at least one disturbance and the swarm's recovery." | template §13.4 | five disturbances, each with its recovery on screen; link and one line in §6 below |
| Checklist row: "Accessible link; shows a recovery" | template, Stage 2 checklist | link tested logged out (§5) |
| Stage 2 is the 1000 m × 1000 m forest at R_COMM 100 only | organisers' reply 2026-11-30 (03 S73) | every `uavsim` shot is 1 km, R_COMM 100; no 500 m footage |
| Hidden disturbances: UAV failures, communication outages, packet loss, new emergency tasks | PS p. 4; template §7 (03 S51) | shots 4a–4e show all four, in `uavsim`, in one flight |
| A centralised control panel: switch off any UAV, BER slider 0–1, parameters changed without restart | QA Q32–Q35, FAQ Q3 (03 S25) | shot 5 (twin console, labelled) |
| Detection → GCS report within 10 s, with the image | QA Q23, Q24 (03 S24) | shot 3: the camera frame and its delivery time |
| No UAV without charge, none outside the geofence; collision count and minimum separation | PS metrics; geofence e-mail 2026-11-30 (03 S72) | shot 6: the check outputs |
| Judged on the six weighted criteria | PS (03 S48) | the shot order follows them; each lower-third names the criterion |
| No length, format or host is given | — (not in any organiser document) | estimate: 4 min; YouTube unlisted (§5) |

What the judges will also hold it against: the report's §7 and §10 numbers and the submitted logs. So every number on
screen comes from a check file of the flight it shows (CLAUDE.md §3 rule 5), and every replayed shot says it is a
replay.

## 2. Why this cut wins

- **The code we hand in, the organisers' simulator, every disturbance, and it passes.** `q3h` shows the outage, a
  switch-off, packet loss, a new emergency region and the gate relay switched off, in `uavsim` on the scored world, on
  `28a8ae8`: closest pair 24.96 m (R_SAFE 20), longest sortie 1161.5 s of 1200, 0 drones outside the geofence, 9 of 10
  sites, **all 9 reports with their image at the GCS within 10 s**. Lead with that.
- **The emergency is answered, not just logged.** In `q3h` a spare is dispatched to the new region and is within 20 m
  of it 297.6 s after the mark (q3f on the old code: 464.6 s).
- **Honest framing is a strength.** A 24-drone flight takes about 9 h in `uavsim`; we say so and replay its log. The
  judges will run our Docker; a claim they can check beats a slick animation they cannot.
- **Weight order.** Mission (25 %) and comms (25 %) first, relay/roles (20 %) and recovery (15 %) as the centre,
  safety (10 %), then innovation (5 %) in one line.
- **Short.** About 15 teams' videos; a 4-minute video with chapters gets watched to the end.

## 3. Shot script (times are targets)

Mission times (T+) are the console's clock and `--from`. Event times in `q3h`'s `events.jsonl` are simulator time =
mission time + 30.9 s. Every q3h number below was read from `events.jsonl` / the check files on 2026-12-02.

| # | Time | Shot | Source | On screen (lower-third / caption) | Voice-over (gist) |
|---|---|---|---|---|---|
| 0 | 0:00–0:12 | Cold open: the full line sweeping | `q3h` replay `--from 1700` ×30, 3D Cinema | "Organisers' `uavsim` · 1 km forest · 24 drones · R_COMM 100 · hand-in code · replayed from its log" + tiles: **9/10 sites · 9/9 reports in 10 s · 0 collisions · 0 geofence exits** | "Five hidden disturbances in one flight of the organisers' simulator. Every drone came home." |
| 1 | 0:12–0:27 | The idea | report `fig6_line_and_rotation.png` (redraw dark, check its labels do not overlap) or the console Map at T+5:00 | "GCS 615 m from the forest centre · 100 m radio · 20 min battery" | the GCS is far outside a 100 m radio; a relay line pivots about it and sweeps like a conveyor; fresh drones join at the GCS end, tired ones leave at the far end; idle drones search the rest |
| 2 | 0:27–0:45 | How it is built and run | report `fig1_system_architecture.png` (fair-play boundary visible), then the replay tool's start banner (cropped, plain prompt) | "Gazebo Harmonic + ArduPilot SITL + ROS 2, organisers' Docker image · each drone sees only its camera, its telemetry and the radio · flight ≈ 9 h wall · replayed" | the code runs inside their container; positions here are exactly what their log recorded |
| 3 | 0:45–1:15 | Launch, form-up, first find | replay `--from 0` ×30, slow to ×5 from T+4:30; cut to `ardupilot_iris_gimbal_4_310.90_m4_marked.png` | Mission completion 25 % · "site 4 found by UAV-4's camera at T+4:40 · report at the GCS in 0.1 s, image in 0.3 s (limit 10 s)" | sites appear over time and are found only by the drones' cameras (ArUco); the report and its image hop down the line |
| 4a | 1:15–1:35 | **Ground station offline, T+10:00–11:30** | replay `--from 590` ×10, Map | Communication resilience 25 % · "GCS silent 90.2 s · 510 messages held in the air · delivered when it returned" | drones keep flying their slots; nothing is lost, it is held and forwarded |
| 4b | 1:35–2:00 | **Drone switched off, T+15:00** | replay `--from 895` ×5, Map → 3D Follow | Fault recovery 15 % · "UAV-11 lost, detected in 0.8 s · its landing route handed on in 0.6 s · lands on its planned spot at T+16:00 · spare UAV-18 sent as a bridge (launch T+19:07)" | the line does not wait: the dead drone glides to a checked spot and a spare fills the gap once one is free |
| 4c | 2:00–2:15 | **20 % packet loss, T+17:30–20:00** | replay `--from 1045` ×20, Map + links graph; quick 3D Follow on UAV-13 | Communication resilience · "UAV-13 finds site 1 at T+17:49 inside the loss · image at the GCS in 0.5 s · 27 of 28 report packets delivered over the flight" | retries and acknowledged images; reports still arrive in time |
| 4d | 2:15–2:30 | **New priority area, T+21:40** | replay `--from 1295` ×20, Map, the region mark | Mission · "task taken at once · the line reaches it in 350 s, a turn would take 385 s → keep the line, send a spare when one is free" | the swarm weighs the two ways to cover it and logs the decision |
| 4e | 2:30–3:05 | **Relay next to the ground station lost, T+25:00, and the spare to the priority area** | replay `--from 1495` ×5 (25 s of video reaches T+27:00), Map, link colours; then 3D Chase on UAV-17 `--from 1510` ×8 to T+27:15 | Relay & role management 20 % · "UAV-9 lost, detected in 0.4 s · spare UAV-23 launched at T+25:34 · every line drone back in contact **83 s** after the loss" · then "UAV-17 dispatched to the priority area at T+24:59 · within 20 m of it at T+26:38 (298 s after the mark)" | the most critical relay is lost and the line is cut from the GCS; a spare launches and rejoins it, and at the same time another spare flies to the priority area. Two sites found in this window (sites 9 and 6, T+26:20 and T+26:23) still reach the GCS in 2.6 s and 0.1 s |
| 5 | 3:05–3:25 | The control panel, live | twin console `python -m cdawn.server`, ×1 | caption **"twin (our simulator), same autonomy code"** · click Switch off on a row; BER slider to 1e-3; R_COMM 100 → 75 | the evaluators' panel: switch off any drone, move the bit-error slider, change parameters with no restart (same panel drives `uavsim` via the runner) |
| 6 | 3:25–3:45 | Safety and the hard constraints | `separation.png` (dark), then `fence_check` / `bag_check` / `pad_check` / `mission_log_check` output | Safety 10 % · "closest pair 24.96 m ≥ R_SAFE 20 · longest sortie 1161.5 s < 1200 s · 0 drones outside the geofence · 24/24 on pads or planned spots · mission log OK" | checked on every pose of the organisers' 10 Hz log |
| 7 | 3:45–4:00 | Results card | `sites.png` (dark), then one slide from report §10 | `uavsim` on the hand-in code: `b100` undisturbed (9/10 sites, 8/9 in 10 s, 24.94 m) beside `q3h` disturbed (9/10, 9/9, 24.96 m); twin over 80 flights, labelled twin | the same numbers as the report, each with its log |
| 8 | 4:00–4:10 | Close | slide | team name · "reproduce: `scripts/run_uavsim.sh`" · repo/commit | nothing is hardcoded: every value comes from `params.yaml` and the manifest, so the same code meets the unseen finale map |

**Shot 4e's 83 s** (from `q3h`'s `events.jsonl`, mission times; airborne drones on a line station with their radio on,
all `connected`): `gimbal_9` off at 1500.2 s; every such drone has a route to the GCS at 1527.8–1532.0 s, then from
1582.9 s on without a break to the end of the line; `gimbal_23`'s planned join is 1583.4 s. q3f on the old code took 142 s.
The `drone_lost_detected` / `bridge_ordered` / `emergency_dispatch` rows are the source of the other times. Do not
caption this shot "0 s" (07 D121's recovery measures an empty slot, not the route).

**What not to claim.** Marker 2 was not found (it appears late in the far corner; the same in every flight on this
layout). The 2nd UAV-11 spare waited 84 s for a free drone (seven `bridge_none`): say "once one is free", not "at once".
`b100` had one late report (site 7, 187.1 s, from the outer search): it is on the results card, do not hide it.

## 3b. Graphs (drawn 2026-12-02 from `q3h`'s and `b100`'s own logs)

`eval_results/uavsim_q3h_20261202/video_graphs_dark/` goes in the video (the user chose the dark set, 2026-12-01);
`video_graphs/` (white) is for the report. The same four for `b100` are in
`eval_results/uavsim_b100_28a8ae8_20261202/video_graphs{,_dark}/` (results card or report only). 1920×1080, drawn by
`tools/video_graphs.py` from the runner's `events.jsonl`, the organisers' pose archive and `fence_check.json`; every
number on them is in `numbers.json` and matches the flight's README (24.96 m, 9 of 10 sites, 9 inside 10 s, outage
90 s, 510 messages held). Use them split-screen beside the replay (replay left, graph right), with a thin vertical line
moved along in the editor at the replay's T+.

| File | Shows | Use in shot |
|---|---|---|
| `links.png` | airborne drones with a radio route to the GCS (%), and messages held in the air, with the five disturbances marked | 4a–4e (the centre of the video): each dip, then the route coming back; the queue filling during the outage and emptying when the GCS returns |
| `separation.png` | closest pair of airborne drones over the whole flight against the 20 m line | 6 (safety) |
| `sites.png` | each site: when it appeared, when it was found, how fast the report reached the GCS | 3 and 7 (mission completion) |
| `map.png` | every drone's track over the forest, the GCS, the geofence, sites found / not found, the priority-area mark | 1 or 7 (the pivot line's fan is visible) |

Re-run: `python3 tools/video_graphs.py --events ../uavsim_runs/q3h_20261201T214601Z/q3h_20261201T214601Z/events.jsonl
--archive ../uavsim_runs/hackatoons_20261201T214601Z.tar.gz --evidence eval_results/uavsim_q3h_20261202
--out eval_results/uavsim_q3h_20261202/video_graphs_dark --theme dark` (system `python3`: the venv has no matplotlib;
`--label` names another flight).

## 3c. Camera plan: 3D for the story, Map for the proof

Rule: **3D shows what happened, the flat Map shows why it worked.** Every disturbance follows one pattern:
3D establishing shot (2–3 s) → Map for the event and the recovery (links, the gap, the banner) → 3D Follow on the
drone that fixes it → back to the graph. Use what the console has (3D | Map with M, cameras Overview / Top-down /
Orbit / Follow, Follow shots Chase 1 / Lead 2 / Orbit 3 / Top 4 / Fly-by 5, Cinema with C); build nothing new.
Record each view as its own take from the same `--from` (the replay repeats exactly) and cut between them in the
editor with a short cross-dissolve, rather than switching live.

| Shot | View | Subject (from the q3h events, mission times) |
|---|---|---|
| 0 Opening | 3D, **Cinema**, Overview then slow Orbit over the line | the whole line, T+28:20 |
| 3 First find | 3D Follow, Chase → Orbit when it reports; then the camera frame | UAV-4, find at T+4:40 |
| 4a Ground station offline | **Map** (all links go grey, then return) + links graph | T+9:50–11:40 |
| 4b Drone switched off | Map for the hole → 3D Follow **Fly-by** on UAV-11 gliding to its spot | lost T+15:00, down T+16:00; bridge UAV-18 launches T+19:07 |
| 4c Packet loss | Map, links graph beside it; quick 3D Follow on the finder | UAV-13 finds site 1 at T+17:49 |
| 4d New priority area | Map (the mark and the line's footprint reaching it) | T+21:40 |
| 4e Relay next to ground station lost | Map (the line cut at the ground-station end) → 3D Follow **Chase** on UAV-23 to its slot → 3D Follow **Chase** on UAV-17 over the priority area | UAV-9 lost T+25:00; UAV-23 launches T+25:34, line whole T+26:23; UAV-17 launches T+25:11, over the mark T+27:13 |
| 8 Close | 3D Orbit around the ground-station apron, drones landing | T+40:00 on, ×60 |

Nice detail for the voice-over: the spare UAV-23 that replaced the lost relay later finds site 3 itself (T+31:45,
reported in 0.1 s).

**Labels** (Layers → Labels; the console remembers the choice, so set it before each take): Cinema hides every
label itself and shows a caption for the followed drone (name, role, height, battery), so the 3D Follow hero shots
are taken in Cinema. Map and 3D overview shots use **Compact**; never Full (24 tags) and never None in a disturbance
shot. The console names drones `UAV-<n>` (`gimbal_11` = UAV-11): say the same names in the voice-over.

Cinema mode hides the panels and the data tints: use it only for shots 0 and 8 and the Follow hero shots. Disturbance
shots keep the event banner and timer visible (judges need the numbers).

**Camera frames** for a short "what the drones saw" montage (shot 3 or 7), from
`../uavsim_runs/q3h_20261201T214601Z/q3h_20261201T214601Z/mission_log/images/`: `ardupilot_iris_gimbal_4_310.90_m4_marked.png`
(first find), `ardupilot_iris_gimbal_6_886.30_m8_marked.png`, `ardupilot_iris_gimbal_13_1100.30_m1_marked.png` (inside
the packet loss), `ardupilot_iris_gimbal_6_2140.50_m5_marked.png`. The marker is small near the top edge (it is
detected on first sight): zoom in the editor on the marked box.

## 4. How to record

- **Replay `q3h`** (positions are exactly what the flight logged; nothing simulated):
  `python tools/replay_uavsim.py eval_results/uavsim_q3h_20261202 --speed 30 --from 0 --console --console-port 8781`
  (the 3D view has the organisers' ground and trees under a hazy day sky (07 D271), and the badge reads REPLAY ×N; the
  old look: 11 §7). The console builds the 1 km world in seconds (07 D269); the tool waits, then asks for Enter: start
  the screen recording, then press Enter. Enter again pauses. Record each row of §3 as its own clip with its own
  `--from` and `--speed`; speed ramps are done in the editor. Panel buttons do nothing in a replay. Check the badge
  says UAVSIM and the port is the replay's (other sessions use 8765).
- **Dry check first (about 50 min at ×60, or spot-check with `--from`):** confirm the switch-off banners, the priority
  mark, UAV-17's flight to it and the link colours show at the times in §3; note any that do not and adjust the shot.
- **Live panel (shot 5):** the twin console, `python -m cdawn.server`, real time; caption "twin".
- **Screen capture on the Mac:** Cmd-Shift-5, "Record selected portion" around the browser window, 1920×1080 if
  possible; hide bookmarks bar and other tabs.
- **Editing:** iMovie or DaVinci Resolve. Lower-thirds in one style; captions burned in (judges may watch muted);
  voice-over by one team member, recorded in a quiet room, read from §3's gist.
- **Never on screen:** the simulator machine's address, login, VPN window, the university's name, or terminal
  prompts and paths with a username (CLAUDE.md §5). Set `PS1='$ '` and `cd` to the repo before recording.

## 5. Export and link

- Export 1080p, H.264 MP4, 30 fps. Keep the master file in the team's drive.
- Upload to **YouTube as Unlisted** (or Google Drive, "Anyone with the link can view"). Chapters in the description
  matching §3: 0:00 Overview, 0:12 The idea, 0:27 How it runs, 0:45 First find, 1:15 Ground station offline,
  1:35 Drone switched off, 2:00 Packet loss, 2:15 New priority area, 2:30 Relay lost, 3:05 Control panel,
  3:25 Safety, 3:45 Results.
- **Test the link logged out** (a private window) and on a phone before it goes into the report.
- Put the link in report §13.4, the checklist row, and the repository README.

## 6. One-line description for report §13.4

"One full flight of the organisers' `uavsim` on our hand-in code (1 km forest, 24 drones, R_COMM 100), replayed from
its log: the swarm forms its relay line, then rides out a 90 s GCS outage, a drone switched off, 20 % packet loss, a
new priority area and the loss of the relay next to the GCS, recovering from each with every drone kept 24.96 m or
more apart and inside the geofence, and every site report at the GCS within 10 s."

## 7. Order of work (2 Dec)

1. Dry check of the `q3h` replay (§4).
2. Record shots 0, 3, 4a–4e from the replay; shot 5 on the twin console.
3. Shots 1, 2, 6, 7, 8 (figures, graphs, check output, slides); voice-over; edit.
4. Upload unlisted; test the link logged out and on a phone.
5. Link into the report (§13.4, checklist) and README before the PDF is made.
