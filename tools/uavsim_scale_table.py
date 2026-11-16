#!/usr/bin/env python3
"""Table for B03 step 1 from `tools/uavsim_scale_test.py` outputs (any machine, no ROS 2).

    python tools/uavsim_scale_table.py eval_results/uavsim_scale_<date>/fleet*  [--json out.json]

Each folder holds the tool's `summary.json` and `bag_check.json`. One row per fleet size: the hold
window (all drones airborne, every camera decoded) in simulated and wall seconds, the real-time
factor, Gazebo server CPU, camera frames per drone, the wall time a 2400 s mission would take at
that factor, and the judged separation and longest airborne time.

A second table gives the measured factor by number of drones on their pads (07 D83: a drone on a pad
slows the simulator more than one in the air), from the once-per-simulated-second `clock` rows.
With `--fit`, an **estimate** below the tables: wall seconds per simulated second fitted as
a + b × airborne + c × on pads over every interval of every run given, and the prediction for each
`--predict airborne,on_pads` mix (for 00 §8 row 6: the conveyor's slots airborne, the rest on pads).
The fit is not a measurement and never enters the result tables (CLAUDE.md §3 rule 5).
"""

from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

MISSION_S = 2400.0        # B03 step 1: wall time for a 2400 s mission


def phase_rtf(events: Path) -> dict:
    """Real-time factor per phase (out / hold / home) from the tool's once-per-simulated-second
    `clock` rows: simulated seconds over wall seconds between the first and last row of the phase."""
    rows = [e for e in map(json.loads, events.open(encoding="utf-8")) if e.get("ev") == "clock"]
    out = {}
    for ph, g in itertools.groupby(rows, key=lambda r: r["phase"]):
        g = list(g)
        if len(g) > 2 and g[-1]["wall"] > g[0]["wall"]:
            out[ph] = round((g[-1]["t"] - g[0]["t"]) / (g[-1]["wall"] - g[0]["wall"]), 3)
    return out


def intervals(events: Path, fleet: int) -> list[tuple[int, int, float, float]]:
    """(airborne, on pads, simulated s, wall s) between consecutive `clock` rows."""
    rows = [e for e in map(json.loads, events.open(encoding="utf-8")) if e.get("ev") == "clock"]
    out = []
    for a, b in zip(rows, rows[1:]):
        ds, dw = b["t"] - a["t"], b["wall"] - a["wall"]
        if ds > 0 and dw > 0:
            out.append((a["airborne"], fleet - a["airborne"], ds, dw))
    return out


