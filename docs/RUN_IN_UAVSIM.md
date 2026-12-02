# Run C-DAWN in the organisers' simulator (`uavsim`)

How a judge with the organisers' Docker image runs our swarm in **`uavsim`** (their Gazebo + ArduPilot SITL + ROS 2
stack, the scored world, 03 S68–S70) from this repository with **one command**, and gets the two logs every run
hands in (03 S71): their run archive `.tar.gz` and our mission log.

> **Status (2026-12-02):** run as one command from fresh clones on an x86-64 Ubuntu machine with Docker: this
> repository at `93b06f8` (flight code identical to the hand-in `9a820cc`) and the organisers' `meity_grand_challenge`
> at `9619409`, `--container cdawn_judgetest --duration 300` (docs 06, 2026-12-02). Every step ran: their container
> created from their image, their plugins built, `scipy` installed into `test/cdawn_deps`, `uavsim up` with 24 drones,
> the schedule check, the flight (site 4 found and relayed to the GCS), `uavsim down` (archive and SHA-256),
> `review`, the bag check (closest pair 25.82 m) and `mission_log_check.py` (OK). The pad check failed only because
> the 300 s cut left 17 drones airborne; a full-length flight lands them (`b100`, `q3h`). On that fresh clone the
> script first stopped at the write check (the host user was not uid 1000): see §6. Before (2026-11-29): written on
> an arm64 Mac and checked there with `bash -n`, `--help`, `--dry-run` and a stand-in `uavsim` only.

The fallback, if their stack cannot run: our own simulator (the **twin**) in our own image, `Dockerfile` +
`scripts/run.sh` (README "Run it"). A twin result is a claim about the twin, not about `uavsim` (CLAUDE.md §3 rule 1).

## 1. What you need

- **Ubuntu on x86-64 with Docker** (22.04 inside the container; a 24.04 host is fine). An NVIDIA GPU is optional:
  their image renders the cameras in software by default (docs/10 §2). The organisers' evaluation machine is an i9 or Ryzen 9
  with 16 cores, 128 GB and Ubuntu (03 S31, S57); nothing here depends on ours (24 cores, 64 GB, RTX A4000).
- **The organisers' repository** `meity_grand_challenge` at the 1 km world (`9619409` or later: 1 km since `1c84ba1`, 03 S70, and R_COMM 100 in
  `test/params.yaml` since `9619409`, 03 S72, S73; older copies set 50), cloned on the
  host, and their image `theamanansari/meity-uav-challenge:latest`. Their container (`meity_uav_challenge`, as their
  `start_container.sh` names it) mounts that checkout at `/workspace`. If the container does not exist, the script
  creates it headless (no display needed) as docs/10 §2 describes, and builds their Gazebo plugins once.
