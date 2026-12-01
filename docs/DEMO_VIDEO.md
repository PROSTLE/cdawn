# Demo video — working plan

**Plan in one line:** one flight carries the video. `q3f` is the organisers' `uavsim` on the 1 km forest at R_COMM 100
with all four template disturbances plus a second switch-off, and it passes every hard-constraint check
(`eval_results/uavsim_q3f_20261201/`). We replay its log in the console (`tools/replay_uavsim.py`), cut in the drones'
real camera frames and the check outputs, and add one short twin-console shot of the control panel. Every shot is
captioned with its simulator. Target length **about 4 minutes**.

Edit this file freely as the plan changes. Rewritten 2026-12-01 around `q3f`; the earlier shot list (M1 / Q1 / Q2
replays, 500 m segment) is retired because Stage 2 is 1 km at R_COMM 100 only (03 S73).

## 1. What the organisers ask of the video (all of it, with sources)

| Rule | Their words / source | How this plan meets it |
|---|---|---|
| A demonstration video is a required Stage 2 deliverable | PS p. 4 (03 S39, S51, S59) | this file |
| In the report: "Accessible link plus a one-line description. Ideally show at least one disturbance and the swarm's recovery." | template §13.4 | four disturbances and a second failure, each with its recovery on screen; link and one line in §6 below |
| Checklist row: "Accessible link; shows a recovery" | template, Stage 2 checklist | link tested logged out (§5) |
| Stage 2 is the 1000 m × 1000 m forest at R_COMM 100 only | organisers' reply 2026-11-30 (03 S73) | every `uavsim` shot is 1 km, R_COMM 100; no 500 m footage |
| Hidden disturbances: UAV failures, communication outages, packet loss, new emergency tasks | PS p. 4; template §7 (03 S51) | segment 4 shows all four, in `uavsim`, in one flight |
| A centralised control panel: switch off any UAV, BER slider 0–1, parameters changed without restart | QA Q32–Q35, FAQ Q3 (03 S25) | segment 5 (twin console, labelled) |
| Detection → GCS report within 10 s, with the image | QA Q23, Q24 (03 S24) | segment 3: the camera frame and its delivery time |
| No UAV without charge, none outside the geofence; collision count and minimum separation | PS metrics; geofence e-mail 2026-11-30 (03 S72) | segment 6: the check outputs |
| Judged on the six weighted criteria | PS (03 S48) | the segment order follows them; each lower-third names the criterion |
| No length, format or host is given | — (not in any organiser document) | estimate: 4 min; YouTube unlisted (§5) |

What the judges will also hold it against: the report's §7 and §10 numbers and the submitted logs. So every number on
screen comes from a check file of the flight it shows (CLAUDE.md §3 rule 5), and every replayed shot says it is a
replay.

## 2. Why this cut wins

- **One flight, every disturbance, the organisers' simulator.** Most teams will show a disturbance or two in their own
  simulator. `q3f` shows the outage, a switch-off, packet loss, a new emergency region and the gate relay switched off,
  in `uavsim` on the scored world, and it passes: closest pair 23.49 m (R_SAFE 20), longest sortie 1161.4 s of 1200,
  0 drones outside the geofence, 9 of 10 sites. Lead with that.
- **Honest framing is a strength.** A 24-drone flight takes about 10 h in `uavsim`; we say so and replay its log. The
  judges are professors who will run our Docker; a claim they can check beats a slick animation they cannot.
- **Weight order.** Mission (25 %) and comms (25 %) first, relay/roles (20 %) and recovery (15 %) as the centre,
  safety (10 %), then innovation (5 %) in one line.
- **Short.** About 15 teams' videos; a 4-minute video with chapters gets watched to the end.

## 3. Shot script (times are targets)

Mission times are the console's T+ clock (= `--from`). Event times in `events.jsonl` are simulator time = mission
time + 30.8 s in `q3f`.

