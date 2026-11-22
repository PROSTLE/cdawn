"""F1 in `uavsim` (07 D205): the drones' distance from the schedule they flew after the skip.
    python skip_tracking.py <archive.tar.gz> <events.jsonl[.gz]> <manifest.json> <params.yaml> > skip_tracking.txt
`tools/uavsim_conveyor_check.py` rebuilds the schedule from the manifest and parameters only, so it does not know the
GCS's skip: after it every drone on the line holds a slot one nearer the mast, and the checker reads that as about one
slot spacing off. This script rebuilds the same schedule (the checker's own `flown_schedule`), applies each
`conveyor_skip` event's step (`Schedule.with_skip`, as the drones do on the roster that carries it) and measures every
airborne pose sample at 2 Hz against both, by phase, before the skip event and after it. It also lists the skip's
leaver and each entry's exit step with and without the skip."""
import gzip, json, math, sys, tempfile
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import uavsim_conveyor_check as cc  # noqa: E402
from uavsim_bag_check import AIRBORNE_M, find_bag, read_poses  # noqa: E402
from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.config import LiveParams, load_manifest_file, load_params, load_scenario  # noqa: E402

arch, evp, manp, parp = (Path(x) for x in sys.argv[1:5])
sc = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
man = load_manifest_file(str(manp))
live = LiveParams.from_eval(load_params(str(parp)), sc.num("comms.r_comm_ceiling_m"))
raw = gzip.decompress(evp.read_bytes()).decode() if evp.suffix == ".gz" else evp.read_text()
ev = [json.loads(x) for x in raw.splitlines() if x.strip()]
cs = next(e for e in ev if e.get("ev") == "conveyor_schedule")
t0 = cs["t_start"]
s, how = cc.flown_schedule(sc, man, live, cs)
skips = [e for e in ev if e.get("ev") == "conveyor_skip"]
s2 = s
for e in skips:
    s2 = s2.with_skip(e["step"])
print(f"schedule rebuilt with formation.{how}; t_start {t0}; skips applied {s2.skips} (events {[e['step'] for e in skips]});"
      f" changes {s2.changes}")
t_skip = skips[0]["t"] if skips else math.inf
for e in skips:
    j = e["step"]
    print(f"step {j}: event leaver {e['leaver']}, schedule's leaver {s2.pause_exit.get(j)}; step time mission "
          f"{round(s2.clock.step_time(j) - t0, 2)} (runner {round(s2.clock.step_time(j), 2)})")
    print("  exit step of each entry on the line, without -> with the skip (same = no sortie longer, landing window kept):")
    print("  " + ", ".join(f"{k}: {s.exit_step(k)}->{s2.exit_step(k)}" for k in range(max(1, j - s.ch.n_slots - 1), j + 1)))
pads = {v.name: tuple(v.spawn_enu[:3]) for v in man.vehicles}
with tempfile.TemporaryDirectory() as tmp:
    samples = read_poses(find_bag(arch, Path(tmp)))
names = sorted({n for _, p in samples for n in p if n in pads})
tracks = {n: [(t, p[n]) for t, p in samples if n in p] for n in names}
z_min = {n: min(x[2] for _, x in tracks[n]) for n in names}
off = json.loads((evp.parent / "conveyor_check_flight.json").read_text())["clock"]["pose_minus_runner_s"]
entries = defaultdict(list)
for e in ev:
    if e.get("ev") == "conveyor_entry":
        entries[e["drone"]].append((e["t"] + off, e["entry"]))


def entry_at(n, tp):
    en = [x for x in entries.get(n, []) if x[0] <= tp + 1e-6]
    return en[-1][1] if en else None


def stats(xs):
    xs = sorted(xs)
    if not xs:
        return {"n": 0}
    q = lambda f: round(xs[min(len(xs) - 1, int(f * len(xs)))], 2)  # noqa: E731
    return {"n": len(xs), "median": q(0.5), "p95": q(0.95), "max": round(xs[-1], 2)}


err = defaultdict(list)
worst = {}
for n in names:
    for t, x in tracks[n][::5]:
        if x[2] <= z_min[n] + AIRBORNE_M:
            continue
        e = entry_at(n, t)
        if e is None:
            continue
        when = "before" if t - off < t_skip else "after"
        for tag, sch in (("no_skip", s), ("with_skip", s2)):
            sp = sch.where(t - off, e, pads[n][:2])
            p = (sp.pos[0], sp.pos[1], pads[n][2] + sp.pos[2])
            d = math.dist(p, x)
            key = (tag, when, cv.PHASE_NAME[sp.phase])
            err[key].append(d)
            if d > worst.get(key, (0,))[0]:
                worst[key] = (round(d, 2), n, e, round(t - off - t0, 1))
print("\ndistance from the schedule (m), airborne pose samples at 2 Hz; before / after = the skip event's time"
      f" (runner {t_skip}, mission {round(t_skip - t0, 2)})")
for key in sorted(err):
    print(f"  {key[0]:9s} {key[1]:6s} {key[2]:8s} {json.dumps(stats(err[key]))}  worst {worst[key]}")
