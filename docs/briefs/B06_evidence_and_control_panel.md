# B06 · The control panel on both simulators, the baseline, the final batch and the report assets

Status: **open, ready for a worker** · rewritten 2026-11-19 by the reviewer after B04's review (07 D162; the sketch of
2026-11-16 is in git history, `9899f68:docs/briefs/B06_evidence_and_control_panel.md`) · plan steps **W7.1–W7.5,
W4.7, W6.2, W5.3, W6.3, W6.4** in [05](../05_PLAN.md) and console ideas **U13–U16** in [08 §4](../08_BACKLOG.md) ·
machine: **the Mac or the Windows machine** (one check rides on a B05 flight on the simulator machine) · runs **now, in
parallel with B05**: do not wait for it · console working from the Docker image by Wed 2026-11-25, console code frozen
Fri 2026-11-27, final batch started Wed 2026-11-25 (05 §2).

Read first: `CLAUDE.md` (§3, §8), `docs/STATUS.md`, [11](../11_CONTROL_PANEL.md) (the panel spec), 08 §4 rows U13–U17
and the note under them, B04's `## Review` ([B04](B04_communication_under_disturbance.md)), B05's "Files this brief
owns" and its step 1 (`inject.py`) ([B05](B05_conveyor_on_the_real_fleet.md)), then this file.

## Why

The organisers asked for one control panel where an evaluator switches off any drone, moves a bit-error slider from 0
to 1 and changes parameters mid-run `[S25][S57]`. The finale is scored in **their** simulator, and the demo video
(recorded by Sun 2026-11-29) shows our panel. Today the panel drives the twin only and is the 2026-11-15 console:
**none of 11 §5 is built** (no commit to `web/` or `cdawn/server/` since `a3cb069`). The user wants U13–U16 in the
hand-in (08 §4, 2026-11-19), so the 00 §6 freeze on console looks is lifted for those four only.

The report also needs a comparison the jury can check: our conveyor against a fixed-role baseline on the same seeds
(the comparison that carried Stage 1 `[S50]`), a fleet curve `[S34]`, and every table rebuilt by one script.

## What is already there (built)

- Console: `web/app.js` (652 lines), `cdawn/server/app.py` (`Controller.command` takes `{"cmd": ...}`: `fail_uav`,
  `fail_role`, `radio`, `battery_fault`, `restore`, `gcs_outage`, `interference`, `set_param`, `emergency`, `add_uav`,
  …), `scripts/run.sh console` serves it from the twin image on port 8765.
- `uavsim` side (B05, 07 D156): the runner takes the **same panel messages** on `--panel-port N` (`POST /command`,
  bound to 127.0.0.1) or from a schedule file, through `cdawn/backends/uavsim/inject.py`. It logs `state` (per drone:
  position, state, phase, battery, task, hops, radio) and `topology` events to its JSONL (`runner.py::_log_state`).
- Search modes: `policy.mode` is `frontier` (default, the 2026-11-14 design) or `conveyor` (`cdawn/autonomy/gcs.py`).
  No `baseline_fixed`, no packet-loss fraction, no link cut exist.
- Batch harness `cdawn/eval/batch.py`, metrics `cdawn/eval/metrics.py`, `tools/compare_batches.py`.

## Files

**Yours:** `web/`, `cdawn/server/`, new files in `tools/` (not `tools/uavsim_*`), `tests/test_server*.py`,
`tests/test_web*.py`, `docs/11`, `eval_results/b06_<yyyymmdd>/`, `eval_results/w5_fleet_<yyyymmdd>/`,
`eval_results/final_<yyyymmdd>/`.

**B05's until the autonomy freezes on Wed 2026-11-25** (07 D160): `cdawn/autonomy/`, `cdawn/comms/`, `cdawn/twin/`,
`cdawn/models/`, `cdawn/eval/`, `scenarios/eval_profiles.yaml` and the scenario's `policy` block, with their tests; and
for good `cdawn/backends/uavsim/`, `tools/uavsim_*`, `scripts/`. You need four changes there (steps 3, 4 and 7 below).
For each one: write the request and the exact diff you want in your Progress, the user relays it to B05, and you edit
only after B05's Progress says yes (or B05 makes the change). **Never edit them otherwise**, and never touch the
`cdawn_b05` worktree.

**Work in your own worktree** (B05 and other sessions fly batches on this Mac, and each flight imports `cdawn` from its
folder when it starts): `git worktree add ../cdawn_b06 -b b06 origin/main`, symlink `.venv` into it, rebase on
`origin/main` before each push, push to `main` by fast-forward. Batch scripts activate the venv themselves and take a
**relative** `--out`.

## Task

Steps 1–6 are console work in this order; each one stands alone, stop where the day ends. Steps 7–10 are the evidence.
You may interleave them (step 8 needs a free CPU; step 9 starts on Wed 2026-11-25 whatever else is open).

1. **W7.1.** The default world is the organisers' (`scenarios/uavsim_forest_500.yaml`); neutral feasibility wording
   (11 §4.5); a **Switch off** button on every swarm row, renamed from "Fail UAV" (11 §3).
   *Gate:* a fresh `scripts/run.sh console` opens on that world; one click on any row writes one `disturbance` event to
   the run's log.
