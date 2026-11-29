#!/bin/bash
# One C-DAWN flight in the organisers' simulator (`uavsim`), run INSIDE their container (docs/RUN_IN_UAVSIM.md).
# Normally started by scripts/run_uavsim.sh on the host, which sets the variables below; it can also be run by hand
# from a shell inside the container. It is the hand-in form of eval_results/flights_1km_20261127/q_flight.sh, the
# script every 1 km `uavsim` flight of docs/FLIGHTS_PENDING.md was flown with.
#
#   up (their uavsim, their scenario with fleet count and headless set) -> schedule check -> our runner ->
#   uavsim down (closes and checksums their archive) -> review, pose checks, mission log check -> summary
#
# Every world and evaluator value comes from their scenario, their manifest and the params file (docs/04): nothing
# about the world is written here. `uavsim down` runs even if the flight fails or is interrupted.
#
# Variables (scripts/run_uavsim.sh sets all of them):
#   CODE        our code folder inside the container (a copy of the repository with a COMMIT file)
#   RUNDIR      the run folder inside the container (created by the host script; everything is written here)
#   SCEN_SRC    their scenario to start from (default /workspace/uavsim/scenarios/forest_rescue.yaml)
#   FLEET       drones in the fleet, or "keep" for the scenario's own count (default 24)
#   HEADLESS    1: gazebo.headless true (no display needed; every flight of ours), 0: keep the scenario's value
#   SEED        their target-layout seed for `uavsim up --seed`, or "random" for a fresh layout (default 1734979148)
#   PARAMS      params.yaml with R_SAFE, R_COMM, T_MAX_BATTERY (their test/params.yaml format, 03 S22)
#   DURATION    stop at this simulation time, s (default 4200; the runner also stops once the line has ended and
#               every drone is down)
#   TEAM        team name in the archive name (default hackatoons)
#   INJECT      optional panel commands to apply at given times (JSON lines, cdawn/backends/uavsim/inject.py)
#   PANEL_PORT  the runner takes live panel commands on 127.0.0.1:PORT (default 8790; 0 = off)
#   DEPS        folder for our extra Python packages (default /workspace/test/cdawn_deps)
#   INSTALL     1: install requirements-uavsim.txt into DEPS if it is not there yet (needs internet once)
#   RUNNER_TIMEOUT_S  wall-clock limit on the flight (default 64800 = 18 h; a 1 km flight at fleet 24 takes ~10.5 h)
#   UAVSIM_DIR  their uavsim checkout (default /workspace/uavsim)
#   DRY_RUN     1: print the commands, run nothing
set -uo pipefail

CODE=${CODE:?CODE: our code folder}
RUNDIR=${RUNDIR:?RUNDIR: the run folder}
UAVSIM_DIR=${UAVSIM_DIR:-/workspace/uavsim}
SCEN_SRC=${SCEN_SRC:-$UAVSIM_DIR/scenarios/forest_rescue.yaml}
FLEET=${FLEET:-24}
HEADLESS=${HEADLESS:-1}
SEED=${SEED:-1734979148}
PARAMS=${PARAMS:-$RUNDIR/params.yaml}
DURATION=${DURATION:-4200}
TEAM=${TEAM:-hackatoons}
INJECT=${INJECT:-}
PANEL_PORT=${PANEL_PORT:-8790}
DEPS=${DEPS:-/workspace/test/cdawn_deps}
INSTALL=${INSTALL:-1}
RUNNER_TIMEOUT_S=${RUNNER_TIMEOUT_S:-64800}
DRY_RUN=${DRY_RUN:-0}

exec 3>&1                           # the terminal (or flight.log): every command is printed there
log() { echo "[cdawn $(date -u +%T)] $*" >&3; }
x() {                               # run a command, or only print it on a dry run
  echo "+ $*" >&3
  [ "$DRY_RUN" = 1 ] && return 0
  "$@"
}
xu() {                              # the same, from their uavsim checkout (where ./bin/uavsim and uavsim_runs/ are)
  echo "+ (in $UAVSIM_DIR) $*" >&3
  [ "$DRY_RUN" = 1 ] && return 0
  (cd "$UAVSIM_DIR" && "$@")
}

