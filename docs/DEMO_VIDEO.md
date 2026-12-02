# Demo video — end-to-end plan and script

**In one line:** a 5-minute film of one real flight of the organisers' simulator (`uavsim` flight `q3h`, on the
hand-in flight code `28a8ae8`), replayed from its own log in our console. We break the swarm five ways and show it
recover each time, with graphs, camera frames and check output as the proof. One short twin shot shows the control
panel. Every number on screen comes from a log, and every shot names its simulator.

Rewritten 2026-12-02 as the full plan with a voice-over script (the user: "an end to end video plan, with script").
Sources: `eval_results/uavsim_q3h_20261202/` (README, check files, `events.jsonl.gz`),
`eval_results/uavsim_b100_28a8ae8_20261202/`, the Stage 2 report (§1, §9.1, §12) and `docs/STATUS.md`.

## 1. What the organisers ask (and how this meets it)

| Their rule (source) | How the video meets it |
|---|---|
| A demonstration video is a required Stage 2 deliverable (PS p. 4; 03 S39, S51, S59) | this plan |
| Report §13.4: "Accessible link plus a one-line description. Ideally show at least one disturbance and the swarm's recovery." | five disturbances, each with its recovery (scene 6); one line in §8 |
| Checklist: "Accessible link; shows a recovery" | YouTube unlisted, tested logged out (§7) |
| Stage 2 = 1000 m forest, R_COMM 100 only (03 S73) | every `uavsim` shot is that world |
| Hidden disturbances: UAV failures, comms outages, packet loss, new emergency tasks (03 S51) | all four kinds, plus a second failure, in one `uavsim` flight |
| Control panel: switch off any UAV, BER slider, live parameters (03 S25) | scene 9 (twin console, labelled) |
| Detection → GCS within 10 s with the image (03 S24) | scenes 5 and 6: delivery times on screen |
| Judged on six weighted criteria (03 S48) | each scene's lower-third names its criterion |
| Length, format, host | not given; we choose about 5:15 (long enough to narrate calmly), 1080p, YouTube unlisted |

## 2. The story, and why it wins

**Hook → problem → idea → proof under fire → it is safe → it is rigorous → the judges can drive it → close.**

- **Real simulator, real code, real disturbances.** Most teams will show their own simulator or one disturbance. We show
  the organisers' Gazebo + ArduPilot stack, on the code we hand in, surviving all four disturbance types in one
  flight: 9 of 10 sites, **all 9 reports at the GCS within 10 s**, closest pair 24.96 m (limit 20), 0 drones outside
  the geofence, every drone home.
- **One memorable idea.** "A relay line swung like a clock hand" is easy to remember and is drawn from the flight's own
  positions (`idea.png`).
- **A climax.** At T+25:00 the relay next to the ground station is lost and the whole line is cut off. A spare restores
  it in 83 s, while another spare flies to the priority area. That is the strongest 35 seconds we have.
- **Proof on screen, not just claims.** Camera frames the drones decoded, graphs drawn from the log, and the check
  script run live on the organisers' archive.
- **Scale and honesty.** One mission takes about 9 hours of compute on our workstation, so we built a twin that runs the
  same autonomy code, for 2,100+ flights. We say both, labelled.

**Time split (2026-12-02 review):** the judges wrote the problem, so scene 2 is 12 s, not 20; the 8 s saved go to the
climax (6e, now 45 s; 2026-12-02 retime: every scene is long enough for its voice-over at 130 words a minute), where the 3D shots need room. About 70 % of the film is the flight itself (replay, camera frames,
panel); graphs and cards are support, which fits the organisers' only ask: show a disturbance and the recovery.

**About the hardware ("we used NVIDIA").** Say it accurately: the organisers' simulator ran in their Docker image on a
workstation with 24 CPU cores, 64 GB RAM and an **NVIDIA RTX A4000 16 GB**, and one 47-minute mission took 9–11 hours of
compute (report §9.1). **Do not say the GPU accelerated the simulation:** the cameras render on the CPU, and a GPU trial
was no faster (report §9.1). Never name the university or show the machine's address or login.

## 3. Running order (5:14)

Mission times (T+) are the console's clock and the replay's `--from` (seconds). `q3h` event time = mission time + 30.9 s.
Graphs and figures are in `eval_results/uavsim_q3h_20261202/video_graphs_dark/`.