- **This repository**, anywhere on the host (inside their checkout's `test/` or beside it).
- **Internet once**, for `pip` to fetch the one extra package we need inside their container (`scipy==1.15.3`,
  `requirements-uavsim.txt`, because their image's scipy cannot import with its numpy; 07 D56). It goes into
  `<their repo>/test/cdawn_deps`, never into their image's own packages.
- The container's user (uid 1000) must be able to write `<their repo>/uavsim` and `<their repo>/test`; the script
  checks this and stops with a hint if not.

## 2. The one command

```bash
scripts/run_uavsim.sh --their-repo ~/meity_grand_challenge --detach
```

With no other options this flies **our hand-in setup** (the settings of flight `b100`, FLIGHTS_PENDING row 9d) with the evaluators' own
`<their repo>/test/params.yaml`: since their commit `9619409` (30 Nov) R_SAFE 20 m, **R_COMM 100 m**, T_MAX_BATTERY 20 min
(Q7 flew R_COMM 50 with `params_r50.yaml`; Q3 and its re-fly `q3r` flew R_COMM 100 with `params_r100.yaml`), their `uavsim/scenarios/forest_rescue.yaml` with **fleet 24** and Gazebo headless (Q7's
`b14_fleet24_1km_headless.yaml` was the same file with the same two changes), target layout seed `1734979148` (the one
every 1 km flight of ours used, so results compare), `--duration 4200`, team name `hackatoons`, panel port 8790.

`--detach` starts the flight inside their container and returns; follow it with

```bash
tail -f ~/meity_grand_challenge/test/cdawn_runs/<name>/flight.log
```

It is done when the log prints `ALL_DONE`, after a summary that names every output. Without `--detach` the flight
runs in the foreground (the terminal must stay open for the whole flight). `--dry-run` prints every command and
changes nothing.

**Wall time: about 10.5 hours** for one 1 km flight at fleet 24 (measured in `uavsim`: flight A 10 h 17 min, Q2
10 h 08 min, Q1 10 h 15 min, M1 10 h 22 min; real-time factor about 0.09 with 24 cameras and software rendering).
Most of it is the simulator: the mission lasts 2400 s of simulated time, the last drones land by about 3200–3300 s,
and Gazebo runs at about a tenth of real time.

What it does, in order (`scripts/run_uavsim.sh` on the host, then `scripts/uavsim_flight.sh` inside their container):

1. finds their checkout and container (creates and starts it if needed);
2. copies this repository's **committed** tree into `<their repo>/test/cdawn_<commit>/` with a `COMMIT` file
   (uncommitted changes are not copied; the script warns);
3. makes the run folder `<their repo>/test/cdawn_runs/<name>/` (default name `<team>_<UTC start>`) with the params
   file in it;
4. inside the container: installs our extra package if it is missing; writes `scenario.yaml` from their scenario with
   only the fleet count, the name and (by default) `gazebo.headless` changed; `uavsim up --team <team> --seed <seed>`;
   our runner once with `--schedule-only` (prints the relay line it will fly and fills the planning cache, so the
   flight starts at once); our runner for the flight (`--policy-mode conveyor`, with `--manifest` from `uavsim up`);
   `uavsim down`, which closes and checksums their archive; then the checks of §5 and the summary.

`uavsim down` runs even when the flight fails or is stopped. To stop a flight early and still get the archive and the
checks: `docker exec meity_uav_challenge pkill -INT -f cdawn.backends.uavsim.runner`.

Nothing in their repository is changed but the new folders under `test/` and the run archive `uavsim` itself writes in
`uavsim/uavsim_runs/`. Our code sees only its own camera, its own telemetry, the radio and the manifest (03 S17); the
checks read their archive only after `uavsim down`.

## 3. What you get

In `<their repo>/test/cdawn_runs/<name>/`:

| File | What it is |
|---|---|
| `flight.log` | everything the run printed, ending with the summary and `ALL_DONE` |
| `ARCHIVE`, `ARCHIVE.sha256` | path and SHA-256 of **their run archive** `uavsim/uavsim_runs/<team>_<UTC>.tar.gz` (left where `uavsim down` wrote it, unmodified: hand it in as it is, 03 S71) |
| `<team>_<UTC>_mission_log/` | **our mission log**, a copy of `runner/mission_log/` named after the archive, as 09 §1 hands it in: `mission.jsonl` (their JSON Lines schema: `mission`, `report`, `comms`, `command`), `images/` (the frame each reported marker was read in), `README.md` |
| `runner/` | our runner's output: `events.jsonl` (what every drone and the GCS knew and did), `mission_log/` |
| `checks/` | `bag_check.json`, `pad_check.json`, `tracks.png` (their `uavsim review` map), `review.txt` |
| `scenario.yaml`, `params.yaml`, `manifest.json`, `schedule.txt` | what the run started from |
| `uavsim_up.log`, `uavsim_down.log`, `runner.log` | the raw output of each step |

Exit code 0 means the runner ended cleanly and every check of §5 passed.

## 4. Changing the settings

The evaluators change R_SAFE, R_COMM, T_MAX_BATTERY and the fleet (03 S22). Nothing about the world or these values is
written in our code or the script (docs/04): the world comes from their scenario and manifest, the three values from the
params file.

| To change | Do |
|---|---|
| R_SAFE, R_COMM, T_MAX_BATTERY at the start | edit `<their repo>/test/params.yaml`, or pass `--params my_params.yaml` (same three keys, their format) |
| the fleet | `--fleet 18` (their apron has 24 pads; `--fleet keep` leaves their scenario's count) |
| the target layout | `--seed 42`, or `--seed random` for a fresh layout |
| their scenario | `--scenario <their repo>/uavsim/scenarios/<file>.yaml` (must be inside their checkout) |
| with a display | `--gui` keeps their `gazebo.headless` value |
| a change during the flight, on a timetable | `--inject my_inject.jsonl`: one JSON panel command per line with `t` in mission seconds, e.g. `{"t": 900, "cmd": "fail_uav", "name": "ardupilot_iris_gimbal_11"}` (a drone **name**: the runner refuses `"entry"`, which only the twin harness resolves), `{"t": 300, "cmd": "set_param", "name": "t_max_battery_min", "value": 10}`, `{"t": 600, "cmd": "gcs_outage", "on": true}`, `{"t": 900, "cmd": "set_param", "name": "ber", "value": 0.001}`, `{"t": 1300, "cmd": "emergency", "x": -300, "y": -300}` (all commands: `cdawn/backends/uavsim/inject.py`; examples: `eval_results/flights_1km_20261127/inject/`) |
| a change during the flight, by hand | the control panel (below), or one command: `docker exec -w /workspace/test/cdawn_<commit> meity_uav_challenge python3 -m cdawn.backends.uavsim.inject send 8790 '{"cmd": "set_param", "name": "r_comm", "value": 100}'` (`<commit>`: the code folder the script printed) |

The checks judge the run against R_SAFE and T_MAX_BATTERY as the params file sets them at the start. A run whose
inject file changes them live should be re-checked by hand with the live values (§5).

**The control panel.** The runner takes live commands on `127.0.0.1:8790` inside the host network (`--panel-port`;
`--panel-port 0` turns it off). Our console shows the flight and sends commands to it. It runs in our own image, on
the host network beside their container:

```bash
docker build -t cdawn .                                  # once, from this repository
scripts/uavsim_console.sh ~/meity_grand_challenge/test/cdawn_runs/<name>     # then open http://localhost:8765
```

Start it once `flight.log` shows the line `flight:` (before that no runner answers, and the console opens on the twin
instead). It reads the runner's `events.jsonl`, and their trees from their checkout (read-only) for the 3D view. It
listens on every interface with no login: use it on a trusted network only.

## 5. Checking a run

The script runs these at the end; each also works later on any machine with the archive (no ROS 2 needed but where
noted). Use the R_SAFE and T_MAX_BATTERY of the run (T_MAX_BATTERY in seconds).

```bash
python3 tools/uavsim_bag_check.py <archive>.tar.gz --r-safe 20 --t-max-s 1200      # closest airborne pair, longest sortie, landings
python3 tools/uavsim_pad_check.py <archive>.tar.gz --events <run>/runner/events.jsonl   # every drone on its pad or a spot it planned
python3 tools/mission_log_check.py <run>/runner --manifest <run>/manifest.json      # our mission log against their LOGGING.md
```

`uavsim_pad_check.py` uses their `uavsim` checkout's loader (`--uavsim`, default `/workspace/uavsim`). Our other
`uavsim` checks (landing windows, the apron) are in `tools/uavsim_*.py`; docs/FLIGHTS_PENDING.md lists which one each
flight row used.

## 6. If something goes wrong

| Symptom | Likely cause |
|---|---|
| `container ... mounts '...' at /workspace, not ...` | their container was made from another checkout: pass that one as `--their-repo`, or `--container` another |
| `cannot write .../uavsim or .../test` | the container runs as uid 1000 and your host user is another uid: run `chmod -R a+rwX <their repo>` on the host, then the same command again (docs/10 §2) |
| `FAILED: dependency install` | no internet inside the container for `pip`: install `requirements-uavsim.txt` into `test/cdawn_deps` once by hand (`scripts/install_in_container.sh`) |
| `uavsim up exit 1` with a late heartbeat | one autopilot was slow to start; the run goes on, as every flight of ours did |
| `schedule check exit` non-zero | no relay line fits these settings (for example `T_MAX_BATTERY` 8 min at R_COMM 50 on 1 km; R_COMM 40 is not refused since B15-9, it flies the R_COMM 45 line): the runner then ends cleanly with `mission_not_possible` and no take-off (07 D238) |

More on their stack: docs/10 §2. The flight queue and every `uavsim` result so far: docs/FLIGHTS_PENDING.md.