2. **U13 + U14, one console for both simulators.** **No runner change is needed for this** (the user, 2026-11-19): in
   `uavsim` mode the console server **tails the runner's live `events.jsonl`** (its `state` and `topology` records, and
   the GCS's own events: `gcs_report`, `gcs_image_complete`, `plan_status`, `drone_lost_detected`, `role_change`,
   `emergency_task`, `disturbance`, …) and **sends panel commands to its `--panel-port`** (`POST /command`,
   `inject.py`), so the same 3D view and panel work on both. With no runner answering, it starts the twin; a **TWIN /
   UAVSIM** badge is always on screen (11 §4.8). Watching from the Mac goes over an SSH tunnel; the runner's port stays
   bound to 127.0.0.1. Compute nothing the log does not hold: a panel field with no logged source shows "not logged in
   `uavsim`".
   **What the log lacks** (checked on `9899f68` against `cdawn/server/app.py::state_payload` / `slow_payload` and
   `runner.py::_log_state`). Positions, state, phase, battery, task, radio, connected, hops, `R_COMM`, BER and the
   number found are there. Missing, and asked of B05 as **one logging-only change** to `_log_state` (no behaviour
   change, so it may land before the frozen commit, about Wed 2026-11-25; ask by Sat 2026-11-21 so the proof flight
   carries it):
   - (a) `topology.links`: every edge as `[a, b, delivery ratio, on_route]` (who hears whom; the twin's `links`). Needed
     by the map's links, the hop light (W7.3) and cut a link (W7.5);
   - (b) `topology.network`: `net.summary()` live (per traffic class: originated, delivered, dropped, delivery ratio,
     latency p50 / p95), today logged only at `mission_end`. Needed by the scorecard's Communication block (W7.4);
   - (c) `topology.queued`: the store-and-forward count (`net.queued_count(...)`, as the twin's `slow_payload`);
   - (d) `topology.params`: `live.snapshot()` (`R_SAFE`, `T_MAX_BATTERY` in force, not only `R_COMM` and BER) and
     `gcs_up`. Needed by the lights and the parameter sliders' "value in force";
   - (e) `state.drones[n].slot`: `slot_of(n)` (phase, slot, link or search) for the role column (11 §4.6);
   - (f) `topology.feasibility`: `gcs.feasibility(fleet)`, for the feasibility line (11 §4.5);
   - (g) optional, `state.drones[n].yaw` from attitude (otherwise the heading is taken from successive positions).
   Write the request with the exact fields in your Progress; the user relays it. If it has not landed by the proof
   flight, the flight proves what is logged and the rest is checked on the fake runner.
   *Gate, twin:* a test with a fake runner (B05's fake fleet, `tests/test_uavsim_inject*.py`, shows the pattern) that
   writes an `events.jsonl`: the console shows every drone the fake logs, and a Switch off from the panel arrives at the
   fake's `/command`.
   *Gate, `uavsim`:* **one proof flight, booked with B05 for Mon–Tue 2026-11-23/24, before its hand-in flights** (ask
   through the user now; B05 starts it with `--panel-port`; flights are one at a time, 07 D151): the console shows every
   airborne drone within 2 s wall-clock of the runner logging it, and one panel command that the flight's plan in B05's
   Progress names (for example radio off for one drone) appears in the runner's log as applied. No other command is
   sent into a B05 flight. Save a screenshot and the lag numbers to `eval_results/b06_<date>/u13/`.
3. **W7.2 event banner and recovery timer** (11 §4.3, 08 U7). *Gate:* switch a drone off in the twin: a banner names
   it, then "recovered in N s", where N is the number `cdawn/eval/metrics.py` gives for the same run's log (equal, not
   recomputed differently). If the metric is missing from `metrics.py`, that is a request to B05.
4. **W7.3 compliance lights** (11 §4.2): every hop ≤ `R_COMM`, separation ≥ `R_SAFE`, longest sortie ≤
   `T_MAX_BATTERY`, inside the geofence, last report inside 10 s, each with its live number. *Gate:* all five stay
   green for a whole undisturbed twin run, and each turns red in a run built to break it (a test may drive the server
   with a crafted log; never break a hard constraint in the autonomy to show it). Each number equals the one
   `cdawn/eval/metrics.py` gives for the same twin log (separation, geofence, longest sortie, reports inside 10 s).
   In `uavsim` mode the lights read the runner's log only and are labelled as our telemetry; the judges' numbers come
   from the pose log afterwards (`tools/uavsim_bag_check.py`).
5. **U15 their trees with their look, U16 their Iris.** The user wants their look, not only their positions (07 D163).
   - **Positions:** in `uavsim` mode, the 726 trees of their fixed `worlds/fragments/roi_forest.yaml` (`generator_seed`
     20251007), read from their install at start-up and sent in `init`. The twin keeps its own forest and positions,
     but may draw them with the same meshes.
   - **Meshes:** their world loads two Open Robotics models from Gazebo Fuel (URIs in
     `../upstream/uavsim/worlds/fragments/roi_forest.sdf`): `oak tree` version 7 (`meshes/oak_tree.dae`, submeshes
     `Bark` and `Branch`) and `pine tree` version 6 (`meshes/pine_tree.dae`), with their bark and branch textures.
     Fetch each model **once**, from Fuel or from the Fuel cache inside the organisers' container on the simulator
     machine, at exactly those versions. Read each model's licence on its Fuel page or in its `model.config`, and
     write it in your Progress **before** you commit any file of it. Commit them only if the licence allows
     redistribution in a public repository. Keep the licence and attribution beside the files (`web/vendor/<model>/`),
     and list them in the report's notices. If a licence does not allow it, fall back to our own tree mesh at their
     positions, and say so.
   - **Converted for the browser:** turn the meshes into glTF (or keep `.dae` if the loader is fast enough). Draw each
     species as an instanced mesh, with a lighter version beyond a distance you choose: either a decimated mesh or a
     billboard. Everything is served from the image, offline. Nothing is fetched at run time.
   - **Iris (U16):** their Iris model from `../upstream/uavsim/models/` for the drones in both modes. Keep its
     LGPL-3.0 notices (`NOTICE.md`, `model.config`) beside it, in the same instanced, offline way.
   - **Display only:** nothing of this reaches `cdawn/autonomy` (03 S17). Add a test that `cdawn/autonomy` imports
     nothing from `cdawn/server` and reads no tree or mesh file.
   *Gate:* the view's tree count, species and positions equal the organisers' file. The licence of every committed
   asset is recorded with its source URL and version. With 726 trees and 24 drones, the median frame time is at most
   33 ms (30 fps) on the Mac in the Docker-served console, measured over 60 s of the default camera orbit and saved to
   `eval_results/b06_<date>/u15/`. If the full meshes miss that, keep the lighter version for more of the distance,
   not fewer trees.
6. **W7.4 scorecard, W7.5 + W4.7 disturbances.** Scorecard grouped by the five measurable criteria in the organisers'
   names (11 §4.1); judge-side rows labelled as such. Bit-error number box, presets 0, 1e-5, 1e-4, 1e-3, 1e-2, 1 and
   the resulting loss read-out; a **packet-loss** slider and **cut a link** (W4.7, cut from B04 to you, 07 D158: these
   need a per-link loss fraction and cut in `cdawn/comms/`, a request to B05, and profiles `loss_20`, `link_cut` in
   `eval_profiles.yaml`). *Gate:* every field of 11 §4.1 shows a logged value; each disturbance control is logged as a
   `disturbance` and changes delivery within one planning cycle; `loss_20` and `link_cut` run in the batch. If B05
   cannot take the comms change by Tue 2026-11-24, cut W4.7 and say so for Known Limitations.

   **After each console step:** check it in a browser from the Docker image (`scripts/run.sh console`), not only from
   source, with no internet connection.

7. **W6.2 fixed-role baseline** (`policy.mode: baseline_fixed`): lawnmower lanes split between fixed searchers, a fixed
   relay chain, no reassignment, no rotation beyond flying home when the battery says so; the same layers, apron and
   safety layer as the conveyor, so the comparison is about the idea. A new module plus one branch where `gcs.py`
   reads `policy.mode`: a request to B05, landed by **Tue 2026-11-24**. *Gate:* the conveyor's check set gives
   identical `runs.jsonl` metrics before and after the change (the mode switch changes nothing else); 10 baseline
   flights with 0 hard-constraint events. **Fallback** if it does not land by then: compare against `policy.mode:
   frontier`, the existing mode, and call it "our earlier frontier design", never a fixed-role baseline.
8. **W5.3 fleet curve.** Conveyor, `R_COMM` 50, 75, 100, profiles `baseline` and `fail1`, 5 seeds; finds, appearance →
   detection, connectivity, reports inside 10 s, score per drone; mark the fleet the analyser chooses. Start with three
   sizes per range (the analyser's fleet and ±4, 00 §8 row 14) and widen to 6–24 in steps of 2 only with CPU to spare.
   Fly it **only when no other session's batch is running on that machine** (`pgrep -f fly.py` empty), or on the
   frozen commit beside step 9. Into `eval_results/w5_fleet_<date>/` with the commit named.
9. **Provenance, freeze, W6.3 final batch.** Before any log leaves the machine, the run record names `params.yaml` by
   file name and SHA-256, not its absolute path (R01; `cdawn/eval/recorder.py`, a request to B05 before the freeze,
   yours after it). On Wed 2026-11-25, on the frozen autonomy commit: 20 seeds × every profile in
   `eval_profiles.yaml` × `R_COMM` 50 and 100, conveyor and baseline (or fallback), the same seeds, into
   `eval_results/final_<date>/`, started in the background the moment the commit is frozen. If it cannot finish by Fri
   2026-11-27, 10 seeds (05 §2).
10. **W6.4 `tools/make_report_assets.py`**, written while step 9 runs: every table and figure of the report rebuilt from
    `eval_results/` by one command: the twin-against-`uavsim` calibration table (B02), the bit-error curve (B04), B05's
    `uavsim` flights, the fleet curve, ours against the baseline with mean ± std and N, the hard-constraint counts.
    *Gate:* run from a clean clone, it rebuilds them all and lists what it wrote.

## Gates for the whole brief

The step gates above, and: a difference inside the run-to-run spread is written "not distinguishable" (02 §5); every
missed target of 00 §2 is listed for Known Limitations; the final batch has zero hard-constraint events, or each one is
traced and either fixed (new freeze, new batch) or stated; the console runs from the Docker image offline.

## Rules for this brief

- The panel shows logged values only. Nothing on it is computed from simulator truth the autonomy could not know,
  except judge-side rows, labelled as such (11 §1). The autonomy never imports `cdawn.server`, `cdawn.twin` or the
  organisers' world files.
- We command our own aircraft only and never touch the organisers' world or files (03 S17); their files are read, not
  copied into the repository except the Iris model with its notices.
- Not built: 11 §5 items 6–8 (W7.6–W7.8), policy tuning W6.5, the cinematic mode, anything else in 08 §4 beyond
  U13–U16. The 1 km world gets one short scalability table from the existing batches, no new 1 km runs.
- Shared checkout rules (CLAUDE.md, the `cdawn` memory of this project): `git fetch` and rebase before every commit;
  take the next free `D#` in 07 at that moment; stage by path, and before staging a shared doc check every hunk is
  yours; before every push, `git log origin/main..HEAD` holds only your commits, otherwise ask the user.
- Record as you go: a 07 `D#` for every choice made alone, 05 marks ◐ (never ☑), 06 §D, `docs/STATUS.md`.

**You decide alone:** the server's design for the `uavsim` source, the look of each panel element inside 11, the
batch layout, the asset script's structure. **Never:** edit B05's files without its yes; weaken a gate, test or audit;
mark ☑. **Attempts:** a gate that fails twice with different fixes → `cdawn-ideate`, then at most two more attempts,
then write it down as a miss and go on. **If behind**, cut in 00 §8 row 14's order, then step 6's W4.7, then U15's meshes (keep their positions on our own tree), then U16, then
U15; never steps 1–4, 9 or 10.

## Report back

`## Result`: the console checklist against 11 §5 and U13–U16, each with its gate's evidence path and whether it was
checked from the Docker image and on `uavsim`; the requests made to B05 and their answers; the baseline comparison
table (or the fallback, labelled); the fleet curve and the fleet the analyser chose; the final-batch summary with its
commit; the asset script's output list; what you could not verify. Status **done, awaiting review**.

## Progress

Worker session 1, 2026-11-19, worktree `../cdawn_b06` (branch `b06`), macOS arm64, `.venv`.

**Added by the user (2026-11-19), done with step 6:** audit every button, label and text on the console against 11 and
the conveyor; remove or move under "More" anything that no longer applies (frontier-era wording, controls that do
nothing on the conveyor); use the organisers' metric names; every remaining button works on both simulators or says it
is twin-only.

**Step 1 (W7.1): gate passes, from the Docker image** (07 D165). The console opens on `uavsim_forest_500`
(`$CDAWN_SCENARIO`, default in `cdawn/server/app.py`) and flies the hand-in design: the scenario's new
`console.policy_mode: conveyor` (read by the server only), and a blank fleet is the analyser's `fleet_needed` +
`console.spares` (1, as 07 D144): 20 drones at the default `R_COMM` 50, 19 at 75 and 100. A fleet too small for the
line is refused with a sentence ("fleet 8 cannot fly the conveyor line at R_COMM 50 m: it needs 19") and the run carries
on; a run may name its mode (`policy_mode` in `reset`). The feasibility line is neutral and built from the analyser's
numbers (`feasibility_line`): "fleet 20 at R_COMM 50 m: 87% of the area held connected, the rest searched by
store-and-forward"; the situation report no longer says "infeasible". "Fail UAV" / "Fail" / "Fail relay" / "Fail scout"
are now "Switch off" (selected card and every swarm row, always visible, hidden once the drone is off) and "Switch off a
link relay" / "Switch off a line UAV". A second Switch off of the same drone is refused, so one click is one
`disturbance`. Evidence `eval_results/b06_20261119/w71/`: image `cdawn:b06` built from this tree, `scripts/run.sh
console`, one click on UAV-0's row at T+00:50 → exactly one `disturbance` (`uav_failure`, `switch_off`, link slot 1) in
the run's `events.jsonl` (`disturbance_events.txt`, screenshot); every request the page made went to 127.0.0.1 (no
external fetch; the Mac itself was online, so "offline" is shown by the request list, not by a cut network). Tests
`tests/test_server_panel.py` (7). `verify_all`: `w71/verify_all.txt`.

**Request to B05 (for the user to relay), logging only, no behaviour change, wanted by Sat 2026-11-21 so the proof
flight carries it.** In `cdawn/backends/uavsim/runner.py::_log_state`, add these fields (names as the twin's console
payload, so one console reads both):

```diff
                          "connected": self.net.connected(n), "hops": self.net.hops.get(n),
-                         "armed": L.tel.armed, "mode": L.tel.mode, "radio": n not in self.radio_off}
+                         "armed": L.tel.armed, "mode": L.tel.mode, "radio": n not in self.radio_off,
+                         "slot": self.slot_of(n),                                            # (e)
+                         "yaw": None if L.tel.pos is None or L.attitude_at(t) is None
+                                else round(L.attitude_at(t).yaw, 3)}                         # (g) optional, ENU rad
...
         airborne = [n for n, p in self.pilots.items() if p.airborne]
+        links, seen = [], set()                                                              # (a) the twin's `links`
+        for (a, b), e in self.net.edges.items():
+            if (b, a) in seen:
+                continue
+            seen.add((a, b))
+            links.append([a, b, round(1.0 - self.linkm.per(e.ber, 256), 3),
+                          self.net.parent.get(a) == b or self.net.parent.get(b) == a])
         self.rec.event({"t": t, "ev": "topology", "airborne": airborne,
                         "connected": [n for n in airborne if self.net.connected(n) and n not in self.radio_off],
                         "radio_off": sorted(self.radio_off),
                         "edges": len(self.net.edges) // 2, "r_comm": self.live.r_comm_m, "ber": self.live.ber,
-                        "found": len(self.gcs.found)})
+                        "found": len(self.gcs.found),
+                        "links": links,                                                      # (a)
+                        "network": self.net.summary(),                                       # (b)
+                        "queued": self.net.queued_count(("report", "image", "coverage", "candidate", "canopy")),  # (c)
+                        "params": self.live.snapshot()})                                     # (d)
```

and (f) one `{"t", "ev": "feasibility", **self.gcs.feasibility(len(self.m.vehicles))}` event after `connect()` and
after each applied `set_param` (`inject.py`), not every second (`formation.design` runs inside it). `gcs_up` (d) is not
asked: the runner has no GCS outage, so the panel marks that control twin-only. (h) optional: `state` and `topology`
are written every `mission.telemetry_log_period_s` = 1 **simulation** s, which is about 7 wall s at `uavsim`'s
real-time factor 0.138 with 18 airborne (`eval_results/uavsim_scale_20261116/`); a `uavsim:` value such as
`state_log_period_s: 0.25` would make the view move smoothly (log about 4× larger). Without it the console interpolates
between records. **Answer from B05:** landed in `7c9d580` (07 D166), (a)–(g) with `feasibility` and `gcs_up` inside
every `topology` record (recomputed only when the line changes); (h) not taken. The console reads them as landed.

**Proof flight (step 2's `uavsim` gate), to book with B05 for Mon–Tue 2026-11-23/24, before its hand-in flights:** B05
starts its flight as usual with `--panel-port 8780` (any free port). Nothing is installed in the organisers' container
(it has Python 3.10 and no FastAPI or uvicorn): the console runs from **our image** beside it, on the host network as
their container is (`start_container.sh`: `--network host`, docs/10 §2), with the flight's `--out` folder mounted
read-only:

```bash
docker run -d --rm --name cdawn_console --network host -e CDAWN_HOST=127.0.0.1 -e CDAWN_PORT=8765 \
  -v <host path of the flight's --out>:/uavsim_run:ro -e CDAWN_UAVSIM_RUN=/uavsim_run -e CDAWN_UAVSIM_PANEL=8780 \
  -e CDAWN_LAG_LOG=/tmp/lag.jsonl cdawn console
```

The Mac watches through `ssh -L 8765:127.0.0.1:8765`; the console stays bound to 127.0.0.1. One panel command, the one
B05's flight plan names (for example radio off for one drone at a mission time B05 picks), sent from the console;
nothing else. Afterwards `docker cp cdawn_console:/tmp/lag.jsonl` and `lag_probe.py` give the lag numbers. The image
must be built for linux/amd64 on that machine from the commit B05 flies. **Answer from B05:** booked for Mon–Tue
2026-11-23/24 on the latest `main` (B05 Progress, flight plan). **The one command B06 names:** `radio` off (`{"cmd":
"radio", "name": <drone>, "on": false}`) for one drone in a **search** slot (not a link slot, so the chain is not cut),
on station after mission time 900 s, picked from the console's swarm list; it stays off for the rest of the flight. No
other command is sent.

**Step 2 (U13 + U14): twin gate passes, from source and from the Docker image; the `uavsim` gate waits for the proof
flight** (07 D167). `cdawn/server/uavsim_source.py`: with `CDAWN_UAVSIM_RUN` (the runner's `--out`) and
`CDAWN_UAVSIM_PANEL` (its `--panel-port`) set and that port answering, the console reads the runner's `events.jsonl`
every 0.1 s and rebuilds the twin's payload from logged fields only; otherwise it starts the twin (U14). A TWIN /
UAVSIM badge is always on screen. Panel commands the runner takes (`fail_uav`, `radio`, `set_param`, `emergency`, and
`fail_role`, which the console resolves from the logged roles to a `fail_uav`) are posted to its `/command`; every
other control is drawn disabled with "Twin only: the uavsim runner does not take ...". Fields with no logged source
show "not logged in uavsim" (since B05's logging landed, 07 D166, that is only what the runner still does not log:
the GCS's belief map, planned paths, candidates); the closest
pair is labelled "our telemetry · judged from the pose log afterwards"; belief map, slots, paths, candidates and the
judge view are absent in `uavsim` mode. The static world (terrain, trees, camera) is the twin's mirror of the
organisers' world with the runner's logged fleet, pads and parameters laid over, built once outside the reader's lock
(a browser connecting had stalled the reader 2–4 s; found by the lag probe, fixed). Evidence
`eval_results/b06_20261119/u13/` (B05's fake fleet, real runner and `inject.py`): 24 tests; from source a row Switch
off of `d0` applied by the runner; runner write → delivered ≤ 0.56 s over 90 s (median 0.16 s) with a second client
joining; from the image (fake runner and console in one container) "Switch off a link relay" applied to `d0`, lag ≤
0.51 s (median 0.15 s). Not checkable on this Mac: the host-network arrangement of the proof flight (Docker Desktop
cannot reach the Mac's loopback); it runs on Linux.

**Step 3 (W7.2): gate passes, twin and from the Docker image** (07 D168). A banner over the map names the latest logged
`disturbance` ("UAV-13 switched off (link slot) at T+11:41"), runs a timer and gives `metrics.py`'s recovery: the
server sends `LiveMetrics.conveyor_losses()` (07 D121; the old planner's `recoveries` in frontier mode) as computed, the
browser only words it. The row of the affected drone pulses (a pulse on the 3D aircraft or link is not built). Both
backends: the `uavsim` source feeds the same `LiveMetrics` from the runner's log. `eval_results/b06_20261119/w72/`:
`banner_gate.py` on two twin flights (seed 3, fleet 20, `R_COMM` 50, switch-off at 700 s): link slot `uav_13`
**recovered in 625.2 s**, search slot `uav_4` **never**; in both the banner's figure at the end equals
`metrics.from_logs` on the run's `events.jsonl`. Found on the way and decided alone (D168): live, D121 returns 0 until a
period-long window since the loss has had an empty slot (for the search loss until about 1020 s), so a 0 reads "no slot
empty since the loss, so far" until the line ends; a positive figure reads "recovered in N s", provisional until the
line ends. From the image: the same case, banner "recovered in 625.2 s" (`docker_banner_recovered.jpg`).

**Step 4 (W7.3): gate passes in the twin; `uavsim` side built, not flown** (07 D169). Five lights under the map
(`cdawn/server/compliance.py`), each with its live number: every hop ≤ `R_COMM`, separation ≥ `R_SAFE`, longest
sortie ≤ `T_MAX_BATTERY`, inside the geofence, last report inside 10 s. Twin: `LiveMetrics`' own counters (a sortie
still flying counts with its time so far); `uavsim`: the runner's log, labelled "our telemetry". `lights_gate.py`:
two whole undisturbed twin runs (seed 3; fleet 20 at `R_COMM` 50, fleet 19 at 100), lights sampled every 30 s, **no red
sample**, and at the end closest pair 25.0 m, 0 separation violations, 0 fence exits, longest sortie 1174.6 s, 10 of
10 reports inside 10 s, **each equal to metrics.py** on the run's logs. Red: a hand-written runner log that breaks each
rule (150 m hop at 100, 10 m pair, 690 s sortie on 600 s, a drone outside the fence, an image 12 s late) turns each
light red, and the same log within the rules keeps all green (`tests/test_server_uavsim.py`). Found on the way: the
first runs had one red hop sample each (50.14 m at 50, 100.11 m at 100), the light measuring radio links between
positions sampled after the drones moved; the twin now uses the radio's own link distance, and B05 is asked for it
(below). From the Docker image: all five green with live numbers; at an 800 px window they stacked over the camera
bar, so they moved up and shorten their labels below 1100 px. `eval_results/b06_20261119/w73/`.

**Step 5 (U15 + U16): built; the frame-time gate is owed** (07 D170). Licences read before any commit: Fuel "Oak tree"
v7 and "Pine Tree" v6, **CC0 1.0** (their Fuel pages, https://fuel.gazebosim.org/1.0/openrobotics/models/oak%20tree/7
and .../pine%20tree/6), redistributable; their Iris, **LGPL-3.0** (their `LICENSE`, `NOTICE.md`), kept beside it.
Downloaded once with the user's yes in chat (589 364 B and 877 470 B, SHA-256 in each `SOURCE.md`).
`tools/console_assets.py` converts the meshes into `web/vendor/fuel/*/mesh.json` (oak 948 triangles, 6.5 m tall, 5 m
crown; pine 676, 5.1 m, 1.6 m) and `web/vendor/iris/mesh.json` (body reduced from 261 030 to 10 759 triangles). In
`uavsim` mode the console draws **their 726 trees from their `roi_forest.sdf`, each checked against
`roi_forest.yaml`**: 436 oak, 290 pine, every position within the yaml's 5 mm rounding, generator seed 20251007. The
twin keeps its own trees, drawn with the same meshes scaled to each. Near tiles draw the meshes instanced, far tiles a
billboard rendered from the mesh at load; everything is served from the image. Their Iris flies for every drone in both
modes (role colour on a small plate on top). Tests `tests/test_server_forest.py` (counts and positions against their
files, licences beside every asset, no e-mail address, the autonomy reaches neither the console nor a mesh). Checked
from source in both modes and from the Docker image (twin, fleet 24, `eval_results/b06_20261119/u15/`). **Not met
yet:** the median frame time over 60 s of the orbit camera with 726 trees and 24 drones came out 33.3 ms with every
frame at 33.3 ms: the app's browser pane was hidden and capped the page at 30 Hz, so this is the cap, not the scene. To
re-measure with the pane shown. The brief's "keep `model.config` beside it" is followed with the authors' e-mail
addresses removed (CLAUDE.md §3.9), the upstream file named.

**U18, the user's request (2026-11-19): their whole look** (08 U18): their grass ground, the 100 boundary posts, the
origin axes, their GCS site, and their site objects drawn where our swarm reports a site (never from the truth; in
judge view in the twin only, labelled). After step 5, before step 6's build, about half a day. Step 6's request to B05
(packet loss, link cut) goes out first, because it must land by Tue 2026-11-24.

**U18 (the user's request): built** (07 D172), except their GCS shelter, mast and windsock. Their 1 156 grass tiles
(their texture served from their checkout, never committed: it has no licence of its own), the 100 boundary posts,
the origin post and axes, and their five site objects as shapes per type from their template, all read from their
checkout at start-up for a world whose extent is theirs, in both backends. A site object appears where **our** swarm
reported a site (3 m behind the plate, heading 0), never from the truth. Seen in the browser: a tent, a signal fire
and two crates at a twin run's four reports (`eval_results/b06_20261119/u18/`).

**The console's pace (07 D171), found from the user's report that the view moved and paused:** the summary sent each
second ran the conveyor analyser twice (3.1 s on the loaded Mac) under the lock the twin's thread needs. It now reuses
the line the GCS flies: 1.4 ms, same text; at ×40 the longest pause between twin updates is 0.27 s.

**Panel redesign and the console audit (the user's two requests, 07 D173).** Rebuilt to 11 §2's layout with one design
system: control on the left, the 3D view with the lights strip in the centre, swarm and tabs (Network, Reports, Log,
Sitrep) on the right, and the **scorecard by the organisers' five criteria** along the bottom (W7.4). The audit, item by
item: removed the floating operator panel and "SYSTEM" bar; removed the old planner's rows "relays flying / needed,
elastic spine", "tether band", "canopy measured" and the measured-canopy and relay-slot layers (nothing in the
conveyor fills them) and the data-mule legend entry; the mission card's numbers moved to the scorecard and its
feasibility line to Network; "+ UAV", "Add UAV" and "Wind gust" moved under "More" (a spare launched by hand gets no
conveyor turn; the wind is a twin effect); roles named as the conveyor's (link relay, line search); search coverage off
by default; every control the `uavsim` runner does not take stays disabled with "Twin only". Built with it: the
bit-error **number box, presets 0, 1e-5, 1e-4, 1e-3, 1e-2, 1 (`console.ber_presets`) and the loss per attempt** for a
report packet and an image chunk from `LinkModel.per` (W7.5 part); a Reports tab (11 §4.4 without the image). Checked
in the browser at 1440 × 900 (`eval_results/b06_20261119/ui/`). Still owed in step 6: packet loss and cut a link (B05's
answer), the frame-time gate with the pane shown, and this layout in `uavsim` mode and from the image.

**Colour rule (07 D174), the user's question whether the panel is too colourful:** orange only for the primary action
and what is selected, green / amber / red only for a status, two role hues, healthy links near-white, their grass
graded darker. Display only. Checked from source at 1600 × 960 (`eval_results/b06_20261119/ui/colour_fix_*`); the
`uavsim` mode and the image are owed with the rest of the layout's checks.

**Text and buttons pass (07 D176), the user's audit request:** duplicate buttons and the bit-error slider removed,
names as the swarm list's roles, no internal names on screen, the "Search slots held" count fixed (it counted drones
flying to or from a slot), the two latencies named apart, and the selected aircraft's sortie against `T_MAX_BATTERY`
and its slot (the server now sends `slot` and `sortie_s` in both modes). Checked from source at 1440 × 900
(`eval_results/b06_20261119/ui/text_pass_*`).

**3D | Map (07 D177), the user's question about a 2D view:** a toggle in the view (key M), not a second view: a flat
north-up map of the same state with the chain, routes, slots, sites and the selected drone's `R_COMM` / `R_SAFE`
circles; drag, zoom, click to select or place. Labels in both views are placed most important first and never
overlap. Checked from source in the twin and in `uavsim` mode on the fake fleet (`eval_results/b06_20261119/ui/map_*`).
Step 5's full `verify_all` on `be32b9a` passed (453 tests, `u15/verify_all.txt`); its worktree is removed.

**Second request to B05 (for the user to relay), logging only, one field:** in `runner.py::_console_fields`, add the
distance the radio measured as a fifth entry of each link, as the twin's console now reads it (`Edge.d`):

```diff
-            links.append([a, b, round(1.0 - self.linkm.per(e.ber, 256), 3), on_route])
+            links.append([a, b, round(1.0 - self.linkm.per(e.ber, 256), 3), on_route, round(e.d, 2)])
```

Why: the hop light (step 4) measured between positions logged after the drones moved reads up to 0.14 m over
`R_COMM` in the twin (50.14 m at 50, 100.11 m at 100) for links the radio joined within it; with the radio's own
distance it cannot. Until it lands, the `uavsim` hop light measures between logged positions and says so.
**Answer from B05:** (awaited)

**Third request to B05 (for the user to relay), wanted by Tue 2026-11-24: steps 6, 7 and 9 need B05's files.** Three
parts; each leaves every existing flight identical (no random number is drawn unless the new input is used).

*(a) Packet loss and cut a link (step 6, W4.7, 07 D158).* In `cdawn/comms/network.py`:

```diff
     def __init__(self, link, gcs_id, ttl_s, ref_packet_bytes, rng):
         ...
+        self.loss = 0.0                          # the panel's packet loss: share of attempts lost on every link,
+                                                 # independent of bit errors (11 §3)
+        self.cut: set[frozenset] = set()         # links the panel has cut: no edge, no beacon, no route
     def rebuild(...):
         ...
             for off in np.nonzero(d <= r_comm)[0]:
                 b_i = a_i + 1 + int(off)
                 a, b = names[a_i], names[b_i]
+                if self.cut and frozenset((a, b)) in self.cut:
+                    continue
                 ...
                 per = self.link.per(ber, self.ref_bytes)
+                if self.loss > 0.0:
+                    per = 1.0 - (1.0 - per) * (1.0 - self.loss)
     def _hop(...):
         ...
-                ok = self.rng.random() >= per
+                ok = self.rng.random() >= per and (self.loss <= 0.0 or self.rng.random() >= self.loss)
```

In `cdawn/twin/sim.py::set_param`: `name == "loss"` sets `self.net.loss` (clamped to 0..1) and logs
`disturbance` `param` `loss`; a new `Simulation.cut_link(a, b, on)` adds or removes `frozenset((a, b))` in
`self.net.cut` and logs `disturbance` `link_cut` `{a, b, on}`. The same two in `cdawn/backends/uavsim/inject.py`
(`set_param loss`, `link_cut {a, b, on}`). In `cdawn/eval/batch.py::_apply`, `link_cut` with `b: route` cuts the GCS's
route link that carries the most drones at that moment. In `scenarios/eval_profiles.yaml`:

```yaml
loss_20:
  - {t: 300, cmd: set_param, name: loss, value: 0.2}
link_cut:
  - {t: 600, cmd: link_cut, a: GCS, b: route, on: true, vary_t: [-150, 450]}
```

Gate (B06 step 6): the conveyor's check set gives identical `runs.jsonl` metrics before and after; `loss_20` and
`link_cut` fly in the batch. If B05 cannot take it by Tue 2026-11-24, B06 cuts W4.7 and writes it for Known
Limitations (the brief's fallback).

*(b) Fixed-role baseline (step 7, W6.2).* May B06 add a new file `cdawn/autonomy/baseline_fixed.py` (lawnmower lanes
split between fixed searchers, a fixed relay chain, no reassignment, home only on the battery, the same layers, apron
and safety layer as the conveyor) and one branch where `cdawn/autonomy/gcs.py` reads `policy.mode`
(`baseline_fixed`)? B06 writes it in its worktree and B05 lands it, or B05 says yes in its Progress and B06 lands it.
Gate: the conveyor's check set identical before and after; 10 baseline flights with 0 hard-constraint events. Without
a yes by Tue 2026-11-24 the comparison is against `policy.mode: frontier`, called "our earlier frontier design".

*(c) Provenance (step 9, R01).* In `cdawn/twin/sim.py` and `cdawn/backends/uavsim/runner.py` the run record writes
`params_path=ep.source`, an absolute path that can carry an account name. Wanted before the freeze:

```diff
-                            params_path=ep.source,
+                            params_file=Path(ep.source).name, params_sha256=_sha256_file(ep.source),
```

(the twin's console overrides append " + overrides {...}" to `ep.source`: split that off into `params_overrides`).

**Answers from B05:** (a) (awaited) · (b) (awaited) · (c) (awaited)

**Disturbance controls built by B06 itself (2026-11-20, the user's decision: B05 had not answered the third request and nobody had touched its files for two days; additive, off by default).** Three items, one commit each.

*(1) Packet loss, both simulators (07 D185; part (a) of the third request without cut a link).* `cdawn/comms/network.py`: `Network.loss` (0..1) on every attempt over a hop (a second draw only while above 0), folded into each beacon's one draw (`Network.lossy`, twin `sim.py` and the runner) and into the route cost. Twin `Simulation.set_param('loss')` and the runner's `inject.py` `set_param loss` clamp, set and log `disturbance` `param` `loss`; the runner's `topology.params` carries `loss` (the console's value in force, with the logged disturbance as fallback). Profile `loss_20` in `eval_profiles.yaml`. Console: a **Packet loss** slider 0–100 % under the bit-error controls, value in force beside it, both modes (`uavsim` forwards `set_param`). Gates: **check set identical** before (`c0190e4`) and after, 17 of 17 metric records, 34 of 34 logs event-identical (`eval_results/b06_20261120/checkset_diff.txt`); twin run, delivery changes in the first 2 s planning cycle after each command, attempts 227–280 → 393–413 a cycle at 50 %, 0 delivered at 100 %, back at 0 (`delivery/delivery_check.md`); `loss_20` at `R_COMM` 50 and 100, seeds 1–2: 0 hard-constraint events, all home, image latency p95 442.7 → 678.5 ms at 100 seed 1 (`loss20/`); fake fleet: `set_param loss` applied by the runner and logged (`tests/test_uavsim_inject_disturb.py`), panel → runner (`tests/test_server_disturb.py`); browser from source in the twin at 1440 × 900: one `disturbance` per slider release, banner and value in force (`ui/loss_twin_*`). Not checked from the Docker image.

*(2) GCS outage in `uavsim` (07 D186).* `inject.py` takes `gcs_outage {on}` and logs `gcs_outage` / `gcs_restored` as the twin; the runner's `gcs_up` takes the GCS node off the radio (no packet in or out), hands it nothing and holds its step (moved into `Runner._gcs_step`, same order), as the twin's `Simulation.step`; `topology.gcs_up` is the state (was always `True`). `cdawn/autonomy/gcs.py` not touched. Console: `gcs_outage` is forwarded, so the button is enabled in `uavsim` mode. Gates: fake fleet, applied and logged, no packet in or out of the GCS node and no GCS step while on (`tests/test_uavsim_inject_disturb.py`, `tests/test_server_disturb.py`); browser from source in `uavsim` mode on the live fake fleet (`fake_live.py`, 8 drones, console on another port): outage at mission 256.0 s, restored at 334.2 s, one `disturbance` each, `topology.gcs_up` False throughout with 0 connected, the button reads Restore GCS, packet loss 25 % in force (`ui/gcs_outage_loss_uavsim_fake_fleet.jpg`, `ui/uavsim_fake_fleet_*`). Twin unchanged by it (the runner is `uavsim` only). Not flown in `uavsim`.

*(3) The bit-error slider back (07 D187).* A logarithmic slider under the number box: 0 at the left, then 1e-6 to 1 in four steps a decade (`console.ber_slider` in the scenario, read from `init`), in step with the number box and the presets whichever is used, one `set_param ber` per release, both modes. Gates: browser from source at 1440 × 900, twin (slider 1e-3, preset 1e-5, box 3e-4, 0, 1: all three controls agree each time; six actions, six `disturbance` events, `ui/ber_slider_twin*`) and `uavsim` mode on the live fake fleet (1e-2, 0, 3.2e-4 applied by the runner, `ui/ber_slider_uavsim_fake_fleet.jpg`, `ui/uavsim_fake_fleet_disturbances.jsonl`); `tests/test_server_disturb.py`. Full `python tools/verify_all.py` on the three items (`eval_results/b06_20261120/verify_all.txt`): audits, ledger and upstream pass; unit tests 506 passed, 1 skipped, **1 failed, and it fails the same on `origin/main` `c0190e4` without any of these items**: B05's `tests/test_bridge_search_cost.py::test_recall_returns_the_old_landing_with_few_checks[1000.0-900.0-1492.0-None]` (`t_desc` 1491.0 against 1492.0). B05's file and test, not touched here; for B05. Not checked from the Docker image. **Request to B05 (for the user to relay):** commits `bbea956`, `6c40aad` and this one touch `network.py`, `sim.py`, `inject.py`, `runner.py` and `eval_profiles.yaml` additively; off by default, check set identical; nothing pushed until the user says so.

*Banner after a T_MAX drop (07 D188), from the user's run of 2026-11-20.* T_MAX 20 → 8 min plus two switch-offs at 191 s: no line fits 8 min, the line was called home and never flew again (0 of 10 sites, 23 separation violations after R_SAFE 28; reported to B05, who answered: the 8 min grounding and the slow refill after a blackout to Known Limitations, the R_SAFE rise awaiting numbers), yet the banner said "recovered in 0 s". It now says "line called home" with the time, from metrics.py's own `conv_n` sent as `line_slots` (`banner_drop_check.txt`, `ui/banner_line_called_home.jpg`).

*Selected aircraft's card trimmed (07 D189, the user's choice).* Battery drain and Return to service removed in both modes: not asked by the organisers (their battery requirement is the `T_MAX_BATTERY` slider), not taken by the runner, and Battery drain ×3 early in a sortie ran the drone flat in the twin at `R_COMM` 50 and 100 (`battery_drain_fresh/`; late in a sortie harmless, `battery_drain/`). Reported to B05 as point 5. The card keeps Switch off, Radio off, Centre in view (`ui/selected_aircraft_card.png`).

*Wind gust and Launch a spare removed (2026-11-20, as 07 D189, the user's choice).* Not asked by the organisers, twin only, the swarm launches its own spares (D144); the twin's commands stay for scripts. Browser from source: neither button present, no console errors, run and GCS outage unaffected.
