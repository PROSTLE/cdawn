"""07 D178 cross-check: bridge.plan and bridge.recall (new, this worktree) against the same functions at commit OLD (the
last commit before D178): identical routes on the same cases. Run from the repository root:
    python eval_results/b05_stall_20261120/prof_bridge.py <scratch>/case17.pkl      # step 2's case, once
    python eval_results/b05_stall_20261120/xcheck.py <scratch> 6
<scratch> is any directory outside the repository; the old bridge.py is written there from `git show`."""
import importlib.util, os, subprocess, sys, time, pickle
from multiprocessing import Pool
sys.path.insert(0, ".")
SP = sys.argv[1]
OLD = "c5acba9"


def old_mod():
    spec = importlib.util.spec_from_file_location("cdawn.autonomy._bridge_old", os.path.join(SP, "bridge_old.py"),
                                                  submodule_search_locations=None)
    m = importlib.util.module_from_spec(spec); m.__package__ = "cdawn.autonomy"; sys.modules[spec.name] = m; spec.loader.exec_module(m); return m


def world(rc, fleet):
    from cdawn.autonomy import conveyor as cv
    from cdawn.config import load_params, load_scenario, parse_manifest
    from cdawn.twin.sim import make_manifest
    from cdawn.twin.world import build_world
    EP = load_params(); SC = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
    WD = build_world(SC, 1); MAN = parse_manifest(make_manifest(SC, WD, fleet), "<x>")
    return cv.schedule_from_scenario(SC, MAN, rc, EP.r_safe_m, EP.t_max_battery_s, None)


def run(case):
    kind = case[0]
    from cdawn.autonomy import bridge as new
    old = old_mod()
    if kind == "recall":                                # test_bridge_recall's bridge, T_MAX_BATTERY dropped at t_c
        _, rc, fleet, t_c, t_max = case
        s = world(rc, fleet)
        on = [(abs(s.slot_q(470.0, e) - 2.5), e) for e in range(1, 80) if s.slot_q(470.0, e) is not None]
        e = min(on)[1]
        spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
        r = new.plan(s, e, spares[0], 480.0, s.roster.owner, spares=spares)
        if r is None:
            return case, "no bridge", None, 0, 0
        u = s.with_tmax(t_c, t_max)
        t0 = time.perf_counter(); a = new.recall(u, r, t_c, u.roster.owner, spares=spares); tn = time.perf_counter() - t0
        t0 = time.perf_counter(); b = old.recall(u, r, t_c, u.roster.owner, spares=spares); to = time.perf_counter() - t0
        return case, repr(a) == repr(b), None if a[0] is None else (round(a[0].t_desc, 1), a[0].spot, a[1]), round(tn, 2), round(to, 2)
    if kind == "pkl":
        d = pickle.load(open(os.path.join(SP, "case17.pkl"), "rb")); s = d["s"]; own = d["owner"]
        owner = lambda j: own.get(j, s.roster.owner(j))
        args = (s, 17, d["spares"][0], case[1], owner, d["others"]); kw = dict(spares=d["spares"], reach_fraction=d["reach"], takeoff_slack_s=d["slack"])
    else:
        _, rc, fleet, q, t = case
        s = world(rc, fleet)
        on = [(abs(s.slot_q(t, e) - q), e) for e in range(1, 90) if s.slot_q(t, e) is not None]
        e = min(on)[1]
        spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
        if not spares:
            return case, "no spare", None, 0, 0
        args = (s, e, spares[0], t + 3.0, s.roster.owner, ()); kw = dict(spares=spares)
    t0 = time.perf_counter(); a = new.plan(*args, **kw); tn = time.perf_counter() - t0
    t0 = time.perf_counter(); b = old.plan(*args, **kw); to = time.perf_counter() - t0
    same = (a is None and b is None) or (a is not None and b is not None and repr(a) == repr(b))
    return case, same, None if a is None else a.t0, round(tn, 2), round(to, 1)


if __name__ == "__main__":
    p_old = os.path.join(SP, "bridge_old.py")
    if not os.path.exists(p_old):
        with open(p_old, "w") as f:
            f.write(subprocess.check_output(["git", "show", f"{OLD}:cdawn/autonomy/bridge.py"], text=True))
    print("old", OLD, "new", subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip(), "+ worktree")
    print("columns: case, identical, route (plan: t0; recall: t_desc, spot, checked), new wall s, old wall s")
    cases = [("pkl", 715.0), ("pkl", 747.0), ("pkl", 779.0)]
    for rc, fleet in ((50.0, 20), (100.0, 19)):
        for q in (1.0, 3.0, 6.0, 10.0):
            for t in (480.0, 700.0, 1000.0, 1400.0):
                cases.append(("w", rc, fleet, q, t))
    for t_c in (780.0, 800.0, 850.0, 900.0, 950.0, 1000.0, 1100.0, 1200.0, 1300.0):
        for t_max in (600.0, 900.0):
            cases.append(("recall", 50.0, 20, t_c, t_max))
    with Pool(int(sys.argv[2])) as p:
        for r in p.imap_unordered(run, cases):
            print(r, flush=True)
    print("ALL_DONE")
