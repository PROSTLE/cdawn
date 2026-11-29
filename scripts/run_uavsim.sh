#!/bin/bash
# Run the C-DAWN swarm in the organisers' simulator (`uavsim`: Gazebo + ArduPilot SITL + ROS 2) with one command,
# from the host. Guide: docs/RUN_IN_UAVSIM.md. With no options it repeats our hand-in flight (FLIGHTS_PENDING Q7):
# the evaluators' params file, fleet 24, flight A's target layout, --duration 4200.
#
#   scripts/run_uavsim.sh --their-repo ~/meity_grand_challenge --detach
#
# What it does, in order:
#   1. finds their checkout and their container (`meity_uav_challenge`); creates and starts the container headless
#      if it does not exist (docs/10 §2), builds their plugins if they are not built;
#   2. copies this repository's committed tree into <their repo>/test/cdawn_<commit>/ with a COMMIT file (the
#      container sees only their repository, mounted at /workspace);
#   3. makes the run folder <their repo>/test/cdawn_runs/<name>/ with the params file (and inject file) in it;
#   4. runs scripts/uavsim_flight.sh inside the container: our deps, `uavsim up`, our runner, `uavsim down`, the
#      pose and mission-log checks; prints where their .tar.gz and our mission_log/ are.
# Nothing in their repository is changed except the new folders under test/ and the run archive `uavsim` writes.
#
# NOT YET RUN ON THE ORGANISERS' MACHINE as one command (written 2026-11-29 on an arm64 Mac, checked with
# bash -n, --help and --dry-run). Every step is the one our 1 km flights ran by hand (q_flight.sh).
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: scripts/run_uavsim.sh [options]

  --their-repo DIR   the organisers' meity_grand_challenge checkout (default: $MEITY_REPO, else the checkout this
                     repository sits in, else ../meity_grand_challenge beside it)
  --params FILE      R_SAFE, R_COMM, T_MAX_BATTERY in their params.yaml format
                     (default: <their repo>/test/params.yaml, else this repository's scenarios/params.yaml)
  --fleet N          drones in the fleet, written into their scenario's fleet count (default 24); "keep" = as is
  --scenario FILE    their scenario to start from (default <their repo>/uavsim/scenarios/forest_rescue.yaml)
  --gui              keep the scenario's gazebo.headless value (default: headless, no display needed)
  --seed N|random    their target-layout seed, `uavsim up --seed` (default 1734979148, flight A's layout;
                     "random" = a fresh layout)
  --duration S       stop at this simulation time in s (default 4200; the runner stops by itself once every drone
                     is down)
  --team NAME        team name in the archive's name (default hackatoons)
  --name NAME        run folder name under <their repo>/test/cdawn_runs/ (default <team>_<UTC stamp>)
  --inject FILE      panel commands to apply at set times (JSON lines; cdawn/backends/uavsim/inject.py)
  --panel-port P     the runner takes live commands from our control panel on 127.0.0.1:P (default 8790; 0 = off)
  --container NAME   their container (default meity_uav_challenge, as their start_container.sh)
  --image IMAGE      their image, only to create a missing container
                     (default theamanansari/meity-uav-challenge:latest)
  --no-install       do not pip-install requirements-uavsim.txt into <their repo>/test/cdawn_deps
  --detach           start the flight detached inside the container and return at once (recommended: a 1 km flight
                     at fleet 24 takes about 10.5 wall hours); follow <run folder>/flight.log until ALL_DONE
  --dry-run          print every command, change nothing
  -h, --help         this text
EOF
}

ours="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
their="${MEITY_REPO:-}"
params="" ; fleet=24 ; scen_src="" ; headless=1 ; seed=1734979148 ; duration=4200 ; team=hackatoons ; name=""
inject="" ; panel_port=8790 ; container=meity_uav_challenge ; image=theamanansari/meity-uav-challenge:latest
install=1 ; detach=0 ; dry=0
while [ $# -gt 0 ]; do
  case "$1" in
    --their-repo) their=$2; shift 2 ;;
    --params) params=$2; shift 2 ;;
    --fleet) fleet=$2; shift 2 ;;
    --scenario) scen_src=$2; shift 2 ;;
    --gui) headless=0; shift ;;
    --seed) seed=$2; shift 2 ;;
    --duration) duration=$2; shift 2 ;;
    --team) team=$2; shift 2 ;;
    --name) name=$2; shift 2 ;;
    --inject) inject=$2; shift 2 ;;
    --panel-port) panel_port=$2; shift 2 ;;
    --container) container=$2; shift 2 ;;
    --image) image=$2; shift 2 ;;
    --no-install) install=0; shift ;;
    --detach) detach=1; shift ;;
    --dry-run) dry=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown option: $1 (see --help)" >&2; exit 2 ;;
  esac
done