| # | Time | Shot | Source | On screen (lower-third / caption) | Voice-over (gist) |
|---|---|---|---|---|---|
| 0 | 0:00–0:12 | Cold open: the full line sweeping, ×30 | `q3f` replay, `--from 1000` | "Organisers' `uavsim` · 1 km forest · 24 drones · R_COMM 100 · replayed from its log" + four tiles: **9/10 sites · 0 collisions · 0 geofence exits · 0 flat batteries** | "Five hidden disturbances in one flight of the organisers' simulator. Every drone came home." |
| 1 | 0:12–0:40 | The problem and the idea | report figure 1 (context view) + one animated diagram or the console at T+0 | "GCS 615 m from the forest centre · 100 m radio · 20 min battery" | the GCS is far outside a 100 m radio; a relay line pivots about it and sweeps like a conveyor; fresh drones join at the GCS end, tired ones leave at the far end; idle drones search the rest |
| 2 | 0:40–0:55 | How it was run | terminal (cropped, plain prompt): `scripts/run_uavsim.sh` start lines, then the replay tool's banner | "Gazebo Harmonic + ArduPilot SITL + ROS 2, organisers' Docker image · flight ≈ 10 h wall · replayed at ×30" | the code runs inside their container, sees only its camera, its telemetry and the radio; positions here are exactly what their log recorded |
| 3 | 0:55–1:25 | Launch, form-up, first find | `q3f` replay ×30 from 0, slow to ×5 around the first report; cut to `ardupilot_iris_gimbal_4_310.90_m4_marked.png` | Mission completion 25 % · "marker 4 found by camera · report + image at the GCS in X s (limit 10 s)" | sites spawn over time and are found only by the drones' cameras (ArUco); the report and its image hop down the line |
| 4a | 1:25–1:45 | **GCS outage 600–690 s** | replay `--from 590` ×10 | Communication resilience 25 % · "GCS silent 90.2 s · no false loss alarms · reports held and delivered on return" | drones keep flying their slots; a site found during the outage is stored and forwarded |
| 4b | 1:45–2:10 | **Drone switched off at 900 s** | replay `--from 895` ×5, select gimbal_11 | Fault recovery 15 % · "detected 0.8 s · turn handed on 0.4 s · bridge ordered 11 s · lands on its planned spot" | the line does not wait: the next drone takes its turn, a spare is sent, the dead drone glides to a checked spot |
| 4c | 2:10–2:25 | **Packet loss 20 %, 1050–1200 s** | replay `--from 1045` ×20, links panel | Communication resilience · "report PDR 30/31 = 0.968 over the flight" | retries and acknowledged images; reports still arrive |
| 4d | 2:25–2:45 | **New emergency region at 1300 s** | replay `--from 1295` ×20, the region marker | Mission · "emergency task at once · line footprint reaches it in 350.5 s; a turn would take 385.5 s → keep the line" | the swarm prioritises it and chooses the faster way to cover it (decision logged) |
| 4e | 2:45–3:10 | **Gate relay switched off at 1500 s** (the drone next to the GCS) | replay `--from 1495` **×8** (25 s reaches T+28:15; ×5 would stop at T+27:00, before the recovery), link colours | Relay & role management 20 % · "detected 0.6 s · spare ordered after 11 s · spare in the line and every line drone reconnected **142 s** after the loss (R_COMM 100, from the flight log)" | the most critical relay lost: for about two minutes almost the whole line is cut off and holds its messages, apart from two short contacts as it swings; a spare launches, joins, and the line keeps its route to the GCS from there |
| 5 | 3:10–3:30 | The control panel, live | twin console `python -m cdawn.server`, ×1 | caption **"twin (our simulator), same autonomy code"** · click Switch off on a row; BER slider to 1e-3; R_COMM 100 → 75 | the evaluators' panel: switch off any drone, move the bit-error slider, change parameters with no restart (same panel drives `uavsim` via the runner) |
| 6 | 3:30–3:48 | Safety and the hard constraints | `tracks.png`, terminal output of `bag_check`, `fence_check`, `pad_check`, `mission_log_check` | Safety 10 % · "closest pair 23.49 m ≥ R_SAFE 20 · longest sortie 1161.4 s < 1200 s · 0 drones outside the geofence · 24/24 on pads or planned spots · mission log OK" | checked on every pose of the organisers' 10 Hz log |
| 7 | 3:48–4:05 | Results card | slide from report §10 | `uavsim`: `b100` (undisturbed) beside `q3f` (disturbed); twin mean ± std over seeds, labelled twin | the same numbers as the report, each with its log |
| 8 | 4:05–4:15 | Close | slide | team name · "reproduce: `scripts/run_uavsim.sh`" · repo/commit | nothing is hardcoded: every value comes from `params.yaml` and the manifest, so the same code meets the unseen finale map |

`X s` in shot 3 and every other number: read it from `events.jsonl.gz` / the check files of `q3f` when recording,
never typed from memory.