SCEN=$RUNDIR/scenario.yaml
OUT=$RUNDIR/runner
CHECKS=$RUNDIR/checks
UP_LOG=$RUNDIR/uavsim_up.log
MANIFEST=""
RUNLOG=""
IS_UP=0

down() {                            # close their run log; always, once
  [ "$IS_UP" = 1 ] || return 0
  IS_UP=0
  log "uavsim down"
  xu timeout 900 ./bin/uavsim down "$SCEN" > "$RUNDIR/uavsim_down.log" 2>&1
  grep -E "hand in|sha256" "$RUNDIR/uavsim_down.log"
  # left-over autopilot links and Gazebo launchers, inside the organisers' container only (as every flight script)
  if [ "$DRY_RUN" != 1 ] && [ -f /.dockerenv ]; then pkill -f mavproxy.py; pkill ruby; true; fi
}
trap 'log "interrupted"; down; exit 130' INT TERM

log "code $(cat "$CODE/COMMIT" 2>/dev/null || echo unknown) in $CODE"
log "run folder $RUNDIR"
mkdir -p "$OUT" "$CHECKS" || exit 1

# --- environment: ROS 2, our extra packages, our code's version -------------------------------------------------
set +u                              # ROS's setup.bash reads unset variables
# shellcheck disable=SC1091
[ "$DRY_RUN" = 1 ] || source /opt/ros/humble/setup.bash
set -u
missing=0
while read -r line; do              # every pinned package of requirements-uavsim.txt, e.g. scipy==1.15.3
  pkg=${line%%==*}; ver=${line#*==}
  [ -d "$DEPS/${pkg}-${ver}.dist-info" ] || missing=1
done < <(grep -E '^[A-Za-z0-9_.-]+==' "$CODE/requirements-uavsim.txt")
if [ "$missing" = 1 ]; then
  if [ "$INSTALL" = 1 ]; then
    log "installing requirements-uavsim.txt into $DEPS (their packages are not touched)"
    x bash "$CODE/scripts/install_in_container.sh" "$DEPS" || { log "FAILED: dependency install"; exit 1; }
  else
    log "WARNING: $DEPS lacks a package of requirements-uavsim.txt and INSTALL=0"
  fi
fi
export PYTHONPATH="$DEPS:${PYTHONPATH:-}"
export CDAWN_DESIGN_CACHE=${CDAWN_DESIGN_CACHE:-$(dirname "$RUNDIR")/design_cache}
[ "$DRY_RUN" = 1 ] || mkdir -p "$CDAWN_DESIGN_CACHE"
# our tree sits inside their git checkout: stop git from reporting THEIR commit as ours (cdawn/eval/recorder.py)
export GIT_CEILING_DIRECTORIES
GIT_CEILING_DIRECTORIES=$(dirname "$CODE")
if [ -s "$CODE/COMMIT" ]; then export CDAWN_CODE_VERSION; CDAWN_CODE_VERSION=$(awk '{print $1; exit}' "$CODE/COMMIT"); fi

# --- the scenario: theirs, with only the fleet count and (by default) headless changed ---------------------------
log "scenario from $SCEN_SRC: fleet $FLEET, headless $HEADLESS"
if [ "$DRY_RUN" = 1 ]; then
  echo "+ python3 (write $SCEN from $SCEN_SRC)"
else
  python3 - "$SCEN_SRC" "$SCEN" "$FLEET" "$HEADLESS" <<'PY' || { log "FAILED: scenario"; exit 1; }
import sys, yaml
src, dst, fleet, headless = sys.argv[1:]
s = yaml.safe_load(open(src))
s["name"] = f"{s.get('name', 'scenario')}_cdawn"
if fleet != "keep":
    f = s.get("fleet")
    if not (isinstance(f, list) and len(f) == 1 and "count" in f[0]):
        sys.exit("the scenario's fleet is not one entry with a count: set it in the file and pass --fleet keep")
    f[0]["count"] = int(fleet)
if headless == "1":
    s.setdefault("gazebo", {})["headless"] = True
yaml.safe_dump(s, open(dst, "w"), sort_keys=False)
print(f"  name {s['name']}, fleet {s['fleet']}, gazebo.headless {s.get('gazebo', {}).get('headless')}")
PY
fi
log "params ($PARAMS): $(grep -vE '^\s*(#|$)' "$PARAMS" 2>/dev/null | sed 's/ *#.*//' | tr '\n' ' ')"
# the values the hard-constraint checks judge against, read from the params file (never typed here)
if [ "$DRY_RUN" = 1 ]; then R_SAFE_M="<R_SAFE>"; T_MAX_S="<T_MAX_BATTERY x 60>"
else
  read -r R_SAFE_M T_MAX_S < <(python3 - "$PARAMS" <<'PY'
import sys, yaml
p = yaml.safe_load(open(sys.argv[1])) or {}
print(float(p["R_SAFE"]), float(p["T_MAX_BATTERY"]) * 60.0)
PY
  ) || { log "FAILED: params file needs R_SAFE and T_MAX_BATTERY"; exit 1; }
fi
log "judged: R_SAFE ${R_SAFE_M} m, longest sortie ${T_MAX_S} s"
if [ -n "$INJECT" ]; then log "inject $INJECT:"; grep -v '^#' "$INJECT"; fi

# --- uavsim up ---------------------------------------------------------------------------------------------------
SEEDARG=(); [ "$SEED" != random ] && SEEDARG=(--seed "$SEED")
log "uavsim up (Gazebo, $FLEET autopilots; minutes)"
IS_UP=1
xu timeout 1800 ./bin/uavsim up "$SCEN" --team "$TEAM" ${SEEDARG[@]+"${SEEDARG[@]}"} > "$UP_LOG" 2>&1
UPX=$?
grep -E "manifest|run log|WARNING|rror|Traceback|seed" "$UP_LOG"
MANIFEST=$(awk '$1 == "manifest" {print $2; exit}' "$UP_LOG")
RUNLOG=$(awk '$1 == "run" && $2 == "log" {print $3; exit}' "$UP_LOG")
if [ "$DRY_RUN" = 1 ]; then MANIFEST=${MANIFEST:-<manifest from uavsim up>}; RUNLOG=${RUNLOG:-<run log from uavsim up>}
elif [ -z "$MANIFEST" ] || [ ! -f "$MANIFEST" ]; then
  log "FAILED: uavsim up gave no manifest (exit $UPX); see $UP_LOG"; down; exit 1
fi
[ "$UPX" = 0 ] || log "WARNING: uavsim up exit $UPX (a drone's heartbeat late?); flying anyway, as every flight of ours"
[ "$DRY_RUN" = 1 ] || cp "$MANIFEST" "$RUNDIR/manifest.json"

# --- our runner: the line first (also fills the design cache, so the flight starts at once), then the flight ------
cd "$CODE" || { down; exit 1; }
RUN=(python3 -W ignore -m cdawn.backends.uavsim.runner --manifest "$MANIFEST" --params "$PARAMS" --policy-mode conveyor)
log "schedule check (--schedule-only; minutes on 1 km)"
x timeout 5400 "${RUN[@]}" --out "$RUNDIR/schedule_only" --schedule-only > "$RUNDIR/schedule.txt" 2>&1
SX=$?
head -c 1500 "$RUNDIR/schedule.txt"; echo
[ "$SX" = 0 ] || log "WARNING: schedule check exit $SX (no line at these settings?); the runner decides and logs it"

EXTRA=()
[ "$PANEL_PORT" != 0 ] && EXTRA+=(--panel-port "$PANEL_PORT")
[ -n "$INJECT" ] && EXTRA+=(--inject "$INJECT")
log "flight: our runner, --duration $DURATION (about 10.5 wall h for 1 km at fleet 24)"
[ "$PANEL_PORT" != 0 ] && log "control panel: runner listens on 127.0.0.1:$PANEL_PORT (scripts/uavsim_console.sh)"
x timeout "$RUNNER_TIMEOUT_S" "${RUN[@]}" --out "$OUT" --duration "$DURATION" ${EXTRA[@]+"${EXTRA[@]}"} 2>&1 \
  | tee "$RUNDIR/runner.log" | grep -vE '^\s*$' | tail -n 80
RX=${PIPESTATUS[0]}
log "runner exit $RX"

# --- uavsim down: their archive is closed and checksummed --------------------------------------------------------
down
ARCHIVE=""
[ -n "$RUNLOG" ] && ARCHIVE="$RUNLOG.tar.gz"
if [ "$DRY_RUN" != 1 ] && [ ! -f "$ARCHIVE" ]; then     # their default log folder, newest run of this team
  ARCHIVE=$(ls -t "$UAVSIM_DIR"/uavsim_runs/"${TEAM}"_*.tar.gz 2>/dev/null | head -1)
fi

# --- checks (all read logs only; docs/RUN_IN_UAVSIM.md "Checking a run") ------------------------------------------
fail=0
check() { local name=$1; shift; x "$@"; local rc=$?; echo "$name exit=$rc"; [ "$rc" = 0 ] || fail=1; }
if [ "$DRY_RUN" = 1 ] || [ -f "$ARCHIVE" ]; then
  xu ./bin/uavsim review "$ARCHIVE" -o "$CHECKS/tracks.png" > "$CHECKS/review.txt" 2>&1
  grep -vE "^\[INFO\]" "$CHECKS/review.txt" | tail -n 40
  check bag_check python3 tools/uavsim_bag_check.py "$ARCHIVE" --r-safe "$R_SAFE_M" --t-max-s "$T_MAX_S" \
        --json "$CHECKS/bag_check.json"
  check pad_check python3 tools/uavsim_pad_check.py "$ARCHIVE" --uavsim "$UAVSIM_DIR" --events "$OUT/events.jsonl" \
        --json "$CHECKS/pad_check.json"
  SHA=$( [ "$DRY_RUN" = 1 ] && echo "<sha256>" || sha256sum "$ARCHIVE" | awk '{print $1}')
  echo "$SHA  $(basename "$ARCHIVE")" > "$RUNDIR/ARCHIVE.sha256"
  echo "$ARCHIVE" > "$RUNDIR/ARCHIVE"
else
  log "FAILED: no archive found (their uavsim_runs/)"; fail=1
fi
check mission_log_check python3 tools/mission_log_check.py "$OUT" --manifest "$RUNDIR/manifest.json"
# hand-in form (docs/09 §1): their archive unmodified + our mission log in a folder named after it
if [ -n "$ARCHIVE" ] && [ -d "$OUT/mission_log" ]; then
  ML="$RUNDIR/$(basename "$ARCHIVE" .tar.gz)_mission_log"
  rm -rf "$ML"; cp -r "$OUT/mission_log" "$ML"
fi
[ "$RX" = 0 ] || fail=1

echo
echo "================ C-DAWN uavsim run: summary ================"
echo "code             $(cat "$CODE/COMMIT" 2>/dev/null || echo unknown)"
echo "runner exit      $RX"
echo "archive          ${ARCHIVE:-none}   (their log, unmodified; sha256 in $RUNDIR/ARCHIVE.sha256)"
echo "mission log      ${ML:-$OUT/mission_log}"
echo "our event log    $OUT/events.jsonl"
echo "checks           $CHECKS/ (bag_check.json, pad_check.json, tracks.png)"
if [ "$DRY_RUN" = 1 ]; then echo "result           dry run: nothing was run"
else echo "result           $([ "$fail" = 0 ] && echo "every check passed" || echo "A CHECK FAILED: read the lines above")"; fi
echo ALL_DONE
exit "$fail"
