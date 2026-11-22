"""B05 Flight 1 (`uavsim`): every ordered route (07 D195 rejoins, the spare's bridge) against the judges' pose log.
    python rejoin_check.py <archive.tar.gz> <events.jsonl.gz> <manifest.json> <params.yaml> > rejoin_check.txt
For a rejoin, from `t_join` + 20 s to `t_leave` the drone should be on its own entry's slot (`Schedule.where` for that
entry, the schedule rebuilt as `tools/uavsim_conveyor_check.py` does) at the search layer: distance from the slot,
height. For every route: lift-off and touchdown from pose against the ordered `t0` / `t_land`, and heights at the join.
Pose time = runner time + the clock offset fitted by `uavsim_conveyor_check.py` (passed with --off, default -0.07)."""
import gzip, json, math, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
import uavsim_conveyor_check as cc  # noqa: E402
from cdawn.config import LiveParams, load_manifest_file, load_params, load_scenario  # noqa: E402

arch, evp, manp, parp = sys.argv[1:5]
off = float(sys.argv[sys.argv.index("--off") + 1]) if "--off" in sys.argv else -0.07
sc = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
man = load_manifest_file(manp)
live = LiveParams.from_eval(load_params(parp), sc.num("comms.r_comm_ceiling_m"))
ev = [json.loads(x) for x in gzip.open(evp, "rt")]
cs = next(e for e in ev if e.get("ev") == "conveyor_schedule")
s, how = cc.flown_schedule(sc, man, live, cs)
pads = {v.name: tuple(v.spawn_enu[:3]) for v in man.vehicles}
with tempfile.TemporaryDirectory() as tmp:
    samples = cc.read_poses(cc.find_bag(Path(arch), Path(tmp)))
tracks = {n: [(t, p[n]) for t, p in samples if n in p] for n in pads}
print(f"schedule rebuilt with formation.{how}; clock offset pose - runner {off} s; t_start {cs['t_start']}")
for r in (e for e in ev if e.get("ev") == "bridge_ordered"):
    n, k = r["drone"], r["entry"]
    tr, z0 = tracks[n], pads[n][2]
    up = next(t for t, x in tr if t > r["t0"] + off - 5 and x[2] > z0 + 1.0)
    down = next(t for t, x in tr if t > up + 30 and x[2] < z0 + 1.0)
    kind = "rejoin" if r.get("rejoin") else "bridge"
    print(f"\n{kind} {n} entry {k} (pad {pads[n][0]:.0f},{pads[n][1]:.0f}) ordered at runner {r['t']:.1f}: t0 {r['t0']} "
          f"join {r['t_join']} leave {r['t_leave']} land {r['t_land']} z {r['z']} z_relay {r['z_relay']}")
    print(f"  pose: lift-off {up - off:.1f} (runner; {up - off - r['t0']:+.1f} s from t0), below 1 m again {down - off:.1f} "
          f"(runner; {down - off - r['t_land']:+.1f} s from t_land)")
    for dt in (-10, 0, 10, 20, 30):
        x = cc.interp(tr, r["t_join"] + dt + off)
        print(f"  join{dt:+d} s: height {x[2] - z0:.1f} m")
    if r.get("rejoin"):
        d, h = [], []
        t = r["t_join"] + 20
        while t <= r["t_leave"]:
            x = cc.interp(tr, t + off)
            sp = s.where(t, k, pads[n][:2])
            d.append(math.dist(x, (sp.pos[0], sp.pos[1], z0 + sp.pos[2])))
            h.append(x[2] - z0)
            t += 1.0
        d.sort(); h.sort()
        q = lambda a, f: round(a[min(len(a) - 1, int(f * len(a)))], 2)
        print(f"  on its slot join+20 s .. leave ({len(d)} s): distance median {q(d, .5)} p95 {q(d, .95)} max {q(d, 1)} m; "
              f"height median {q(h, .5)} min {q(h, 0)} max {q(h, 1)} m")