**Shot 4e's 142 s** (from `q3f`'s `events.jsonl.gz`, mission times): `gimbal_9` off at 1500.2 s; every drone holding a
line slot has a route to the GCS at 1524.5–1531.8 s, 1616.2–1619.3 s, and from 1636.0 s to 2729.7 s without a break;
`gimbal_20` is on station at 1642.2 s. Sites 9 and 6, found at 1579.7 s and 1583.7 s in the gap, reach the GCS at
1615.4 s and their images 36.1 s and 32.2 s after the find: outside the 10 s, so do not say every report was in time.
The console's "Last report ≤ 10 s" light turns red at about T+26:56 and stays red in this clip: that is correct, leave it in.
Do not caption this shot "0 s" (07 D121's recovery measures an empty slot, not the route).

**Optional swap (only if it lands and passes in time):** `q3e` (the same flight on `35b0e74` with the emergency
dispatch, 07 D264) lands about 2 Dec 02:00–04:00 IST. If it passes every check and the hand-in commit becomes
`35b0e74`, re-record shot 4d from `q3e` (dispatch reaches the region sooner). Otherwise ship with `q3f`; do not hold
the video for it.

## 3b. Graphs (made 2026-12-01 from `q3f`'s own logs)

`eval_results/uavsim_q3f_20261201/video_graphs/`, 1920×1080, plain publication style (white, short titles; `--theme dark` for a dark set), drawn by `tools/video_graphs.py` from the runner's
`events.jsonl`, the organisers' pose archive and `fence_check.json`; every number on them is in `numbers.json` and
matches the flight's README (23.49 m, 9 of 10 sites, 7 inside 10 s, outage 90 s). Use them split-screen beside the
replay (replay left, graph right), with a thin vertical line moved along in the editor at the replay's T+.
**Chosen (the user, 2026-12-01): the dark set `video_graphs_dark/` goes in the video; the white set in the report.**

| File | Shows | Use in shot |
|---|---|---|
| `links.png` | airborne drones with a radio route to the GCS (%), and messages held in the air, with the five disturbances marked | 4a–4e (the centre of the video): each dip, then the route coming back; the queue filling during the outage and emptying when the GCS returns |
| `separation.png` | closest pair of airborne drones over the whole flight against the 20 m line | 6 (safety) |
| `sites.png` | each site: when it appeared, when it was found, how fast the report reached the GCS | 3 and 7 (mission completion) |
| `map.png` | every drone's track over the forest, the GCS, the geofence, sites found / not found, the emergency mark | 1 or 7 (the pivot line's fan is visible) |

Re-run for another flight (e.g. `b100` or `q3e` once copied to the Mac):
`python3 tools/video_graphs.py --events <run>/events.jsonl --archive <team>_<UTC>.tar.gz --evidence eval_results/<flight folder> --out eval_results/<flight folder>/video_graphs --label "<simulator, flight, settings, code>"`
(system `python3`: the venv has no matplotlib).

## 3c. Camera plan: 3D for the story, Map for the proof (2026-12-01)

Rule: **3D shows what happened, the flat Map shows why it worked.** Every disturbance follows one pattern:
3D establishing shot (2–3 s) → Map for the event and the recovery (links, the gap, the banner) → 3D Follow on the
drone that fixes it → back to the graph. Use what the console has (3D | Map with M, cameras Overview / Top-down /
Orbit / Follow, Follow shots Chase 1 / Lead 2 / Orbit 3 / Top 4 / Fly-by 5, Cinema with C); build nothing new.
Record each view as its own take from the same `--from` (the replay repeats exactly) and cut between them in the
editor with a short cross-dissolve, rather than switching live.