say() { echo "[run_uavsim] $*"; }
die() { echo "[run_uavsim] ERROR: $*" >&2; exit 1; }
x() { echo "+ $*"; [ "$dry" = 1 ] || "$@"; }
abspath() { (cd "$(dirname "$1")" && echo "$(pwd)/$(basename "$1")"); }

[[ "$fleet" =~ ^([0-9]+|keep)$ ]] || die "--fleet takes a number or keep"
[[ "$seed" =~ ^([0-9]+|random)$ ]] || die "--seed takes a number or random"
[[ "$panel_port" =~ ^[0-9]+$ ]] || die "--panel-port takes a number"

# --- 1. their checkout and container -----------------------------------------------------------------------------
is_theirs() { [ -n "$1" ] && [ -x "$1/uavsim/bin/uavsim" ]; }
if [ -z "$their" ]; then
  d=$ours
  while [ "$d" != / ]; do d=$(dirname "$d"); is_theirs "$d" && { their=$d; break; }; done
fi
[ -z "$their" ] && is_theirs "$(dirname "$ours")/meity_grand_challenge" && their="$(dirname "$ours")/meity_grand_challenge"
if ! is_theirs "$their"; then
  [ "$dry" = 1 ] || die "no organisers' checkout found (need <dir>/uavsim/bin/uavsim): pass --their-repo DIR"
  their=${their:-/path/to/meity_grand_challenge}; say "dry run: their checkout taken as $their"
fi
their=$(cd "$their" 2>/dev/null && pwd || echo "$their")
inside() { echo "/workspace/${1#"$their"/}"; }        # host path under their checkout -> path in the container

if [ -z "$params" ]; then
  if [ -f "$their/test/params.yaml" ]; then params="$their/test/params.yaml"; else params="$ours/scenarios/params.yaml"; fi
