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
  1c  landing        eval_results/uavsim_w21_20261116/landing_times.json -> vehicle.landing.* (the
                     runner's hand-off); --landing flies the amended 1c check (07 D78)

Usage:
    python tools/twin_calibration.py                 # prints the YAML rows and the comparison tables
    python tools/twin_calibration.py --json out.json # also writes everything it computed
    python tools/twin_calibration.py --landing out.json  # the 1c lone landing in the twin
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


def step_time(tau: float, a_max: float, v_step: float, dt: float, frac: float = STEP_FRACTION,
              delay: float = 0.0) -> float:
    """Time for the model to reach `frac` of a 0 -> v_step step, integrated at `dt`; the command
    reaches the airframe `delay` after it is sent (07 D78)."""
    v, t, gain = 0.0, 0.0, (1.0 - math.exp(-dt / tau) if tau > 0 else 1.0)
    while v < frac * v_step and t < 60.0:
        c = v_step if t >= delay - 1e-9 else 0.0
        v += float(np.clip((c - v) * gain, -a_max * dt, a_max * dt))
        t += dt
    return t


def velocity_record(legs: dict[str, list[dict]]) -> dict:
    """The W1.2 flight as ONE continuous record (07 D78): the legs follow one another with no gap
    (longest 0.25 s, the log's tick), so a leg's first ticks still answer the previous leg's command.
    Fitting leg by leg, each restarted from its own first velocity, hides a dead time."""
    rows = sorted((r for leg in legs.values() for r in leg), key=lambda r: r["t"])
    t = [float(r["t"]) for r in rows]
    return {"t": t, "cmd": [tuple(map(float, r["cmd_vel"][:2])) for r in rows],
            "vel": [tuple(map(float, r["vel"][:2])) for r in rows],
            "longest_gap_s": max(b - a for a, b in zip(t, t[1:]))}


def delayed_response(v0, cmds, times, tau: float, a_max: float, delay: float, dt: float) -> list[tuple]:
    """`lag_response` with a command dead time: `cmds[i]`, sent at `times[i]` and held until the next
    one, reaches the airframe `delay` later. Until the first command arrives the airframe holds its
    initial velocity `v0` (W1.2 starts from a hover). Two horizontal axes, in plain floats (fast
    enough to fit). Returns the velocity at each time."""
    gain = 1.0 - math.exp(-dt / tau) if tau > 0 else 1.0
    lim = a_max * dt
    vx, vy = float(v0[0]), float(v0[1])
    out = [(vx, vy)]
    j = -1                                   # index of the command in effect at the airframe
    n_cmd = len(cmds)
    for i in range(1, len(times)):
        t_prev = times[i - 1]
        steps = int(round((times[i] - t_prev) / dt))
        for m in range(steps):
            u = t_prev + m * dt - delay       # the send time of what the airframe sees now
            while j + 1 < n_cmd and times[j + 1] <= u + 1e-9:
                j += 1
            cx, cy = cmds[j] if j >= 0 else (float(v0[0]), float(v0[1]))
            dx, dy = (cx - vx) * gain, (cy - vy) * gain
            vx += -lim if dx < -lim else (lim if dx > lim else dx)
            vy += -lim if dy < -lim else (lim if dy > lim else dy)
        out.append((vx, vy))
    return out


def record_sse(rec: dict, tau: float, a_max: float, delay: float, dt: float = 0.01) -> float:
    pred = delayed_response(rec["vel"][0], rec["cmd"], rec["t"], tau, a_max, delay, dt)
    return float(sum((mx - px) ** 2 + (my - py) ** 2 for (mx, my), (px, py) in zip(rec["vel"], pred)))


DELAY_STARTS = (0.0, 0.25, 0.5, 0.75)     # Nelder-Mead starts for the dead time (s); the log's tick is 0.25 s
TAU_STARTS = (0.05, 0.8)
DELAY_PROFILE = (0.0, 0.25, 0.4, 0.5, 0.55, 0.6, 0.7, 0.75, 1.0)   # s, reported beside the fit


def velocity_fit_record(legs: dict[str, list[dict]], dt_fit: float = 0.01) -> dict:
    """Least squares over the whole W1.2 record of three values: the lag `tau`, the per-axis limit
    `a_max` and the dead time `delay` (07 D78). The dead time is resolved to `dt_fit` (the model holds
    each command for whole substeps). Also returns the best fit with no dead time, for comparison."""
    rec = velocity_record(legs)

    def sse(theta, delay=None):
        tau, a = theta[0], theta[1]
        d = theta[2] if delay is None else delay
        if tau < 0.0 or a < 0.1 or d < 0.0 or d > 2.0:
            return 1e12
        return record_sse(rec, tau, a, d, dt_fit)

    opts = {"xatol": 1e-4, "fatol": 1e-4, "maxfev": 600}
    best = min((optimize.minimize(sse, [t0, 2.0, d0], method="Nelder-Mead", options=opts)
                for d0 in DELAY_STARTS for t0 in TAU_STARTS), key=lambda r: r.fun)
    nodelay = min((optimize.minimize(lambda th: sse(th, 0.0), [t0, 2.0], method="Nelder-Mead", options=opts)
                   for t0 in TAU_STARTS), key=lambda r: r.fun)
    tau, a, d = (float(x) for x in best.x)
    n = len(rec["t"])
    profile = []                              # how flat the optimum is: the best lag and limit at fixed dead times
    for dp in DELAY_PROFILE:
        r = optimize.minimize(lambda th: sse(th, dp), [tau, a], method="Nelder-Mead", options=opts)
        profile.append({"delay_s": dp, "tau_s": float(r.x[0]), "a_max_mps2": float(r.x[1]), "sse": float(r.fun)})
    return {"tau_s": max(tau, 0.0), "a_max_mps2": a, "delay_s": round(d / dt_fit) * dt_fit, "sse": float(best.fun),
            "rms_mps": math.sqrt(best.fun / (2 * n)), "ticks": n, "longest_gap_s": rec["longest_gap_s"],
            "no_delay": {"tau_s": float(nodelay.x[0]), "a_max_mps2": float(nodelay.x[1]), "sse": float(nodelay.fun)},
            "resolution_s": dt_fit, "profile": profile}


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
    return {"cross_m": math.dist((hx, hy), v.pad[:2]), "hold_z_m": float(z), **_fly_lone(sim, v, sample_s)}


def _fly_lone(sim, v, sample_s: float = SAMPLE_S) -> dict:
    """Step the twin until the lone lander is on its pad; the time and the hover samples (as
    `hover_evidence`: from the first arrival within CAPTURE_SAMPLE_R of the pad to the hand-off)."""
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
    return {"landing_s": sim.t - t0, "landed": bool(v.on_ground), "handoff_s": t_hand, **(hover_stats(dh) if dh else {}),
            "descent_m": (zs[0] - zs[-1]) if zs else 0.0, "descent_s": (ts[-1] - ts[0]) if ts else 0.0}


def landing_block(sc, land: dict) -> dict:
    """vehicle.landing: the runner's hand-off geometry (mirrored from the `uavsim:` block, which the
    twin may not read) and the medians of the run2 centring and LAND times."""
    return {"handoff_m": sc.num("uavsim.land_handoff_m"), "capture_r_m": sc.num("uavsim.land_capture_r_m"),
            "centre_s": round(statistics.median(land["centre_s"]), 2),
            "autoland_s": round(statistics.median(land["touch_s"]), 2)}


LANDING_SEEDS = (1, 2, 3, 4, 5, 6)
DELAY_SENSITIVITY = (0.0, 0.4, 0.5, 0.55, 0.6, 0.7, 0.8)   # s; reported beside the 1c check, never adopted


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


def twin_lone_landing_as_flown(seed: int, overrides: dict | None = None, run: str = "run2") -> dict:
    """The calibrated airframe flown by the agent configuration of the W2.1 run (its scenario from
    git, matched by hash). That scenario predates vehicle.response_tau_s and vehicle.response_delay_s:
    the agent then planned with no lag and no dead time, so both are 0 for the agent only."""
    from cdawn.autonomy.agent import AgentConfig
    from cdawn.twin.sim import Simulation
    commit, old = flown_scenario(run)
    old = old.with_overrides({"vehicle": {"response_tau_s": 0.0, "response_delay_s": 0.0}})
    sim = Simulation(SCENARIO, seed=seed, fleet=1, log_dir=False, overrides=overrides)
    name = next(iter(sim.vehicles))
    v, ag = sim.vehicles[name], sim.agents[name]
    ag.cfg = AgentConfig.from_scenario(old)
    hx, hy, _ = sim.air.hold_point(ag.sysid)
    z = ag._hold_z(np.array([hx, hy, v.pad[2]]), hx, hy, "hold", ag._look_r())
    v.on_ground, v.pos, v.vel = False, np.array([hx, hy, z]), np.zeros(3)
    ag.state = "LANDING"
    return {"seed": seed, **_fly_lone(sim, v), "agent_from_commit": commit, "agent_a_max_mps2": ag.cfg.a_max}


def landing_check(sc, seeds=LANDING_SEEDS) -> dict:
    """Brief B02 1c as amended by the review (07 D78): the W2.1 agent configuration
    (`twin_lone_landing_as_flown`) must land in 55-65 s on the calibrated twin (the scenario as it is:
    dead time, lag, limit and the measured hand-off `vehicle.landing`); today's agent is reported as
    it comes out. Measured: 57.2 and 60.7 s (W2.1, drone 0). The models tried before (a random hover
    wander; the agent as flown without a dead time) are in eval_results/w33cal_20261117/."""
    land, hover = landing_evidence(), hover_evidence()
    return {"measured": {"lone_landing_s": [r["landing_to_disarm_s"] for r in land["lone"]], "hover": hover,
                         "centre_s": land["centre_s"], "autoland_s": land["touch_s"]},
            "vehicle": {k: sc.get(f"vehicle.{k}") for k in ("response_delay_s", "response_tau_s", "a_max_mps2",
                                                             "landing")},
            "w21_agent": [twin_lone_landing_as_flown(s) for s in seeds],
            "todays_agent": [twin_lone_landing(None, s) for s in seeds],
            # how steep the landing time is in the dead time (same airframe otherwise; not a fit)
            "delay_sensitivity": [{"response_delay_s": d,
                                   "w21_agent_s": twin_lone_landing_as_flown(seeds[0], ov)["landing_s"],
                                   "todays_agent_s": twin_lone_landing(ov, seeds[0])["landing_s"]}
                                  for d in DELAY_SENSITIVITY for ov in [{"vehicle": {"response_delay_s": d}}]]}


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
        f"  response_delay_s: {vel['delay_s']:.2f}",
    ]
    if land:
        out += ["", "# uavsim_forest_500.yaml vehicle block (brief B02 1c)", "vehicle:", f"  landing: {json.dumps(land)}"]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, help="write everything computed to this file")
    ap.add_argument("--landing", type=Path,
                    help="fly the 1c lone landing in the twin (about a minute) and write it to this file")
    a = ap.parse_args(argv)
    if a.landing:
        res = landing_check(load_scenario(SCENARIO))
        a.landing.parent.mkdir(parents=True, exist_ok=True)
        a.landing.write_text(json.dumps(res, indent=1, default=float))
        print("measured lone landing (W2.1):", res["measured"]["lone_landing_s"], "s")
        for key in ("w21_agent", "todays_agent"):
            print(f"twin, {key}:", [round(r["landing_s"], 1) for r in res[key]], "s")
        for r in res["delay_sensitivity"]:
            print(f"  dead time {r['response_delay_s']:.2f} s: W2.1 agent {r['w21_agent_s']:.1f} s, "
                  f"today's agent {r['todays_agent_s']:.1f} s")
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

    legs = velocity_evidence()
    per_leg = velocity_fit(legs)                 # kept only for the measured 90 % statistic (07 D78)
    vel = {**velocity_fit_record(legs), "legs": per_leg["legs"], "v_step": per_leg["v_step"]}
    t90_model = step_time(vel["tau_s"], vel["a_max_mps2"], vel["v_step"], dt_twin, delay=vel["delay_s"])
    nd = vel["no_delay"]
    print("\n1b  velocity response (W1.2, ArduCopter GUIDED velocity setpoints), the flight as one record")
    print(f"    {vel['ticks']} ticks, longest gap {vel['longest_gap_s']:.3f} s; dead time {vel['delay_s']:.2f} s "
          f"(resolved to {vel['resolution_s']} s), tau {vel['tau_s']:.3f} s, a_max {vel['a_max_mps2']:.3f} m/s^2: "
          f"sum of squares {vel['sse']:.1f}, rms error {vel['rms_mps']:.3f} m/s")
    print(f"    best with no dead time: tau {nd['tau_s']:.3f} s, a_max {nd['a_max_mps2']:.3f} m/s^2, "
          f"sum of squares {nd['sse']:.1f}")
    print("    best lag and limit at fixed dead times: " + ", ".join(
        f"{r['delay_s']:.2f} s -> {r['sse']:.2f}" for r in vel["profile"]))
    for s in vel["legs"]:
        print(f"    leg {s['leg']:6s}: {s['v_cmd']} m/s step, 90 % after {s['t90_s']} s, overshoot {s['overshoot'] * 100:.1f} %")
    print(f"    model at the twin's dt ({dt_twin} s): 90 % of {vel['v_step']} m/s after {t90_model:.2f} s")

    land = landing_evidence()
    print("\n1c  landing (W2.1, LANDING state -> disarm)")
    for r in land["lone"]:
        print(f"    lone lander {r['run']} {r['drone']}: {r['landing_to_disarm_s']} s")
    print(f"    centring {min(land['centre_s'])}-{max(land['centre_s'])} s, ArduCopter LAND "
          f"{min(land['touch_s'])}-{max(land['touch_s'])} s")

    print("\n" + yaml_block(dec, vel, landing_block(sc, land)))
    if a.json:
        a.json.write_text(json.dumps({"decode": dec, "velocity": {**vel, "t90_model_s": t90_model},
                                      "landing": {k: v for k, v in land.items() if k != "rows"}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