def fit(samples: list[tuple[int, int, float, float]]) -> tuple[list[float], float]:
    """Least squares wall/sim = a + b·airborne + c·on_pads, one equation per interval. Returns the
    coefficients and the largest residual of the per-(airborne, on pads) means."""
    m = [[0.0] * 3 for _ in range(3)]
    v = [0.0] * 3
    for air, pad, ds, dw in samples:
        x, y = (1.0, float(air), float(pad)), dw / ds
        for i in range(3):
            v[i] += x[i] * y
            for j in range(3):
                m[i][j] += x[i] * x[j]
    for i in range(3):                                  # Gauss-Jordan on the 3 x 3 normal equations
        piv = max(range(i, 3), key=lambda r: abs(m[r][i]))
        m[i], m[piv], v[i], v[piv] = m[piv], m[i], v[piv], v[i]
        for r in range(3):
            if r != i and m[i][i]:
                f = m[r][i] / m[i][i]
                m[r] = [m[r][k] - f * m[i][k] for k in range(3)]
                v[r] -= f * v[i]
    coef = [v[i] / m[i][i] for i in range(3)]
    groups: dict[tuple[int, int], list[float]] = {}
    for air, pad, ds, dw in samples:
        g = groups.setdefault((air, pad), [0.0, 0.0])
        g[0] += ds
        g[1] += dw
    worst = max(abs(w / s - (coef[0] + coef[1] * a + coef[2] * p)) for (a, p), (s, w) in groups.items())
    return coef, worst


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", type=Path)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--fit", action="store_true", help="print the fitted estimate below the tables")
    ap.add_argument("--predict", action="append", default=[], help="airborne,on_pads mix to predict (with --fit)")
    args = ap.parse_args()
    rows = []
    by_pad: dict[int, dict[int, list[float]]] = {}
    samples: list[tuple[int, int, float, float]] = []
    for d in args.runs:
        s = json.loads((d / "summary.json").read_text())
        b = json.loads((d / "bag_check.json").read_text()) if (d / "bag_check.json").exists() else {}
        h = s.get("hold") or {}
        fr = h.get("frames") or {}
        rec = [v["received"] for v in fr.values()]
        drop = [v["dropped"] for v in fr.values()]
        dec = [v["decoded"] for v in fr.values()]
        cp = b.get("closest_airborne_pair") or {}
        air = [v.get("airborne_s", 0) for v in b.get("vehicles", {}).values()]
        sim = h.get("sim_s")
        if (d / "events.jsonl").exists():
            iv = intervals(d / "events.jsonl", s["fleet"])
            samples += iv
            for _n_air, pad, ds, dw in iv:
                g = by_pad.setdefault(s["fleet"], {}).setdefault(pad, [0.0, 0.0])
                g[0] += ds
                g[1] += dw
        ph = phase_rtf(d / "events.jsonl") if (d / "events.jsonl").exists() else {}
        slow = min(ph.values()) if ph else None
        rows.append({
            "rtf_out": ph.get("out"), "rtf_home": ph.get("home"),
            "wall_h_for_2400_s_slowest_phase": round(MISSION_S / slow / 3600.0, 2) if slow else None,
            "run": d.name, "fleet": s["fleet"], "pass": s.get("pass"), "hold_sim_s": sim, "hold_wall_s": h.get("wall_s"),
            "rtf": h.get("rtf"), "gz_cores": (h.get("cpu") or {}).get("gz_cores"),
            "sitl_cores": (h.get("cpu") or {}).get("sitl_cores"), "tool_cores": (h.get("cpu") or {}).get("tool_cores"),
            "machine_busy_frac": (h.get("cpu") or {}).get("machine_busy_frac"),
            "frames_per_sim_s_min": round(min(rec) / sim, 2) if rec and sim else None,
            "frames_per_sim_s_mean": round(sum(rec) / len(rec) / sim, 2) if rec and sim else None,
            "frames_dropped": sum(drop) if drop else None, "frames_received": sum(rec) if rec else None,
            "frames_decoded": sum(dec) if dec else None,
            "wall_h_for_2400_s": round(MISSION_S / h["rtf"] / 3600.0, 2) if h.get("rtf") else None,
            "rtf_whole_run": s.get("rtf_whole_run"), "sim_s_total": s.get("sim_s_total"),
            "wall_s_total": s.get("wall_s_total"),
            "closest_airborne_m": None if cp.get("d_m") is None else round(cp["d_m"], 2),
            "longest_airborne_s": max(air) if air else None,
            "landed_in_place": len(s.get("landed_in_place", [])),
        })
    rows.sort(key=lambda r: r["fleet"])
    print("| Fleet | Hold: sim s / wall s | Real-time factor, hold (all airborne) | Real-time factor, take-offs / landings "
          "| Wall hours for a 2400 s mission: at the hold factor / at the slowest phase | Gazebo server (cores) "
          "| SITL, all (cores) | Our tool (cores) | Machine busy | Frames per drone per sim s (min / mean) "
          "| Frames received / dropped / decoded | Closest airborne pair (m) | Longest airborne (s) | Landed in place |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['fleet']} | {r['hold_sim_s']} / {r['hold_wall_s']} | **{r['rtf']}** | {r['rtf_out']} / {r['rtf_home']} "
              f"| {r['wall_h_for_2400_s']} / {r['wall_h_for_2400_s_slowest_phase']} "
              f"| {r['gz_cores']} | {r['sitl_cores']} | {r['tool_cores']} | {r['machine_busy_frac']} "
              f"| {r['frames_per_sim_s_min']} / {r['frames_per_sim_s_mean']} "
              f"| {r['frames_received']} / {r['frames_dropped']} / {r['frames_decoded']} "
              f"| {r['closest_airborne_m']} | {r['longest_airborne_s']} | {r['landed_in_place']} |")
    print()
    print("Real-time factor by number of drones on their pads (measured; simulated s / wall s over every")
    print("second spent with that many on pads, the rest airborne):")
    print()
    pads = sorted({p for f in by_pad.values() for p in f})
    print("| Fleet | " + " | ".join(f"{p} on pads" for p in pads) + " |")
    print("|---|" + "---|" * len(pads))
    for fl in sorted(by_pad):
        cells = []
        for p in pads:
            g = by_pad[fl].get(p)
            cells.append(f"{g[0] / g[1]:.3f} ({g[0]:.0f} s)" if g and g[0] >= 5 else "")
        print(f"| {fl} | " + " | ".join(cells) + " |")
    resp = {}
    for d in args.runs:
        if (d / "events.jsonl").exists():
            s = json.loads((d / "summary.json").read_text())
            for e in map(json.loads, (d / "events.jsonl").open(encoding="utf-8")):
                if e.get("ev") == "response":
                    resp.setdefault(s["fleet"], []).append(e)
    if resp:
        print()
        print("Command → first response (dead time, B02 review follow-up 4; measured, simulated s on each drone's")
        print("own clock, from the first setpoint of a new command to velocity 0.3 m/s toward it):")
        print()
        print("| Fleet | Commands | Median (s) | 90th percentile (s) | Max (s) | No response in 10 s | Median with ≥ 3/4 of the fleet airborne (s) |")
        print("|---|---|---|---|---|---|---|")
        for fl in sorted(resp):
            ds = sorted(e["delay_s"] for e in resp[fl] if e.get("delay_s") is not None)
            hi = sorted(e["delay_s"] for e in resp[fl] if e.get("delay_s") is not None and e["airborne"] * 4 >= fl * 3)
            q = lambda v, f: v[min(len(v) - 1, int(f * len(v)))] if v else None
            print(f"| {fl} | {len(resp[fl])} | {q(ds, 0.5)} | {q(ds, 0.9)} | {ds[-1] if ds else None} "
                  f"| {sum(1 for e in resp[fl] if e.get('timed_out'))} | {q(hi, 0.5)} |")
    out = {"fleets": rows, "responses": {fl: v for fl, v in resp.items()}, "by_pads": {fl: {p: {"sim_s": round(g[0], 2), "wall_s": round(g[1], 2),
                                                 "rtf": round(g[0] / g[1], 4)} for p, g in v.items()}
                                       for fl, v in by_pad.items()}}
    if args.fit and samples:
        coef, worst = fit(samples)
        print()
        print(f"ESTIMATE (fit, not a measurement): wall s per simulated s = {coef[0]:.3f} + {coef[1]:.3f} x airborne "
              f"+ {coef[2]:.3f} x on pads; largest residual of the group means {worst:.3f}; "
              f"{len(samples)} intervals from {len(rows)} run(s)")
        out["estimate_fit"] = {"a": coef[0], "b_airborne": coef[1], "c_on_pads": coef[2], "worst_residual": worst}
        for mix in args.predict:
            air, pad = (int(x) for x in mix.split(","))
            w = coef[0] + coef[1] * air + coef[2] * pad
            print(f"  estimate: {air} airborne + {pad} on pads -> factor {1 / w:.3f}; a {MISSION_S:.0f} s mission "
                  f"{MISSION_S * w / 3600.0:.2f} wall h")
            out["estimate_fit"].setdefault("predictions", []).append(
                {"airborne": air, "on_pads": pad, "rtf": 1 / w, "wall_h_2400_s": MISSION_S * w / 3600.0})
    if args.json:
        args.json.write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
