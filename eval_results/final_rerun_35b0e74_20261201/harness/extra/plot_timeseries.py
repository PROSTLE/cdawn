"""Template §10 plots (twin) from one flight's kept logs: trajectories (top view), connectivity to the GCS over time,
sites found over time. Disturbance times (the record's `schedule_flown`) are marked on every plot.

    python plot_timeseries.py <record.json> <run dir> <out dir>

Sources, all written by the twin during the flight (no re-simulation):
- trajectories: positions in the drones' `telemetry` messages received at the GCS (`mission_log/mission.jsonl`,
  the organisers' format), i.e. what the GCS knew, placed at send time (delivery minus latency, so store-and-forward
  fixes fall in order); the line is broken where the GCS heard nothing from a drone for over 5 s.
- connectivity: `topology` events in `events.jsonl` (`airborne`, and `connected` = airborne with a route to the GCS).
- sites found: `report` records in `mission_log/mission.jsonl` (the GCS decides the site is found), marker-plate sites
  only (`marker_id` >= 0; the twin's emergency survivor has no plate, eval_results/emergency_diag_20261130); sites
  present = `appear_s` of the marker-plate sites in `judge.jsonl` (the twin's truth).
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

INK, INK2, GRID, BG = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
BLUE, ORANGE, RED = "#2a78d6", "#eb6834", "#c0392b"
GAP = 5.0
POS = re.compile(r"at \(([-\d.]+), ([-\d.]+), ([-\d.]+)\)")


def jl(p):
    with open(p, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def disturbances(rec):
    out = []
    for s in rec.get("schedule_flown") or []:
        c = s.get("cmd")
        if c == "fail":
            lab = "drone switched off" + (f" ({s['role']})" if s.get("role") not in (None, "any") else "")
        elif c == "set_param":
            lab = f"{s.get('name')} = {s.get('value'):g}"
        elif c == "gcs_outage":
            lab = "GCS radio " + ("off" if s.get("on") else "back")
        elif c == "emergency":
            lab = "emergency marked"
        else:
            lab = c
        out.append((float(s["t"]), lab))
    lost = [e.get("drone") for e in rec.get("dist_events") or []
            if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure"]
    return out, lost


def style(ax):
    ax.set_facecolor(BG)
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=9)


def mark(ax, dist, ymax):
    seen = {}
    for t, lab in dist:
        key = (round(t), lab)
        if key in seen:
            seen[key] += 1
            continue
        seen[key] = 1
    k = 0
    for (t, lab), n in sorted(seen.items()):
        ax.axvline(t, color=RED, lw=1.2, ls=":", zorder=1)
        txt = lab if n == 1 else f"{n} x {lab}"
        ax.text(t + 15, ymax * (0.97 - 0.07 * (k % 4)), f"{txt} ({t:.0f} s)", color=RED, fontsize=8, va="top")
        k += 1


def main():
    rec_p, run, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    rec = json.loads(rec_p.read_text())
    tag = rec["tag"]
    world = "1 km" if rec["scenario"].endswith("1000") else "500 m"
    title = (f"Twin, {world}, fleet {rec['fleet']}, R_COMM {rec['R_COMM']:g} m, seed {rec['seed']}, "
             f"profile {rec['profile']}")
    dist, lost = disturbances(rec)
    ml = list(jl(run / "mission_log" / "mission.jsonl"))
    out.mkdir(parents=True, exist_ok=True)
    tend = rec.get("metrics", {}).get("duration_s") or max(r["sim_time"] for r in ml)

    # 1. trajectories (top view)
    tracks = defaultdict(list)
    for r in ml:
        if r["kind"] == "comms" and r.get("type") == "telemetry":
            m = POS.search(r.get("summary", ""))
            if m:
                # position at sending (delivery time minus latency): store-and-forward delivers late
                tracks[r["vehicle"]].append((r["sim_time"] - (r.get("latency_s") or 0.0), float(m[1]), float(m[2])))
    sites = [s for s in jl(run / "judge.jsonl") if s.get("ev") == "site_layout" and s.get("marker_id", -1) >= 0]
    found = {r["marker_id"]: r for r in ml if r["kind"] == "report" and r.get("marker_id", -1) >= 0}
    fig, ax = plt.subplots(figsize=(8, 8), dpi=150)
    fig.patch.set_facecolor(BG); style(ax)
    fx0, fx1, fy0, fy1 = rec["fence_box"]
    ax.plot([fx0, fx1, fx1, fx0, fx0], [fy0, fy0, fy1, fy1, fy0], color=INK2, lw=1, ls="--", label="geofence")
    for v, pts in tracks.items():
        pts.sort()
        xs, ys, last = [], [], None
        for tt, x, y in pts:                      # break the line where the GCS heard nothing for over GAP s
            if last is not None and tt - last > GAP:
                xs.append(float("nan")); ys.append(float("nan"))
            xs.append(x); ys.append(y); last = tt
        c, lw, a = (RED, 1.3, 0.95) if v in lost else (BLUE, 0.6, 0.45)
        ax.plot(xs, ys, color=c, lw=lw, alpha=a)
        if v in lost:
            ax.plot(pts[-1][1], pts[-1][2], "x", color=RED, ms=9, mew=2)
    ax.plot([], [], color=BLUE, lw=1.2, label="drone track (telemetry heard at the GCS; gaps > 5 s left blank)")
    if lost:
        ax.plot([], [], color=RED, lw=1.3, marker="x", ms=8, label="drone switched off (x = last fix)")
    sx = [s["xy"][0] for s in sites]; sy = [s["xy"][1] for s in sites]
    fm = [s["marker_id"] in found for s in sites]
    ax.scatter([x for x, f in zip(sx, fm) if f], [y for y, f in zip(sy, fm) if f], s=70, color=ORANGE,
               edgecolor=BG, lw=1.5, zorder=5, label="marker-plate site, reported")
    if not all(fm):
        ax.scatter([x for x, f in zip(sx, fm) if not f], [y for y, f in zip(sy, fm) if not f], s=70,
                   facecolor="none", edgecolor=ORANGE, lw=1.5, zorder=5, label="marker-plate site, not reported")
    for s in sites:
        ax.annotate(str(s["marker_id"]), s["xy"], xytext=(5, 5), textcoords="offset points", fontsize=8, color=INK2)
    ax.set_aspect("equal")
    ax.set_xlabel("x east (m)", color=INK2, fontsize=9); ax.set_ylabel("y north (m)", color=INK2, fontsize=9)
    ax.set_title("Trajectories, top view\n" + title, color=INK, fontsize=10, loc="left")
    dtxt = "; ".join(sorted({f"{lab} at {t:.0f} s" for t, lab in dist})) or "none"
    ax.text(0.0, -0.09, "Disturbances: " + dtxt, transform=ax.transAxes, fontsize=8, color=RED, va="top", wrap=True)
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.13), ncol=2, frameon=False, fontsize=8, labelcolor=INK2)
    fig.tight_layout()
    fig.savefig(out / f"{tag}_trajectories.png", facecolor=BG, bbox_inches="tight"); plt.close(fig)

    # 2. connectivity to the GCS over time
    topo = [e for e in jl(run / "events.jsonl") if e.get("ev") == "topology"]
    t = [e["t"] for e in topo]
    air = [len(e["airborne"]) for e in topo]
    con = [len(e["connected"]) for e in topo]
    fig, ax = plt.subplots(figsize=(11, 4.2), dpi=150)
    fig.patch.set_facecolor(BG); style(ax)
    ax.step(t, air, where="post", color=INK2, lw=1.5, label="airborne drones")
    ax.step(t, con, where="post", color=BLUE, lw=2, label="airborne with a route to the GCS")
    ymax = max(air + [1]) * 1.25
    ax.set_ylim(0, ymax); ax.set_xlim(0, tend)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    mark(ax, dist, ymax)
    share = rec.get("metrics", {}).get("connectivity")
    ax.set_title("Connectivity to the GCS over time" + (f" (route to the mast over the flight {share:.3f})"
                 if share is not None else "") + "\n" + title, color=INK, fontsize=10, loc="left")
    ax.set_xlabel("simulated time (s)", color=INK2, fontsize=9); ax.set_ylabel("drones", color=INK2, fontsize=9)
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.16), ncol=2, frameon=False, fontsize=8, labelcolor=INK2)
    fig.tight_layout()
    fig.savefig(out / f"{tag}_connectivity.png", facecolor=BG); plt.close(fig)

    # 3. sites found over time
    app = sorted(s["appear_s"] for s in sites)
    rep = sorted(r["sim_time"] for r in found.values())
    fig, ax = plt.subplots(figsize=(11, 4.2), dpi=150)
    fig.patch.set_facecolor(BG); style(ax)
    ax.step([0] + app + [tend], [0] + list(range(1, len(app) + 1)) + [len(app)], where="post", color=INK2, lw=1.5,
            label="marker-plate sites present (twin truth)")
    ax.step([0] + rep + [tend], [0] + list(range(1, len(rep) + 1)) + [len(rep)], where="post", color=ORANGE, lw=2,
            label="sites reported at the GCS")
    ymax = len(sites) * 1.3 + 0.5
    ax.set_ylim(0, ymax); ax.set_xlim(0, tend)
    mark(ax, dist, ymax)
    m = rec.get("metrics", {})
    ax.set_title(f"Sites found over time ({len(rep)} of {len(sites)} marker-plate sites; {m.get('in_deadline')} "
                 f"reports inside 10 s)\n" + title, color=INK, fontsize=10, loc="left")
    ax.set_xlabel("simulated time (s)", color=INK2, fontsize=9); ax.set_ylabel("sites", color=INK2, fontsize=9)
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.16), ncol=2, frameon=False, fontsize=8, labelcolor=INK2)
    fig.tight_layout()
    fig.savefig(out / f"{tag}_sites.png", facecolor=BG); plt.close(fig)
    print(tag, "tracks", len(tracks), "topology", len(topo), "reports", len(rep), "of", len(sites))


if __name__ == "__main__":
    main()
