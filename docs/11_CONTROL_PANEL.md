# 11 · The control panel — what the evaluators need on screen

Status: **spec v1 · 2026-11-15.** "Have" = in the console today (`web/`, `cdawn/server/app.py`).
"Add" = not built; package W7 in [05](05_PLAN.md) builds it in the priority order of §5.
Facts `[S#]` are in [03](03_SOURCE_OF_TRUTH.md).

## 1. Why there is a panel at all

The organisers asked for it. They want **one centralised control panel** on which an evaluator can
select any single UAV and switch it off during the mission, move a bit-error-rate slider between 0
and 1, and change parameters while the run continues, so they do not restart for every change
`[S25][S57]`. Configuration files are also wanted, for repeated runs with different values `[S25]`.
The 3D scene, camera shots and styling are **not** asked for and are not scored (00 §6).

So the panel has one user, the evaluator, and three jobs:

1. **Disturb** the swarm in every way the brief names: UAV failures, communication outages, packet
   loss, new emergency tasks, changed parameters `[S51][S58]`.
2. **Show the response** in the organisers' own metric names `[S30]`, as it happens.
3. **Prove compliance** with the fixed rules at a glance: range, separation, battery time, geofence,
   10 s reporting.

Design rules: every control works mid-run with no restart; every action is written to the log with
its time; every number on screen comes from the same log the report uses; labels are plain words
with units; nothing about the world is typed in `web/` (04).

## 2. Layout