| # | Time | Scene | Picture | On-screen text (burned in) | Criterion |
|---|---|---|---|---|---|
| 1 | 0:00–0:15 | **Hook** | 3D Cinema, slow Orbit over the full line (`--from 1700` ×30) | "24 drones · 1 km forest · 100 m radio" → title "C-DAWN · Team Hackatoons" | — |
| 2 | 0:15–0:30 | **The problem** | Console Map at T+0, push in; callouts appear on the ground station, the forest, the far corner | "Ground station 615 m away · radio 100 m · battery 20 min · sites appear at random · report + image within 10 s" | — |
| 3 | 0:30–1:02 | **The idea** | `idea.png` (8 s) → 3D Follow, Chase on one line drone stepping outward one slot (`--from 520` ×10) | "One relay line, swung like a clock hand · 11 drones hold it · fresh drones join at the base" | Relay & roles 20 % |
| 4 | 1:02–1:32 | **How it is built and where it ran** | `architecture.png` (10 s) → card "Where it ran" (below) → replay tool start, terminal cropped | "Organisers' Docker image · Gazebo Harmonic · ArduPilot SITL 4.7.1 · ROS 2 Humble" · "24-core workstation, NVIDIA RTX A4000 · 47-min mission ≈ 9 h of compute · replayed from its log" | — |
| 5 | 1:32–1:50 | **First find** | 3D Follow on UAV-4 (`--from 250` ×5) → camera frame `ardupilot_iris_gimbal_4_310.90_m4_marked.png`, zoom on the box | "Site 4 found by UAV-4's camera · report at the GCS in 0.1 s · image in 0.3 s" | Mission 25 % |
| 6 | 1:50–1:56 | **Title card** | black | "Now we break it. Five disturbances, one flight." | — |
| 6a | 1:56–2:17 | **Ground station offline** | Map, split with `links.png` (`--from 590` ×10) | "T+10:00 · GCS silent 90 s · 510 messages held in the air · delivered on return" | Comms 25 % |
| 6b | 2:17–2:37 | **Drone switched off** | Map → 3D Fly-by on UAV-11 gliding to its spot (`--from 895` ×5) | "T+15:00 · UAV-11 off · noticed in 0.8 s · its next turn to UAV-16 in 0.4 s · lands on a planned spot" | Fault recovery 15 % |
| 6c | 2:37–2:55 | **Packet loss** | Map + `links.png`; quick Follow on UAV-13 (`--from 1045` ×20) | "T+17:30 · 20 % of packets dropped · UAV-13 finds site 1 · image in 0.5 s" | Comms 25 % |
| 6d | 2:55–3:13 | **New priority area** | Map, the mark appears (`--from 1295` ×20) | "T+21:40 · new priority area · line reaches it in 350 s, turning would take 385 s → keep sweeping, watch for a spare" | Mission 25 % |
| 6e | 3:13–3:58 | **Climax: relay next to the GCS lost** | Map, line goes grey from the base (`--from 1495` ×5) → 3D Chase on UAV-23 into its slot → 3D Chase on UAV-17 over the mark (`--from 1510` ×8) | "T+25:00 · UAV-9 off: whole line cut off · noticed in 0.4 s · spare UAV-23 ordered in 11 s · **line back in contact in 83 s**" → "UAV-17 sent to the priority area · within 20 m after 298 s" → "sites 9 and 6 found here: at the GCS in 2.6 s and 0.1 s" | Relay & roles 20 %, Recovery 15 % |
| 7 | 3:58–4:19 | **Safety** | `separation.png` (6 s) → terminal: `uavsim_bag_check.py` and `uavsim_fence_check.py` run on the `q3h` archive, output highlighted | "Closest pair 24.96 m (limit 20) · longest flight 1161.5 s (limit 1200) · 0 outside the geofence · 24 of 24 home" | Safety 10 % |
| 8 | 4:19–4:41 | **Scale and rigour** | numbers card, three rows animate in | "2,100+ twin flights · 24,000 drone-hours" · "56 runs in the organisers' simulator, 17 full 24-drone missions" · "817 automated tests, incl. a fair-play audit" · "vs our first design (twin): reports on time 0.2 → 7.4 of 10; separation breaches 4.2 → 0 per flight" | Innovation 5 % |
| 9 | 4:41–4:56 | **The judges' control panel** | twin console live, real time: Switch off on a row, BER slider, R_COMM 100 → 75 | "**Twin (our simulator), same autonomy code** · switch off any drone · bit errors · live parameters" | — |
| 10 | 4:56–5:14 | **Results and close** | `sites.png` (3 s) → results card → end card | Results: "`uavsim`, hand-in code · undisturbed b100: 9/10 sites, 8/9 reports in 10 s, 24.94 m · disturbed q3h: 9/10, 9/9, 24.96 m" → "C-DAWN · Team Hackatoons · github link · commit 9a820cc" | — |