| Shot | View | Subject (from the q3f events) |
|---|---|---|
| 1 Opening | 3D, **Cinema**, Overview then slow Orbit over the line | the whole line, T+16:40 |
| 4 First find | 3D Follow, Chase → Orbit when it reports; then the camera frame | `gimbal_4`, find at T+4:40 |
| 5a Ground station offline | **Map** (all links go grey, then return) + links graph | T+9:50–11:40 |
| 5b Drone switched off | Map for the hole and hand-over → 3D Follow **Fly-by** on the spare | lost `gimbal_11` T+15:00; turn to `gimbal_17`; spare `gimbal_23` launches T+16:04, in place ~T+17:50 |
| 5c Packet loss | Map, links graph beside it; quick 3D Follow on the finder | `gimbal_13` finds site 1 at T+17:49, reported in 0.1 s |
| 5d New priority area | Map (the mark and the line's footprint reaching it) | T+21:40 |
| 5e Relay next to ground station lost | Map (the line cut at the ground-station end) → 3D Follow **Chase** on the spare to its slot | lost `gimbal_9` T+25:00; spare `gimbal_20` launches T+26:41, on station T+27:22 (142 s after the loss) |
| 9 Close | 3D Orbit around the ground-station apron, drones landing | T+40:00 on, ×60 |

**Labels** (Layers → Labels; the console remembers the choice, so set it before each take): Cinema hides every
label itself and shows a caption for the followed drone (name, role, height, battery), so the 3D Follow hero shots
are taken in Cinema. Map and 3D overview shots use **Compact** (a number on each flying drone, a tag only on the one
that needs a look: switched off, radio off); never Full (24 tags) and never None in a disturbance shot. The console
names drones `UAV-<n>` (`gimbal_11` = UAV-11): say the same names in the voice-over.

Cinema mode hides the panels and the data tints: use it only for shots 1 and 9 and the Follow hero shots. Disturbance shots keep the event
banner and timer visible (judges need the numbers). Before recording, check in one ×60 pass that the banner, the Map
links and Follow all work in a replay.

## 4. How to record

- **Replay `q3f`** (positions are exactly what the flight logged; nothing simulated):
  `python tools/replay_uavsim.py eval_results/uavsim_q3f_20261201 --speed 30 --from 0 --console --console-port 8781`
  (the 3D view has the organisers' ground and trees under a hazy day sky (07 D271), and the badge reads REPLAY ×N; the old look: 11 §7)
  The console builds the 1 km world in seconds (07 D269); the tool waits, then asks for Enter: start the screen
  recording, then press Enter. Enter again pauses. Record each row of §3 as its own clip with its own `--from` and
  `--speed`; speed ramps are done in the editor. Panel buttons do nothing in a replay. Check the badge says UAVSIM and
  the port is the replay's (memory: other sessions use 8765).
- **Dry check first (10 min):** run the command above at ×60 to the end and confirm the switch-off banners, the
  emergency region and the link colours show at the times in §3; note any that do not and adjust the shot.
- **Camera frames:** `../uavsim_runs/q3f_20261130T130654Z/mission_log/images/` (28 frames, each with a `_marked`
  copy). File names carry the drone, simulator time and marker id.
- **Live panel (shot 5):** the twin console, `python -m cdawn.server`, real time; caption "twin".
- **Screen capture on the Mac:** Cmd-Shift-5, "Record selected portion" around the browser window, 1920×1080 if
  possible; hide bookmarks bar and other tabs.
- **Editing:** iMovie or DaVinci Resolve. Lower-thirds in one style; captions burned in (judges may watch muted);
  voice-over by one team member, recorded in a quiet room, read from §3's gist.
- **Never on screen:** the simulator machine's address, login, VPN window, the university's name, or terminal
  prompts and paths with a username (CLAUDE.md §5). Set `PS1='$ '` and `cd` to the repo before recording.

## 5. Export and link

- Export 1080p, H.264 MP4, 30 fps. Keep the master file in the team's drive.
- Upload to **YouTube as Unlisted** (or Google Drive, "Anyone with the link can view"). Add chapters in the
  description matching §3 (0:00 Overview, 0:55 First find, 1:25 Outage, 1:45 Switch-off, 2:10 Packet loss,
  2:25 Emergency, 2:45 Gate relay lost, 3:10 Control panel, 3:30 Safety, 3:48 Results).
- **Test the link logged out** (a private window) and on a phone before it goes into the report.
- Put the link in report §13.4, the checklist row, and the repository README.

## 6. One-line description for report §13.4

"One full flight of the organisers' `uavsim` (1 km forest, 24 drones, R_COMM 100), replayed from its log: the swarm
forms its relay line, then rides out a 90 s GCS outage, a drone switched off, 20 % packet loss, a new emergency region
and the loss of its gate relay, recovering from each with every drone kept 23.49 m or more apart and inside the
geofence."

## 7. Order of work (1–2 Dec)

| When (IST, estimate) | Step |
|---|---|
| 1 Dec, now | dry check of the `q3f` replay (§4); record shots 0, 3, 4a–4e; record shot 5 on the twin console |
| 1 Dec, afternoon | shots 1, 2, 6, 8 (figures, terminal, slides); voice-over; first edit |
| 1 Dec, after `b100` lands (~15:30) | results card (shot 7) from `b100` + `q3f` check files; final edit; upload unlisted; test the link |
| 1 Dec, evening | link into the report (§13.4, checklist) before the PDF is made |
| 2 Dec, 02:00–04:00 | only if `q3e` passes and is the hand-in commit: re-record shot 4d, re-upload to the same link if the host allows (YouTube does not: keep `q3f`'s cut instead) |
