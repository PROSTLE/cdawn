"""Review check for brief B02 step 1b (not project code): is there a dead time in the W1.2 velocity
response? Reads eval_results/uavsim_w12_20261116/link.jsonl through tools/twin_calibration.py.

Run from the repository root:  python eval_results/b02_review_20261116/deadtime_fit.py
"""
import sys

import numpy as np
from scipy import optimize

sys.path.insert(0, "tools")
import twin_calibration as cal  # noqa: E402

legs = cal.velocity_evidence()
allr = [r for leg in legs.values() for r in leg]
t = np.array([r["t"] for r in allr])
meas = np.array([r["vel"][:2] for r in allr])
cmd = [r["cmd_vel"][:2] for r in allr]
tick = float(np.median(np.diff(t)))
print(f"{len(t)} ticks, {tick:.2f} s apart, longest gap {np.diff(t).max():.3f} s (the legs follow one another: one record)")


def shifted(cmds, times, delay):
    tt = np.array(times)
    return cmds if delay == 0 else [cmds[max(0, int(np.searchsorted(tt, x - delay + 1e-9, side="right")) - 1)] for x in times]


def sse_continuous(tau, a, delay):
    """The four legs and the settle as one record; the command reaches the airframe `delay` late."""
    grid = [round(x / tick) * tick for x in t - t[0]]
    return float(((meas - cal.lag_response(meas[0], shifted(cmd, list(t), delay), grid, tau, a, 0.01)) ** 2).sum())


def sse_per_leg(tau, a, delay):
    """The tool's treatment: every leg restarts from its first measured velocity, and a delayed
    command cannot reach back into the leg before."""
    s = 0.0
    for leg in legs.values():
        tl = [r["t"] for r in leg]
        c = shifted([r["cmd_vel"][:2] for r in leg], tl, delay)
        s += float(((np.array([r["vel"][:2] for r in leg]) - cal.lag_response(leg[0]["vel"][:2], c, tl, tau, a, 0.01)) ** 2).sum())
    return s


print("\nadopted model (tau 0.826 s, a 1.881 m/s^2, no delay): per leg SSE %.1f, one record SSE %.1f"
      % (sse_per_leg(0.826, 1.881, 0.0), sse_continuous(0.826, 1.881, 0.0)))
print("\none record, best lag and limit for each dead time (multiples of the log's tick):")
print("| Dead time (s) | tau (s) | a (m/s^2) | SSE | rms (m/s) | same parameters, per leg SSE |")
print("|---|---|---|---|---|---|")
for k in range(0, 5):
    d = k * tick
    best = min((optimize.minimize(lambda th: sse_continuous(th[0], th[1], d) if th[0] > 0.02 and th[1] > 0.1 else 1e12,
                                  [t0, a0], method="Nelder-Mead", options={"xatol": 1e-3, "fatol": 1e-3})
                for t0 in (0.1, 0.6) for a0 in (2.0, 3.5)), key=lambda r: r.fun)
    print("| %.2f | %.3f | %.3f | %.1f | %.3f | %.1f |" % (d, best.x[0], best.x[1], best.fun,
                                                          (best.fun / (2 * len(t))) ** 0.5, sse_per_leg(best.x[0], best.x[1], d)))

print("\nwith no model: when does the measured velocity follow a new command?")
for name in ("east", "north", "west", "pad"):
    leg = legs[name]
    c = np.array([r["cmd_vel"][:2] for r in leg])
    tt = np.array([r["t"] for r in leg]) - leg[0]["t"]
    u = c[3] / np.linalg.norm(c[3])
    along = np.array([r["vel"][:2] for r in leg]) @ u
    t10 = next(x for x, s in zip(tt, along) if s >= 0.1 * np.linalg.norm(c[3]))
    k = next(i for i in range(5, len(leg)) if np.linalg.norm(c[i]) < 0.98 * np.linalg.norm(c[3]))
    kd = next(i for i in range(k, len(leg)) if along[i] < along[k] - 0.25)
    print(f"  {name:5s}: 10 % of the step {t10:.2f} s after the new command; slow-down commanded at {tt[k]:.2f} s, "
          f"measured speed down 0.25 m/s at {tt[kd]:.2f} s")