fi
[ -f "$params" ] || die "params file not found: $params"
params=$(abspath "$params")
for k in R_SAFE R_COMM T_MAX_BATTERY; do grep -qE "^\s*$k\s*:" "$params" || die "$params has no $k"; done
if [ -n "$inject" ]; then [ -f "$inject" ] || die "inject file not found: $inject"; inject=$(abspath "$inject"); fi
if [ -n "$scen_src" ]; then
  scen_src=$(abspath "$scen_src")
  case "$scen_src" in "$their"/*) ;; *) die "--scenario must be inside their checkout (the container sees only it)";; esac
  scen_in=$(inside "$scen_src")
else
  scen_in=/workspace/uavsim/scenarios/forest_rescue.yaml
fi

if [ "$dry" = 0 ]; then
  command -v docker >/dev/null || die "docker not found (the organisers' stack runs in Docker on Ubuntu x86-64)"
  if ! docker container inspect "$container" >/dev/null 2>&1; then
    say "creating their container $container headless from $image (docs/10 §2)"
    gpus=(); docker info 2>/dev/null | grep -qi nvidia && gpus=(--gpus all)
    x docker run -d --name "$container" --network host ${gpus[@]+"${gpus[@]}"} -e QT_X11_NO_MITSHM=1 \
        -v "$their:/workspace" -w /workspace "$image" sleep infinity
  elif [ "$(docker container inspect -f '{{.State.Status}}' "$container")" != running ]; then
    x docker start "$container" >/dev/null
  fi
  mnt=$(docker container inspect -f '{{range .Mounts}}{{if eq .Destination "/workspace"}}{{.Source}}{{end}}{{end}}' "$container")
  [ "$(cd "$mnt" 2>/dev/null && pwd -P)" = "$(cd "$their" && pwd -P)" ] \
    || die "container $container mounts '$mnt' at /workspace, not $their: pass --their-repo $mnt, or --container"
  docker exec "$container" bash -c 'test -w /workspace/uavsim && test -w /workspace/test' \
    || die "the container's user cannot write $their/uavsim or $their/test (it runs as uid 1000): see docs/10 §2"
  if [ ! -d "$their/uavsim/build" ]; then
    say "building their Gazebo plugins (their .devcontainer/postCreate.sh; once)"
    x docker exec "$container" bash .devcontainer/postCreate.sh
  fi
else
  say "dry run: container $container (created headless from $image if missing; plugins built if missing)"
fi

# --- 2. our code, as committed, into their checkout --------------------------------------------------------------
if git -C "$ours" rev-parse HEAD >/dev/null 2>&1; then
  commit=$(git -C "$ours" rev-parse HEAD)
  describe=$(git -C "$ours" describe --always --dirty)
  [ -n "$(git -C "$ours" status --porcelain --untracked-files=no)" ] \
    && say "WARNING: uncommitted changes are NOT copied: the run flies the commit $commit"
elif [ -s "$ours/COMMIT" ]; then
  commit=$(awk '{print $1; exit}' "$ours/COMMIT"); describe="from COMMIT file"
else
  commit=unknown; describe="no git, no COMMIT file"
fi
code="$their/test/cdawn_${commit:0:12}"
if [ -s "$code/COMMIT" ] && [ "$(awk '{print $1; exit}' "$code/COMMIT")" = "$commit" ] && [ "$commit" != unknown ]; then
  say "code already copied: $code"
else
  say "copying our code ($describe) to $code"
  x mkdir -p "$code"
  if [ "$commit" != unknown ] && [ "$describe" != "from COMMIT file" ]; then
    [ "$dry" = 1 ] && echo "+ git archive $commit (without eval_results/ and runs/) | tar -x -C $code" \
      || git -C "$ours" archive --format=tar "$commit" -- . ':(exclude)eval_results' ':(exclude)runs' | tar -x -C "$code"
  else
    [ "$dry" = 1 ] && echo "+ tar (without .git .venv eval_results runs) | tar -x -C $code" \
      || tar -C "$ours" --exclude=./.git --exclude=./.venv --exclude=./eval_results --exclude=./runs -cf - . | tar -x -C "$code"
  fi
  [ "$dry" = 1 ] || echo "$commit $describe copied $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$code/COMMIT"
  x chmod -R a+rX "$code"
fi

# --- 3. the run folder -------------------------------------------------------------------------------------------
name=${name:-${team}_$(date -u +%Y%m%dT%H%M%SZ)}
runs="$their/test/cdawn_runs"; rundir="$runs/$name"
[ -e "$rundir" ] && [ "$dry" = 0 ] && die "run folder exists: $rundir (pick another --name)"
x mkdir -p "$rundir" "$their/test/cdawn_deps" "$runs/design_cache"
x chmod a+rwx "$runs" "$rundir" "$their/test/cdawn_deps" "$runs/design_cache"
x cp "$params" "$rundir/params.yaml"
inj_in=""
if [ -n "$inject" ]; then x cp "$inject" "$rundir/inject.jsonl"; inj_in=$(inside "$rundir/inject.jsonl"); fi
x chmod a+r "$rundir"/*

# --- 4. the flight inside their container ------------------------------------------------------------------------
envs=(-e "CODE=$(inside "$code")" -e "RUNDIR=$(inside "$rundir")" -e "SCEN_SRC=$scen_in" -e "FLEET=$fleet"
      -e "HEADLESS=$headless" -e "SEED=$seed" -e "PARAMS=$(inside "$rundir")/params.yaml" -e "DURATION=$duration"
      -e "TEAM=$team" -e "INJECT=$inj_in" -e "PANEL_PORT=$panel_port" -e "DEPS=/workspace/test/cdawn_deps"
      -e "INSTALL=$install")
flight="bash $(inside "$code")/scripts/uavsim_flight.sh > $(inside "$rundir")/flight.log 2>&1"
say "run folder: $rundir"
if [ "$dry" = 1 ]; then
  echo "+ docker exec $([ "$detach" = 1 ] && echo "-d ")${envs[*]} $container bash -c \"$flight\""
  say "dry run of the steps inside the container (scripts/uavsim_flight.sh, DRY_RUN=1):"
  tmp=$(mktemp -d)
  CODE="$ours" RUNDIR="$tmp/$name" SCEN_SRC="$scen_in" FLEET="$fleet" HEADLESS="$headless" SEED="$seed" \
    PARAMS="$params" DURATION="$duration" TEAM="$team" INJECT="$inject" PANEL_PORT="$panel_port" INSTALL="$install" \
    UAVSIM_DIR=/workspace/uavsim DRY_RUN=1 bash "$ours/scripts/uavsim_flight.sh"
  rm -rf "$tmp"
  exit 0
fi
if [ "$detach" = 1 ]; then
  docker exec -d "${envs[@]}" "$container" bash -c "$flight"
  say "flight started detached in $container (about 10.5 wall h for 1 km at fleet 24)."
  say "follow it:      tail -f $rundir/flight.log      (done when it prints ALL_DONE)"
  [ "$panel_port" != 0 ] && say "control panel:  scripts/uavsim_console.sh $rundir   (once the flight log shows 'flight:')"
  say "at the end:     $rundir/flight.log ends with the summary: their .tar.gz, our mission log, the checks"
  say "stop it early:  docker exec $container pkill -INT -f cdawn.backends.uavsim.runner   (archive and checks still made)"
else
  say "flying in the foreground; log $rundir/flight.log"
  say "to stop early and still get the archive and checks: docker exec $container pkill -INT -f cdawn.backends.uavsim.runner"
  tty=(); [ -t 0 ] && [ -t 1 ] && tty=(-it)       # with a terminal, Ctrl-C reaches the flight (it runs 'uavsim down')
  set +e
  docker exec ${tty[@]+"${tty[@]}"} "${envs[@]}" "$container" bash -c "bash $(inside "$code")/scripts/uavsim_flight.sh 2>&1 | tee $(inside "$rundir")/flight.log; exit \${PIPESTATUS[0]}"
  rc=$?
  say "run folder: $rundir  (exit $rc)"
  exit $rc
fi