```
┌ top bar ─────────────────────────────────────────────────────────────────────────────────────┐
│ world · seed · fleet │ ▶ Launch / Pause │ speed │ mission clock · time left │ New run ▾ │ End mission │
├ left: DISTURB ──────────┬ centre: map ──────────────────────────────┬ right: SWARM ───────────┤
│ Selected UAV card       │ top-down by default, 3D on a toggle        │ one row per UAV:         │
│ Failures                │ line and link slots, links coloured by     │ name · role · hops ·     │
│ Communication           │ delivery, hop counts, found sites,         │ battery time left ·      │
│ Tasks                   │ interference zones, emergency regions      │ [Switch off]             │
│ Evaluator parameters    │ event banner + recovery timer (top)        │ NETWORK (topology, stats)│
│ Scripted run            │ compliance lights (bottom)                 │ REPORTS (image, latency) │
├─────────────────────────┴────────────────────────────────────────────┴──────────────────────────┤
│ SCORECARD: Mission │ Communication │ Relay & roles │ Recovery │ Safety     · timeline · log    │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Controls (left column, in this order)

| Group | Control | What it does | Asked for by | Status |
|---|---|---|---|---|
| **Selected UAV** | click a UAV on the map or its row | selects it; card shows name, role, hops to GCS, height, battery time left, current task | `[S25]` | Have (07 D218: role in words, a pill only for switched off / radio off, time left under the charge, Task cell) |
| | **Switch off** | the UAV fails now (falls or lands dead); logged | `[S25]` "select and switch off" | Have (renamed "Switch off", 07 D165) |
| | **Radio off / on** | its radio stops; the aircraft keeps flying | `[S51]` communication outage | Have |
| | **Battery fault** | drain multiplied by the scenario's factor | not asked: S20 is a changed limit, covered by `T_MAX_BATTERY` below | Removed from the panel (07 D189): the runner does not take it, and a drain early in a sortie ran the drone flat in the twin; the twin's command stays for scripts |
| | **Return to service** | a failed or parked UAV becomes available again | — | Removed from the panel (07 D189): twin only, not asked; the twin's command stays for scripts |
| | **Recall** | this UAV returns to its pad and lands | `[S58]` return for recharging | Add |
| **Failures** | **Switch off a line UAV / a link relay** | fails the first airborne UAV in that role | `[S51]` | Have (group "Switch off a UAV": Link relay, Searcher; 07 D217) |
| | **Switch off N at once** (2, 3) | simultaneous failures | `[S30]` performance after failures | Add |
| | **Switch off in every row** | a small button on each swarm-list row, so no selection step is needed | `[S25]` | Have (07 D165) |
| **Communication** | **Bit error rate** slider, 0 to 1, logarithmic, with a number box and presets 0, 1e-5, 1e-4, 1e-3, 1e-2, 1 | changes the link model live; beside it, the resulting loss rate for a report packet and an image chunk | `[S25]` | Have, both simulators: the logarithmic slider (back since 07 D187, bounds from `console.ber_slider`), number box, presets and the loss read-out per attempt from `LinkModel.per` (B06, 07 D173) |
| | **Packet loss** slider, 0–100 % | drops that share of packets on every link, independent of bit errors | `[S51]` packet loss | Have, both simulators (B06, 07 D185): logged as `param` `loss`, value in force beside it |
| | **Cut a link** | click a link on the map to cut it; click again to restore | `[S51]`, QA Q28 | Add |
| | **GCS outage** on / off | the GCS radio is silent | `[S51]` | Have, both simulators (`uavsim` since 07 D186: the runner's GCS node off the radio, its step waits) |
| | **Interference zone** | click the map to place a zone; radius and strength from the scenario; clear all | not asked: S58 names communication outages and packet loss, which GCS outage, Radio off, packet loss and the bit-error slider cover | Removed from the panel and the twin (07 D216, the user's decision 2026-11-23): twin only, a dead grey button in `uavsim`; the `interference` batch profile went with it |
| **Tasks** | **New emergency** | click the map to mark a high-priority region; the swarm must reprioritise | `[S58]` | Have ("Add emergency" under "New task": one toggle, armed for one click, Esc cancels; 07 D217) |
| | **Add UAV** ("Launch a spare") | launches the next parked UAV | — | Removed from the panel 2026-11-20 (as 07 D189): not asked, twin only, and the swarm launches its own spares (D144); the twin's command stays for scripts |
| | **End mission** | every UAV returns to its own pad and lands | `[S58]` finish safely in time | Add |
| **Evaluator parameters** | **`R_COMM`** slider, never above the 100 m ceiling | live | `[S21][S22]` | Have |
| | **`R_SAFE`** slider, live only up to the largest whole metre below the running line's spacing (24 m at 20 + 5 m); New run 5–40 m | live | `[S22]` | Have; live top since 07 D215 (a higher live value left pairs below it) |
| | **`T_MAX_BATTERY`** slider, 10–20 min | live; every return is re-planned | `[S20][S22]` | Have; floor 10 min since 07 D215 (a live drop to 5 min put 11 sorties over it) |
| | each shows the value in force and where it came from (`params.yaml` or the panel) | | 04 | Add (source label) |
| **Scripted run** | **Load disturbance script** (a YAML list of timed actions, the format of `scenarios/eval_profiles.yaml`) | replays the same disturbances on any seed | `[S25]` config files for multiple runs | Add (the batch runner already reads this format) |
| | **Download logs** | the run's event log, and in `uavsim` the path of the run archive | `[S26][S27]` they extract logs | Have, both simulators (07 D219): "Download run log (events.jsonl)" in the Log tab serves the run's `events.jsonl` (the twin's run folder, or the `uavsim` runner's log the console tails; never `judge.jsonl`); "Download sitrep (.txt)" in the Sitrep tab. The run archive path: add |

Wind gust: removed from the panel 2026-11-20 (as 07 D189: not asked, twin only; a scripted wind change still shows in the banner).
Remove from the first screen (keep under a "More" fold): forest see-through, sun
elevation, camera shots, cinema mode.

## 4. Read-outs

### 4.1 Scorecard (bottom strip), one block per scored criterion `[S48]`, the organisers' metric names `[S30]`

**Built 2026-11-19 (B06, 07 D173)**: five blocks titled with the organisers' criteria and their weights, each a
headline number and two lines; judge-side numbers labelled ("judge-side (twin truth)" in the twin, "our telemetry"
in `uavsim`). Rows below marked "add" that are not in it are listed in B06's Progress.

| Block | Shows | Status |
|---|---|---|
| **Mission** | sites found / appeared · completion rate · mean time from appearance to detection · priority-weighted score · time of last delivery | Have (found, score); add completion rate and appearance → detection |
| **Communication** | packet delivery ratio (reports, images) · latency detect → GCS, median and 95th percentile · connectivity availability · downtime and longest outage · reports inside 10 s with image | Have |
| **Relay and roles** | line UAVs / link relays flying and needed · reassignments, planned and unplanned · reconfiguration efficiency | Have (relays, reassignments); add the planned/unplanned split and efficiency |
| **Recovery** | last disturbance · time to recover · metrics before and after it (finds per minute, connectivity) | Have (recovery time); add before/after |
| **Safety** | collisions · minimum separation against `R_SAFE` · flat batteries · geofence exits · longest sortie against `T_MAX_BATTERY` | Have (first four); add longest sortie |

### 4.2 Compliance lights (under the map)

Five lights, green or red, each with its live number: every hop ≤ `R_COMM` · minimum separation ≥
`R_SAFE` · longest sortie ≤ `T_MAX_BATTERY` · all UAVs inside the geofence · last report inside
10 s. **Have** (B06 step 4, 07 D169: metrics.py's numbers in the twin, "our telemetry" from the runner's log in
`uavsim`). This is the single most useful thing for a jury that checks rules from logs `[S27]`.

### 4.3 Event banner and recovery timer (over the map)

When anything in §3 is used: a banner naming it ("UAV-4 switched off at 12:40"), a pulse on the
affected UAV or link, a running timer, then "recovered in 14 s: slot taken by UAV-9". **Have** (B06 step 3, 07 D168:
the figure is metrics.py's 07 D121 recovery, live "so far" until the line ends; the row pulses, not the 3D link)
(08 U7). This is what makes fault recovery (15 %) visible in the video and at the finale.

### 4.4 Reports panel (right)

One card per reported site: marker id and type, position, the **image** the UAV sent, time of
appearance (evaluator view only), time detected, time at the GCS, latency against the 10 s limit,
which UAV, how many hops. The organisers require the image itself inside the 10 s, not a
reconstruction from logs afterwards (QA Q24, `[S24]`). In the twin the image is a placeholder;
in `uavsim` it is the camera crop. **Add** (08 U6).

### 4.5 Network panel (right)

A small top-down graph: GCS, UAVs, links coloured by delivery ratio, hop counts, queue of data
waiting to be delivered, cut links and interference zones. Feasibility line in neutral words:
"fleet 14 at `R_COMM` 100: whole area held connected" or "at `R_COMM` 50: 52 % of the area held
connected, the rest searched by store-and-forward" `[S32]`. Reworded as above (07 D165, `cdawn/server/app.py::feasibility_line`). **Have** in the 3D view and a text
panel; **add** the 2D graph and the reworded feasibility line.

### 4.6 Swarm list (right)

Per UAV: name, role (line / link / spare / returning / charging), hops to GCS, height, **battery
time left in minutes** and sortie time so far, task, a Switch off button. **Have** except sortie
time and the row button.
Names read `UAV-N` in both simulators (the twin's `uav_N`, `uavsim`'s `ardupilot_iris_gimbal_N`); the full
simulator name is in the row's tooltip and the selected-aircraft name's, to match the organisers' logs. On the map and
in the 3D view a drone at rest on the ground (on its pad or landed out) carries no badge unless selected or hovered
(07 change log 2026-11-26).

### 4.7 Timeline and log (bottom)

Mission clock with markers for site reports, disturbances, hand-overs and landings; drag to replay
from the run's own log (08 U2). Log with the existing filters. **Have** the log; **add** the timeline.
**07 D219:** the right-hand tabs are Log (first, open by default), Reports, Network, Sitrep. The log keeps the run's last
80 lines across a page reload, names the line's reactions (a turn handed over, a bridge ordered and launched, a step
skipped, the sweep turning or not for an emergency, a re-plan after an `R_COMM`, `R_SAFE` or `T_MAX_BATTERY` change)
and writes the operator's actions in words; the Network tab's "Recent hand-overs" lists those re-tasking lines in both
consoles; the sitrep counts link and search slots held on the conveyor line.

### 4.8 Top bar

World, seed, fleet size, code version and parameter source (provenance) · Launch / Pause · speed ·
clock and time left · **New run** (world, seed, fleet, `R_COMM`, `R_SAFE`, `T_MAX_BATTERY`,
disturbance script; fleet blank = Auto, the scored world only, disabled in `uavsim`, where the runner starts a run: 07 D190) · backend badge (**TWIN** or **UAVSIM**, built: 07 D167) · the evaluator-truth toggle, labelled
"Evaluator view: shows sites the swarm has not found (never sent to the autonomy)". **Have** most;
**add** provenance, backend badge, script field.

## 5. Build order (W7)

Stop wherever time runs out; each line is useful alone.

1. Default world is the organisers'; neutral feasibility wording; per-row **Switch off** (§3, §4.5, §4.6).
2. Event banner and recovery timer (§4.3).
3. Compliance lights (§4.2).
4. Scorecard grouped by criterion with the missing fields (§4.1).
5. Bit-error number box, presets and loss read-out; packet-loss slider; cut a link (§3).
6. Reports panel with image and latency (§4.4).
7. Load disturbance script; download logs; End mission; Recall (§3).
8. 2D network graph (§4.5); timeline with replay (§4.7).
9. Works on the `uavsim` backend (10 §4) — needed for the finale. **Built, twin gate passed** (B06 step 2, 07 D167: the server tails the runner's log and posts to its panel port; twin-only controls say so); proof flight in `uavsim` booked with B05.

## 6. What not to build

More camera shots, more terrain or lighting detail, a minimap separate from the network graph,
themes, a landing page, anything that needs an internet connection at run time (the evaluation
machine may be offline, 07 D6).

## 7. The 3D view's look in `uavsim` mode, and how to get the old one back (07 D267)

Since 2026-12-01 the 3D view in `uavsim` mode is drawn as the organisers' 1 km world (**built**): commit `fd5bf72`, which
holds nothing else. 07 D271 (2 Dec, `64674b5` and `9a820cc`, which hold nothing else) is the newest: a day horizon, the view from the
GCS side, refit on resize, and bright links only for flying drones. 07 D269 before it replaced the light grey sky with a dark backdrop and drew the relay line bolder: the
commit "feat: dark backdrop ...", which holds nothing else either (the tubes, the filled footprints and the aircraft size
are in the twin's view too). To get a look before them back, revert the newer commit first:

```bash
git revert --no-edit 9a820cc 64674b5         # D269's dark backdrop again, and lines to the parked drones
git log --oneline --grep "dark backdrop"     # its id
git revert --no-edit <that id>               # D267's grey sky again; hard-reload the page (Cmd+Shift+R)
git revert --no-edit fd5bf72                 # only after the line above: the look before D267
```

- To bring the new look back later: `git revert --no-edit <the revert commit>`.
- To only look at the old one, changing nothing: `git worktree add --detach ../cdawn_oldlook 8cb595c`, start the console
  there on a spare port, and afterwards `git worktree remove ../cdawn_oldlook`. `8cb595c` also has the two bugs below.
- Do **not** revert `fe19520`: it is two bug fixes, not the look (the fleet vanishing for a moment at each change of state,
  a run read as over too early, and "0 of n reports inside 10 s", 07 D268). The same goes for D269's "fix:" commit.
- Do not revert the merge commit: it would take the bug fixes out too.