**"Where it ran" card (scene 4):** left "The organisers' simulator: Gazebo Harmonic + ArduPilot SITL + ROS 2, their Docker
image, 24 drones, each with its own autopilot and camera". Right "On a 24-core workstation with an NVIDIA RTX A4000 ·
one 47-minute mission ≈ 9 hours of compute · so every flight here is replayed from its log, positions exactly as
logged".

## 4. Voice-over script (about 560 words; each scene is long enough to read its lines at a calm 130 words a minute, with a pause)

**1 · Hook (0:00)**
Twenty-four drones. One kilometre of forest. Radios that reach a hundred metres, and a ground station more than six
hundred metres away. This is C-DAWN, from Team Hackatoons.

**2 · The problem (0:15)**
Sites appear at random, every find must reach base with its image within ten seconds, batteries last twenty minutes,
and the judges can break anything while we fly.

**3 · The idea (0:30)**
Our answer is one line of drones that does everything. Anchored at the ground station, it swings across the forest like
the hand of a clock. Every drone in it both searches and relays, so wherever the line looks, the radio already reaches.
Fresh drones join at the base, step outward on a shared clock, and the one that has flown longest goes home.

**4 · How it is built (1:02)**
Every drone runs the same code and sees only its own camera, its own telemetry and the radio. This is the organisers'
own simulator, Gazebo, ArduPilot and ROS 2 in their Docker image, on our 24-core workstation with an NVIDIA RTX A4000.
One mission takes about nine hours to compute, so you are watching its log, replayed exactly as it flew.

**5 · First find (1:32)**
Four minutes forty in, UAV-4's camera reads this marker. The report is at the ground station in a tenth of a second,
and the image follows in a third of a second.

**6 · Now we break it (1:50)**
Now we break it. Five disturbances, one flight.

**6a · Ground station offline (1:56)**
Minute ten: the ground station goes silent for ninety seconds. The line does not need it, because every drone knows
its place from the clock. Five hundred messages wait in the air, and are delivered the moment it returns.

**6b · Drone switched off (2:17)**
Minute fifteen: UAV-11 is switched off mid-search. Its silence is noticed in under a second, its next turn passes to
UAV-16 in under half a second, and it comes down on a landing spot checked before take-off.

**6c · Packet loss (2:37)**
Minute seventeen: one packet in five is dropped. Retries and acknowledgements carry on. UAV-13 finds a site right in
the middle of it, and the image still arrives in half a second.

**6d · New priority area (2:55)**
Minute twenty-one: the judges mark a new priority area. The ground station weighs turning the line against letting it
sweep there, keeps the faster option, and watches for a spare that can beat it.

**6e · Relay lost (3:13)**
Minute twenty-five, the worst case. UAV-9, the relay next to the ground station, is switched off, and the whole line is
cut off from base. It is noticed in under half a second. Eleven seconds later a spare is ordered, climbs out and takes
the slot. Eighty-three seconds after the loss, every drone in the line can reach base again. Meanwhile another spare,
UAV-17, is already on its way to the priority area. And the two sites found in this window still reach base in under
three seconds.

**7 · Safety (3:58)**
Every pose in the organisers' log, checked by script: the closest any two drones came was twenty-five metres, against a
limit of twenty. No drone ran out of battery or left the geofence, and every one came home.

**8 · Scale and rigour (4:19)**
Nine hours per mission is too slow to design with, so we built a twin that runs the same autonomy code in minutes:
over two thousand flights, plus fifty-six runs in the organisers' simulator, and eight hundred and seventeen tests that
guard fair play.

**9 · Control panel (4:41)**
And for the judges, one panel: switch off any drone, add bit errors, change the radio range live. This one is our twin,
running the same code.

**10 · Close (4:56)**
Nine of ten sites, every report on time, every drone home, on the code we hand in. Nothing is hard-coded: a new map
means a new line. C-DAWN. Team Hackatoons.

## 5. Asset list (everything already exists)

