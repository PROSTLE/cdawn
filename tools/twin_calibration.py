"""Fit the twin to the organisers' simulator from logged evidence (brief B02 Part 1, 07 D58).

Nothing here is typed by hand: every value it prints is computed from the files under
`eval_results/` that it names, and the YAML it prints is what goes into the scenario.

  1a  decode curve   eval_results/uavsim_w15_20261116/run{1,2,3}/decode_table.json
                     -> sensors.rgb.decode_calibration rows [height_m, decoded, in-view frames],
                        pooled over every marker, speed and offset at that height (03 C12), and
                        sensors.rgb.decode_min_px, the cap that keeps the logistic from reading
                        more than was measured at 25 m and above
  1b  velocity       eval_results/uavsim_w12_20261116/link.jsonl (per-tick commanded and measured
                     velocity) -> vehicle.response_tau_s, vehicle.a_max_mps2 (first-order lag plus
                     the per-axis acceleration limit of cdawn/twin/sim.py::_integrate)
  1c  landing        eval_results/uavsim_w21_20261116/landing_times.json -> vehicle.landing.*

Usage:
    python tools/twin_calibration.py                 # prints the YAML rows and the comparison tables
    python tools/twin_calibration.py --json out.json # also writes everything it computed
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path

import numpy as np
from scipy import optimize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cdawn.config import load_scenario  # noqa: E402
from cdawn.config.geometry import CameraModel  # noqa: E402
from cdawn.models.detection import DecodeModel  # noqa: E402

W15 = ROOT / "eval_results" / "uavsim_w15_20261116"
W12 = ROOT / "eval_results" / "uavsim_w12_20261116" / "link.jsonl"
W21 = ROOT / "eval_results" / "uavsim_w21_20261116"
SCENARIO = "uavsim_forest_500"
GATE_HEIGHTS_IN_RANGE = (15.0, 18.0, 20.0)   # brief B02 1a: fitted p inside the measured range here
GATE_HEIGHT_NOT_ABOVE = 25.0                 # ... and not above the measured rate from here up
STEP_FRACTION = 0.9                          # W1.2 README: "90 % of 5 m/s" (the measured statistic)


# ---------------------------------------------------------------------------------------- 1a
def decode_evidence(folder: Path = W15) -> dict:
    """Per height: pooled counts and the range of per-row rates (marker x speed x offset)."""
    pooled: dict[float, list[int]] = {}
    rates: dict[float, list[float]] = {}
    files = sorted(folder.glob("run*/decode_table.json"))
    for f in files:
        for row in json.loads(f.read_text())["rows"]:
            if not row["frames"]:
                continue                      # no frame with the plate wholly in view
            h = float(row["h"])
            k, n = pooled.setdefault(h, [0, 0])
            pooled[h] = [k + int(row["decoded"]), n + int(row["frames"])]
            rates.setdefault(h, []).append(row["decoded"] / row["frames"])
    rows = [[h, *pooled[h]] for h in sorted(pooled)]
    return {"files": [str(f.relative_to(ROOT)).replace("\\", "/") for f in files], "rows": rows,
            "range": {h: (min(r), max(r)) for h, r in rates.items()}}


def rgb_camera(sc) -> CameraModel:
    return CameraModel.from_fov(int(sc.get("sensors.rgb.width_px")), int(sc.get("sensors.rgb.height_px")),
                                sc.num("sensors.rgb.hfov_rad"))


def decode_fit(sc, ev: dict) -> dict:
    """Fit the twin's logistic to the pooled rows; derive the cap.

    The logistic is monotone and the data are not (30 m: 0 of 687, 35 m: 24 of 492), so it can
    read more than was measured high up. Cap: no decode at or below the plate size of the lowest
    height (>= 25 m) where the fit exceeds the pooled rate; rounded up to 0.1 px so that height
    itself is included. Conservative: the twin then reads nothing there."""
    cam, plate = rgb_camera(sc), sc.num("sites.plate_size_m")
    rows = ev["rows"]
    m = DecodeModel.fit(cam, plate, rows)
    cap = None
    for h, k, n in rows:
        if h >= GATE_HEIGHT_NOT_ABOVE and float(m.p(cam.object_px(plate, h))) > k / n:
            cap = math.ceil(cam.object_px(plate, h) * 10.0) / 10.0
            break
    capped = DecodeModel.fit(cam, plate, rows, min_px=cap)
    table = []
    for h, k, n in rows:
        px = cam.object_px(plate, h)
        lo, hi = ev["range"][h]
        p_raw, p = float(m.p(px)), float(capped.p(px))
        ok = (lo <= p <= hi) if h in GATE_HEIGHTS_IN_RANGE else (p <= k / n if h >= GATE_HEIGHT_NOT_ABOVE else True)
        table.append({"h": h, "plate_px": round(px, 1), "decoded": k, "frames": n, "pooled": round(k / n, 3),
                      "row_min": round(lo, 3), "row_max": round(hi, 3), "fit_p": round(p_raw, 4),
                      "capped_p": round(p, 4), "gate_ok": bool(ok)})
    return {"px50": m.px50, "slope": m.slope, "lapse": m.lapse, "deviance": m.deviance, "min_px": cap,
            "table": table}


# ---------------------------------------------------------------------------------------- 1b
def velocity_evidence(path: Path = W12) -> dict[str, list[dict]]:
    legs: dict[str, list[dict]] = {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        if r.get("ev") == "tick":
            legs.setdefault(r["leg"], []).append(r)
    return legs


def lag_response(v0, cmds, times, tau: float, a_max: float, dt: float) -> np.ndarray:
    """Horizontal velocity of the twin's vehicle model: first-order lag toward the commanded
    velocity, each axis's change limited to a_max * dt (the model of cdawn/twin/sim.py::_integrate).
    `cmds[i]` is held from `times[i]` to `times[i+1]`; returns the velocity at each time."""
    v = np.array(v0, float)
    out = [v.copy()]
    gain = 1.0 - math.exp(-dt / tau) if tau > 0 else 1.0
    for i in range(1, len(times)):
        c = np.asarray(cmds[i - 1], float)
        for _ in range(int(round((times[i] - times[i - 1]) / dt))):
            v = v + np.clip((c - v) * gain, -a_max * dt, a_max * dt)
        out.append(v.copy())
    return np.array(out)


def step_time(tau: float, a_max: float, v_step: float, dt: float, frac: float = STEP_FRACTION) -> float:
    """Time for the model to reach `frac` of a 0 -> v_step step, integrated at `dt`."""
    v, t, gain = 0.0, 0.0, (1.0 - math.exp(-dt / tau) if tau > 0 else 1.0)
    while v < frac * v_step and t < 60.0:
        v += float(np.clip((v_step - v) * gain, -a_max * dt, a_max * dt))
        t += dt
    return t


def velocity_fit(legs: dict[str, list[dict]], dt_fit: float = 0.01) -> dict:
    """Least squares over every logged tick of every leg (both horizontal axes)."""
    def sse(theta):
        tau, a = theta
        if tau < 0.02 or a < 0.1:
            return 1e12
        s = 0.0
        for leg in legs.values():
            times = [r["t"] for r in leg]
            meas = np.array([r["vel"][:2] for r in leg])
            pred = lag_response(leg[0]["vel"][:2], [r["cmd_vel"][:2] for r in leg], times, tau, a, dt_fit)
            s += float(((meas - pred) ** 2).sum())
        return s

    best = None
    for tau0 in (0.2, 0.5, 1.0):
        for a0 in (1.5, 3.0, 5.0):
            r = optimize.minimize(sse, [tau0, a0], method="Nelder-Mead", options={"xatol": 1e-5, "fatol": 1e-6})
            if best is None or r.fun < best.fun:
                best = r
    tau, a = (float(x) for x in best.x)
    n_ticks = sum(len(leg) for leg in legs.values())
    # the measured step statistic: per straight leg, time from the leg start to frac of its speed
    steps = []
    for name, leg in legs.items():
        cmd = np.array(leg[min(3, len(leg) - 1)]["cmd_vel"][:2])
        v_cmd = float(np.linalg.norm(cmd))
        if name == "settle":
            continue                              # the hover settle over the pad is not a step
        u = cmd / v_cmd
        along = [float(np.dot(r["vel"][:2], u)) for r in leg]
        t90 = next((r["t"] - leg[0]["t"] for r, va in zip(leg, along) if va >= STEP_FRACTION * v_cmd), None)
        steps.append({"leg": name, "v_cmd": round(v_cmd, 2), "t90_s": None if t90 is None else round(t90, 2),
                      "peak": round(max(along), 3), "overshoot": round(max(along) / v_cmd - 1.0, 3)})
    v_step = statistics.median(s["v_cmd"] for s in steps)
    return {"tau_s": tau, "a_max_mps2": a, "rms_mps": math.sqrt(best.fun / (2 * n_ticks)), "ticks": n_ticks,
            "legs": steps, "v_step": v_step}


# ---------------------------------------------------------------------------------------- 1c
LONE = "_0"                 # drone 0 landed alone in both W2.1 runs (README: "decentralised", no neighbour)
CAPTURE_SAMPLE_R = 3.0       # a hover sample counts from the first time the lander is this close to its pad
SAMPLE_S = 1.0               # the W2.1 state log period; the twin is sampled the same way


def landing_evidence(folder: Path = W21) -> dict:
    """Landing times (landing_times.json) and, from run2 (the procedure the runner flies now: centre,
    then LAND), the centring and ArduCopter-LAND times."""
    rows = json.loads((folder / "landing_times.json").read_text())
    run2 = [r for r in rows if r["run"] == "run2"]
    return {"rows": rows, "lone": [r for r in rows if r["drone"].endswith(LONE)],
            "centre_s": [r["centre_s"] for r in run2 if "centre_s" in r],
            "touch_s": [r["touch_s"] for r in run2 if "touch_s" in r],
            "touch_s_all": [r["touch_s"] for r in rows if "touch_s" in r]}


def hover_stats(dh: list[float]) -> dict:
    a = np.asarray(dh, float)
    return {"n": int(a.size), "mean_m": float(a.mean()), "rms_m": float(np.sqrt((a * a).mean())),
            "within_1m": float((a <= 1.0).mean())}


def hover_evidence(folder: Path = W21) -> dict:
    """Horizontal distance to the own pad of the lone lander, every state sample from its first
    arrival within CAPTURE_SAMPLE_R of the pad until the runner's hand-off (phase leaves AIR), and how
    far it descended meanwhile. The agent descends only within 1 m (agent.py, LANDING)."""
    out = {}
    for run_dir in sorted(folder.glob("run*")):
        states = [r for r in map(json.loads, (run_dir / "events.jsonl").read_text().splitlines())
                  if r.get("ev") == "state" and "drones" in r]
        name = next(n for n in states[0]["drones"] if n.endswith(LONE))
        pad = states[0]["drones"][name]["pos"]
        dh, z, t = [], [], []
        for r in states:
            d = r["drones"][name]
            if d["state"] != "LANDING" or d.get("phase") != "AIR":
                if dh:
                    break
                continue
            h = math.dist(d["pos"][:2], pad[:2])
            if dh or h < CAPTURE_SAMPLE_R:
                dh.append(h), z.append(d["pos"][2]), t.append(r["t"])
        out[run_dir.name] = {**hover_stats(dh), "descent_m": z[0] - z[-1], "descent_s": t[-1] - t[0]}
    return out


def twin_lone_landing(overrides: dict | None = None, seed: int = 3, sample_s: float = SAMPLE_S) -> dict:
    """One drone of the calibrated twin, put at its own hold point at the hold height in LANDING (as
    drone 0 in W2.1), flown by today's agent until it is on its pad. Returns the time and the same
    hover samples as `hover_evidence`."""
    from cdawn.twin.sim import Simulation
    sim = Simulation(SCENARIO, seed=seed, fleet=1, log_dir=False, overrides=overrides)
    name = next(iter(sim.vehicles))
    v, ag = sim.vehicles[name], sim.agents[name]
    hx, hy, _ = sim.air.hold_point(ag.sysid)
    z = ag._hold_z(np.array([hx, hy, v.pad[2]]), hx, hy, "hold", ag._look_r())
    v.on_ground, v.pos, v.vel, v.sortie_start = False, np.array([hx, hy, z]), np.zeros(3), sim.t
    ag.state = "LANDING"
    t0, next_sample, dh, zs, ts, t_hand = sim.t, sim.t, [], [], [], None
    while not v.on_ground and sim.t - t0 < 600.0:
        sim.step()
        if t_hand is None and "handoff_t" in v.extra:
            t_hand = sim.t - t0
        if sim.t >= next_sample - 1e-9:
            next_sample += sample_s
            h = math.dist(v.pos[:2], v.pad[:2])
            if t_hand is None and (dh or h < CAPTURE_SAMPLE_R):
                dh.append(h), zs.append(float(v.pos[2])), ts.append(sim.t)
    return {"landing_s": sim.t - t0, "landed": bool(v.on_ground), "cross_m": math.dist((hx, hy), v.pad[:2]),
            "hold_z_m": float(z), "handoff_s": t_hand, **(hover_stats(dh) if dh else {}),
            "descent_m": (zs[0] - zs[-1]) if zs else 0.0, "descent_s": (ts[-1] - ts[0]) if ts else 0.0}


def landing_block(sc, land: dict) -> dict:
    """vehicle.landing: the runner's hand-off geometry (mirrored from the `uavsim:` block, which the
    twin may not read) and the medians of the run2 centring and LAND times."""
    return {"handoff_m": sc.num("uavsim.land_handoff_m"), "capture_r_m": sc.num("uavsim.land_capture_r_m"),
            "centre_s": round(statistics.median(land["centre_s"]), 2),
            "autoland_s": round(statistics.median(land["touch_s"]), 2)}


WANDER_SIGMAS = [0.25, 0.5, 0.75, 1.0, 1.125, 1.25, 1.375, 1.5, 2.0]
WANDER_TAUS = [0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0]
WANDER_SEEDS = (1, 2, 3, 4, 5, 6)


def wander_fit(sc, land: dict, hover: dict, seeds=WANDER_SEEDS, sigmas=None, taus=None) -> dict:
    """Grid fit of `vehicle.hover_wander` (sigma_mps, tau_s): match, averaged over seeds, the three
    things the W2.1 lone lander shows over its pad (pooled over both runs): the mean distance to the
    pad, the share of samples within the agent's 1 m descent radius, and the time from first arrival
    to the hand-off (the stall). Each term is normalised by its measured value."""
    sigmas = sigmas or WANDER_SIGMAS
    taus = taus or WANDER_TAUS
    target_mean = statistics.mean(h["mean_m"] for h in hover.values())
    target_in = statistics.mean(h["within_1m"] for h in hover.values())
    target_desc = statistics.mean(h["descent_s"] for h in hover.values())
    lb = landing_block(sc, land)
    grid = []
    for s in sigmas:
        for tau in taus:
            ov = {"vehicle": {"hover_wander": {"sigma_mps": s, "tau_s": tau}, "landing": lb}}
            runs = [twin_lone_landing(ov, seed) for seed in seeds]
            ok = [r for r in runs if r["landed"] and "mean_m" in r]
            if len(ok) < len(runs):
                grid.append({"sigma_mps": s, "tau_s": tau, "cost": math.inf})
                continue
            m = statistics.mean(r["mean_m"] for r in ok)
            w = statistics.mean(r["within_1m"] for r in ok)
            dsc = statistics.mean(r["descent_s"] for r in ok)
            cost = (((m - target_mean) / target_mean) ** 2 + ((w - target_in) / target_in) ** 2
                    + ((dsc - target_desc) / target_desc) ** 2)
            grid.append({"sigma_mps": s, "tau_s": tau, "mean_m": m, "within_1m": w, "descent_s": dsc,
                         "cost": cost, "landing_s": statistics.mean(r["landing_s"] for r in ok),
                         "landing_s_range": [min(r["landing_s"] for r in ok), max(r["landing_s"] for r in ok)]})
    best = min(grid, key=lambda g: g["cost"])
    return {"best": best, "grid": grid, "target_mean_m": target_mean, "target_within_1m": target_in,
            "target_descent_s": target_desc, "seeds": list(seeds)}


def flown_scenario(run: str = "run2"):
    """The scenario the W2.1 run flew, rebuilt from git history and checked against the run's own
    provenance hash (events.jsonl: scenario_sha256). Searches the commits that touched the scenarios
    up to the one that added the evidence."""
    import subprocess
    import tempfile
    from cdawn.config.loader import Scenario  # noqa: F401  (type of the return value)
    events = (W21 / run / "events.jsonl").read_text().splitlines()
    want = next(json.loads(e)["scenario_sha256"] for e in events if '"provenance"' in e)
    added = subprocess.run(["git", "log", "--format=%H", "-1", "--", f"eval_results/uavsim_w21_20261116/{run}/events.jsonl"],
                           capture_output=True, text=True, cwd=ROOT, check=True).stdout.strip()
    commits = subprocess.run(["git", "log", "--format=%H", added, "--", "scenarios/"], capture_output=True, text=True,
                             cwd=ROOT, check=True).stdout.split()
    for c in [added, *commits]:
        d = Path(tempfile.mkdtemp())
        for f in ("forest_1km.yaml", f"{SCENARIO}.yaml"):
            (d / f).write_bytes(subprocess.run(["git", "show", f"{c}:scenarios/{f}"], capture_output=True, cwd=ROOT,
                                               check=True).stdout)
        sc = load_scenario(d / f"{SCENARIO}.yaml")
        if sc.sha256() == want:
            return c, sc
    raise LookupError(f"no commit's scenario hashes to {want}")


def twin_lone_landing_as_flown(seed: int, overrides: dict, run: str = "run2") -> dict:
    """The calibrated airframe flown by the agent configuration of the W2.1 run (its scenario from
    git, matched by hash). That scenario predates vehicle.response_tau_s: the agent then planned with
    no lag, so it is set to 0 for the agent only."""
    from cdawn.autonomy.agent import AgentConfig
    from cdawn.twin.sim import Simulation
    commit, old = flown_scenario(run)
    old = old.with_overrides({"vehicle": {"response_tau_s": 0.0}})
    sim = Simulation(SCENARIO, seed=seed, fleet=1, log_dir=False, overrides=overrides)
    name = next(iter(sim.vehicles))
    v, ag = sim.vehicles[name], sim.agents[name]
    ag.cfg = AgentConfig.from_scenario(old)
    hx, hy, _ = sim.air.hold_point(ag.sysid)
    z = ag._hold_z(np.array([hx, hy, v.pad[2]]), hx, hy, "hold", ag._look_r())
    v.on_ground, v.pos, v.vel = False, np.array([hx, hy, z]), np.zeros(3)
    ag.state = "LANDING"
    t0 = sim.t
    while not v.on_ground and sim.t - t0 < 600.0:
        sim.step()
    return {"seed": seed, "landing_s": sim.t - t0, "landed": bool(v.on_ground), "agent_from_commit": commit,
            "agent_a_max_mps2": ag.cfg.a_max}


def landing_attempts(sc) -> dict:
    """Brief B02 1c, the two models tried for the missing landing time (target: a lone landing of
    55-65 s, measured 57.2 and 60.7 s). Written to eval_results/w33cal_<date>/landing_attempts.json."""
    land, hover = landing_evidence(), hover_evidence()
    lb = landing_block(sc, land)
    only_handoff = [twin_lone_landing({"vehicle": {"landing": lb}}, s) for s in WANDER_SEEDS]
    fit = wander_fit(sc, land, hover)
    best = fit["best"]
    best_runs = [twin_lone_landing({"vehicle": {"landing": lb, "hover_wander":
                                                {"sigma_mps": best["sigma_mps"], "tau_s": best["tau_s"]}}}, s)
                 for s in WANDER_SEEDS]
    as_flown = [twin_lone_landing_as_flown(s, {"vehicle": {"landing": lb}}) for s in WANDER_SEEDS]
    return {"measured": {"lone_landing_s": [r["landing_to_disarm_s"] for r in land["lone"]], "hover": hover,
                         "centre_s": land["centre_s"], "autoland_s": land["touch_s"]},
            "landing_block": lb,
            "attempt_0_handoff_only": only_handoff,
            "attempt_1_ou_wander": {"fit": fit, "best_runs": best_runs},
            "attempt_2_agent_as_flown": as_flown}


# ---------------------------------------------------------------------------------------- output
def yaml_block(dec: dict, vel: dict, land: dict | None) -> str:
    rows = "\n".join(f"      - [{h:g}, {k}, {n}]" for h, k, n in ((r["h"], r["decoded"], r["frames"]) for r in dec["table"]))
    out = [
        "# uavsim_forest_500.yaml (brief B02 1a; 03 C12) - printed by tools/twin_calibration.py",
        "sensors:",
        "  rgb:",
        "    decode_calibration:",
        rows,
        f"    decode_min_px: {dec['min_px']}",
        "",
        "# forest_1km.yaml vehicle block (brief B02 1b) - printed by tools/twin_calibration.py",
        "vehicle:",
        f"  a_max_mps2: {vel['a_max_mps2']:.2f}",
        f"  response_tau_s: {vel['tau_s']:.3f}",
    ]
    if land:
        out += [f"  landing: {json.dumps(land)}"]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, help="write everything computed to this file")
    ap.add_argument("--landing-attempts", type=Path,
                    help="run the 1c landing models in the twin (a few minutes) and write them to this file")
    a = ap.parse_args(argv)
    if a.landing_attempts:
        res = landing_attempts(load_scenario(SCENARIO))
        a.landing_attempts.parent.mkdir(parents=True, exist_ok=True)
        a.landing_attempts.write_text(json.dumps(res, indent=1, default=float))
        for key in ("attempt_0_handoff_only", "attempt_2_agent_as_flown"):
            print(key, [round(r["landing_s"], 1) for r in res[key]])
        b = res["attempt_1_ou_wander"]
        print("attempt_1_ou_wander best", {k: b["fit"]["best"][k] for k in ("sigma_mps", "tau_s", "mean_m",
                                                                           "within_1m", "descent_s")},
              [round(r["landing_s"], 1) for r in b["best_runs"]])
        return 0
    sc = load_scenario(SCENARIO)
    dt_twin = sc.num("mission.sim_dt_s")

    ev = decode_evidence()
    dec = decode_fit(sc, ev)
    print("1a  decode, per frame, plate wholly in view; pooled over markers, speeds and offsets")
    print(f"    sources: {', '.join(ev['files'])}")
    print(f"    logistic: px50 {dec['px50']:.2f} px, slope {dec['slope']:.3f} px, lapse {dec['lapse']:.4f}, "
          f"deviance {dec['deviance']:.1f}; cap: no decode at or below {dec['min_px']} px")
    print("    | Height (m) | Plate (px) | Decoded / frames | Pooled | Row range | Logistic | Twin (capped) | Gate |")
    print("    |---|---|---|---|---|---|---|---|")
    for r in dec["table"]:
        print(f"    | {r['h']:g} | {r['plate_px']} | {r['decoded']} / {r['frames']} | {r['pooled']} | "
              f"{r['row_min']}-{r['row_max']} | {r['fit_p']} | {r['capped_p']} | {'ok' if r['gate_ok'] else 'FAIL'} |")

    vel = velocity_fit(velocity_evidence())
    t90_model = step_time(vel["tau_s"], vel["a_max_mps2"], vel["v_step"], dt_twin)
    print("\n1b  velocity response (W1.2, ArduCopter GUIDED velocity setpoints)")
    print(f"    fit over {vel['ticks']} ticks: tau {vel['tau_s']:.3f} s, a_max {vel['a_max_mps2']:.3f} m/s^2, "
          f"rms error {vel['rms_mps']:.3f} m/s")
    for s in vel["legs"]:
        print(f"    leg {s['leg']:6s}: {s['v_cmd']} m/s step, 90 % after {s['t90_s']} s, overshoot {s['overshoot'] * 100:.1f} %")
    print(f"    model at the twin's dt ({dt_twin} s): 90 % of {vel['v_step']} m/s after {t90_model:.2f} s")

    land = landing_evidence()
    print("\n1c  landing (W2.1, LANDING state -> disarm)")
    for r in land["lone"]:
        print(f"    lone lander {r['run']} {r['drone']}: {r['landing_to_disarm_s']} s")
    print(f"    centring {min(land['centre_s'])}-{max(land['centre_s'])} s, ArduCopter LAND "
          f"{min(land['touch_s'])}-{max(land['touch_s'])} s")

    print("\n" + yaml_block(dec, vel, None))
    if a.json:
        a.json.write_text(json.dumps({"decode": dec, "velocity": {**vel, "t90_model_s": t90_model},
                                      "landing": {k: v for k, v in land.items() if k != "rows"}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