| Asset | Where |
|---|---|
| Replay of `q3h` | `python tools/replay_uavsim.py eval_results/uavsim_q3h_20261202 --speed <N> --from <s> --console --console-port 8781` (one clip per scene, its own `--from` and speed; Enter starts, Enter pauses; badge must read UAVSIM / REPLAY) |
| Idea and architecture figures | `eval_results/uavsim_q3h_20261202/video_graphs_dark/idea.png`, `architecture.png` (`tools/video_figures.py`) |
| Graphs | same folder: `links.png` (scenes 6a–6e), `separation.png` (7), `sites.png` (10), `map.png` (spare, e.g. under scene 8) (`tools/video_graphs.py`) |
| Camera frames | `../uavsim_runs/q3h_20261201T214601Z/q3h_20261201T214601Z/mission_log/images/`: `ardupilot_iris_gimbal_4_310.90_m4_marked.png` (scene 5), `…gimbal_13_1100.30_m1_marked.png` (6c), `…gimbal_6_886.30_m8_marked.png`, `…gimbal_6_2140.50_m5_marked.png` (montage). The marker is small near the top edge: zoom on the marked box |
| Safety terminal (scene 7), on the Mac | `python tools/uavsim_bag_check.py ../uavsim_runs/hackatoons_20261201T214601Z.tar.gz --r-safe 20 --t-max-s 1200` and `python tools/uavsim_fence_check.py …` (as in the `q3h` README). Reading the archive takes a while: record the whole run, then cut from the command to its result lines (keep the command visible so it is clearly a real run) |
| Control panel (scene 9) | `python -m cdawn.server` (twin), real time |
| White versions for the report | `eval_results/uavsim_q3h_20261202/video_graphs/` |

**Camera rule.** 3D shows what happened; the flat Map shows why it worked. For each disturbance: 2–3 s of 3D, the
Map for the event and the recovery (banner and timer visible), then 3D Follow on the drone that fixes it. Cinema mode
(C) only for the hook, the idea shot and the Follow hero shots; labels **Compact** everywhere else, never Full. Record
each view as its own take from the same `--from` and cut with a short cross-dissolve.

**Split-screen** for 6a–6e: replay left (60 %), `links.png` right (40 %) with a thin vertical marker moved to the
replay's T+ in the editor.

## 6. What not to claim, and what never to show

- Do not say the GPU sped up the simulation (cameras render on the CPU; report §9.1).
- Do not say "10 of 10": marker 2 was not found in `uavsim` (it appears late in the far corner).
- Do not say the first spare came "at once": the bridge for UAV-11 waited 84 s for a free drone (seven
  `bridge_none` events). The scene 6b caption sticks to the turn hand-over.
- Do not say "the line restored in 0 s" (07 D121 measures an empty slot, not the route); the 83 s is the route.
- `b100` had one late report (site 7, 187.1 s, from the outer search): it stays on the results card.
- Twin numbers (scene 8, the control panel) are always labelled **twin**.
- Never on screen: the simulator machine's address, login, VPN window, the university's name, usernames in prompts or
  paths. Set `PS1='$ '`, `cd` into the repo, hide the browser's bookmarks bar and other tabs.

## 7. Recording, editing, export

1. **Dry run (10 min):** jump through the replay with `--from` at each scene's time and check the banners, the priority
   mark, UAV-17's flight and the link colours appear as in §3.
2. **Record** each scene's clip (Cmd-Shift-5, "Record selected portion", 1920×1080), then the terminal and the twin
   panel.
3. **Voice-over:** one team member, quiet room, a phone or headset mic close to the mouth, read §4 slowly. Record each
   scene's lines as a separate take.
4. **Edit** in DaVinci Resolve or iMovie: cut the picture to the voice; lower-thirds in one style (white text, the
   graphs' blue as the accent); captions burned in (judges may watch muted); quiet music bed at −25 dB under the voice,
   none under the climax.
5. **Export** 1080p H.264, 30 fps. Upload to **YouTube, Unlisted**, with chapters: 0:00 Overview · 0:30 The idea ·
   1:02 How it runs · 1:32 First find · 1:50 Disturbances · 3:13 Relay lost · 3:58 Safety · 4:19 Scale · 4:41 Control
   panel · 4:56 Results.
6. **Test** the link logged out in a private window and on a phone, then put it in report §13.4, the checklist row and
   the README.

## 8. One-line description for report §13.4

"One full flight of the organisers' `uavsim` on our hand-in code (1 km forest, 24 drones, R_COMM 100), replayed from
its log: the swarm sweeps its relay line and rides out a 90 s GCS outage, two drones switched off (including the relay
next to the GCS), 20 % packet loss and a new priority area, recovering from each with all 9 reports at the GCS within
10 s, every drone at least 24.96 m apart and none outside the geofence."

The report PDF of 2026-12-02 still says the video is "recorded from uavsim flight q3f": replace that line with the one
above.

## 9. How the silent cut was made (2026-12-02)

The picture was cut to §3's times exactly (5:14, 15 scenes); the voice-over from §4 is laid over it later. Output is
kept outside the repository: `~/Desktop/iitb/demo_video/` (`cdawn_demo_silent.mp4`, one clip per scene, `scenes.csv`
with each scene's source, one still per scene).

- **Footage:** `tools/record_demo.py` runs `tools/replay_uavsim.py` on a pseudo-terminal, presses its Enter when the
  capture starts, and grabs the console from Chrome's headless mode (GPU WebGL, exactly 1920×1080, no browser chrome)
  with the DevTools screencast at about 50 fps. One take per view, each from its own `--from` at §3's speed; console
  on port 8787, panel 8797 (8781 was held by another session). The console's code is unchanged: for the recording
  only, the Map and split-screen takes hide the side panels (as Cinema does in 3D), the viewbar is hidden and the
  Cinema name tag sits top-left so the burned-in captions have the bottom.
- **Split screen (6a–6e):** replay left 1152 px, `links.png` right at 40 % with a white marker at the replay's T+,
  placed on the graph's minutes axis (`tools/video_graphs.py`: x from 0.075 to 0.965 of the width, 0–48 min).
- **Terminals:** real output. Scene 4 is the replay tool's own start-up lines; scene 7 is `uavsim_bag_check.py` and
  `uavsim_fence_check.py` run on the Mac on the `q3h` archive (exit 0 both; the fence check is shown without
  `--manifest`, which gives the same output).
- **Where the cut differs from §3:** 6b shows the Map to T+15:30, then the Fly-by on UAV-11 from there to its landing
  (T+16:00). 6c shows the Map first, then the Follow on UAV-13 from the same `--from`. 6d's 3D shot is the Overview,
  not a Follow. In 6e, UAV-17 is a Chase on the approach to the priority dome (it disappears when UAV-17 reaches it,
  T+26:38), then a Top shot over the mark, because the Chase camera points at the sky once UAV-17 hovers at 70 m.
  Scene 2's push-in and callouts were added in the edit (the Map has no zoom). Scene 9 is the twin console at real
  time: Switch off on UAV-2's row, the BER slider to 1e-3 and R_COMM 100 → 75, each shown in the console's own banner.

## 10. Silent cut v2: text over footage (2026-12-02)

The user's review of v1: good shots, but the flat text pages and the right-hand split panel looked like slides. v2
(`~/Desktop/iitb/demo_video/cdawn_demo_silent_v2.mp4`, 5:14, every scene at §3's time; `scenes_v2.csv` lists each
scene's takes) keeps every number and fact of v1 and changes only the editing. About 91 % of the runtime is the
flight or a camera frame; the only full-frame figures are `idea.png`, `architecture.png`, `separation.png` and a
`links.png` recap at the end of 6e.

- **No slides.** "Where it ran", the scale lines and the results are captions over 3D footage of `q3h` (a push-in
  on the line, a ×60 time-lapse, the landings at the GCS after T+40:00). The break card sits on dimmed footage.
  Scene 7 shows `separation.png`, then the two real result lines of `uavsim_bag_check.py` and
  `uavsim_fence_check.py` (command in small type above each) over a close shot of the GCS apron.
- **Disturbances full frame.** One caption each (criterion, one or two short lines, simulator footer); the
  console's own banner stays visible. Captions are plain lines, not chains of facts; straight cuts inside a scene,
  dissolves of varied length between scenes, captions come in a beat after the shot.
- **Scene 5** shows UAV-4's whole camera frame with a box round the marker, then zooms in on it ("ArUco marker 4 ·
  decoded").
- **Recording (display only, console code unchanged).** `tools/record_demo.py` takes on ports 8787/8797; a runtime
  style sheet removes the side panels, floats the top bar and restyles the banner and the follow tag (no coloured
  side stripe, Helvetica Neue); camera moves are eased paths set through `window.cdawn` at runtime; fog density is
  lowered at runtime, and the "Camera footprints" layer is switched off for UAV-23's climb-out and the landings,
  whose large footprints washed out the frame. Banners are hidden in scenes 3, 4, 7, 8 and 10, which are not about
  a disturbance. The recipe (style sheet, shot list, helpers) is kept beside the builder in
  `~/Desktop/iitb/demo_video/make/` (`compose_v2.py`, `v2_recording/`), outside the repository.
