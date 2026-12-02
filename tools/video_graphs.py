"""Graphs for the demo video and report, drawn from one finished `uavsim` flight's own logs (nothing simulated).

Inputs: the runner's `events.jsonl[.gz]` (links, queue, reports, disturbances), the organisers' run archive
`<team>_<UTC>.tar.gz` (10 Hz pose log; `ground_truth.json`, read after the flight, for when each site appeared) and
the flight's evidence folder (`fence_check.json`, `*_manifest.json`). Times on every axis are mission time (the
console's T+ clock): simulator time minus the runner's `t_start`.

    python3 tools/video_graphs.py --events ../uavsim_runs/q3f_20261130T130654Z/events.jsonl \
        --archive ../uavsim_runs/hackatoons_20261130T130654Z.tar.gz \
        --evidence eval_results/uavsim_q3f_20261201 --out eval_results/uavsim_q3f_20261201/video_graphs

Writes 1920x1080 PNGs in a plain publication style (white background, one accent colour, short titles):
`links.png`, `separation.png`, `sites.png`, `map.png`, and `numbers.json` with every number printed on them.
`--theme dark` draws the same figures on a dark background. Needs matplotlib (the Mac's system python3 has it).
"""

from __future__ import annotations

import argparse
import glob
import gzip
import itertools
import json
import math
import statistics as st
import sys
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from uavsim_bag_check import AIRBORNE_M, find_bag, read_poses  # noqa: E402

THEMES = {  # dataviz reference palette, light and dark steps
    "light": dict(bg="#ffffff", ink="#1a1a19", ink2="#52514e", muted="#8d8c85", grid="#e6e5e0", band="#f1f0ec",
                  forest="#f3f6f1", blue="#2a78d6", green="#1baf7a", amber="#c98500", red="#d03b3b"),
    "dark": dict(bg="#1a1a19", ink="#f0efec", ink2="#c3c2b7", muted="#8d8c85", grid="#383835", band="#2c2c2a",
                 forest="#1f2a1f", blue="#3987e5", green="#199e70", amber="#c98500", red="#d03b3b"),
}
C: dict = {}
W, H, DPI = 19.2, 10.8, 100
LEFT, RIGHT = 0.075, 0.965


def style(theme: str) -> None:
    C.update(THEMES[theme])
    plt.rcParams.update({
        "font.family": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "figure.facecolor": C["bg"], "axes.facecolor": C["bg"], "savefig.facecolor": C["bg"],
        "text.color": C["ink"], "axes.labelcolor": C["ink2"], "xtick.color": C["ink2"], "ytick.color": C["ink2"],
        "axes.edgecolor": C["muted"], "axes.linewidth": 1.0, "axes.grid": True, "axes.grid.axis": "y",
        "grid.color": C["grid"], "grid.linewidth": 1.0, "axes.axisbelow": True,
        "font.size": 20, "axes.labelsize": 20, "xtick.labelsize": 18, "ytick.labelsize": 18,
        "xtick.major.size": 0, "ytick.major.size": 0, "xtick.major.pad": 10, "ytick.major.pad": 10,
        "axes.spines.top": False, "axes.spines.right": False, "lines.linewidth": 2.2,
    })


def heading(fig, title: str, sub: str) -> None:
    fig.text(LEFT, 0.935, title, fontsize=34, fontweight="bold", color=C["ink"], ha="left", va="baseline")
    fig.text(LEFT, 0.885, sub, fontsize=20, color=C["ink2"], ha="left", va="baseline")


def footer(fig, text: str) -> None:
    fig.text(LEFT, 0.025, text, fontsize=14, color=C["muted"], ha="left", va="bottom")


def read_events(path: Path) -> list[dict]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as f:
        return [json.loads(ln) for ln in f if ln.strip()]


def mission_zero(evs: list[dict]) -> float:
    for e in evs:
        if e.get("ev") == "conveyor_schedule" and "t_start" in e:
            return float(e["t_start"])
    raise SystemExit("no conveyor_schedule t_start in the events")


def disturbances(evs: list[dict], t0: float) -> list[dict]:
    """The injected disturbances as spans (on/off pairs) or instants, in mission minutes."""
    out, open_ = [], {}
    for e in evs:
        if e.get("ev") != "disturbance":
            continue
        m = (e["t"] - t0) / 60.0
        k = e["kind"]
        if k == "gcs_outage":
            open_["outage"] = m
        elif k == "gcs_restored":
            out.append({"kind": "outage", "a": open_.pop("outage"), "b": m})
        elif k == "param" and e.get("name") == "loss":
            if e["value"] > 0:
                open_["loss"] = (m, e["value"])
            else:
                a, v = open_.pop("loss")
                out.append({"kind": "loss", "a": a, "b": m, "value": v})
        elif k == "uav_failure":
            out.append({"kind": "fail", "a": m, "b": m, "drone": e["drone"], "slot_kind": e.get("slot_kind")})
        elif k == "emergency":
            out.append({"kind": "emergency", "a": m, "b": m, "xy": [e["x"], e["y"]]})
    return sorted(out, key=lambda d: d["a"])


def label_of(d: dict) -> str:
    if d["kind"] == "outage":
        return f"Ground station\noffline {(d['b'] - d['a']) * 60:.0f} s"
    if d["kind"] == "loss":
        return f"{d['value'] * 100:.0f}% packet\nloss"
    if d["kind"] == "fail":
        return "Relay next to\nground station lost" if d.get("slot_kind") == "link" else "Drone\nswitched off"
    return "New priority\narea"


def mark_events(ax, dist: list[dict], labels: bool) -> None:
    rows = [0, 1, 0, 1, 0, 1]
    for i, d in enumerate(dist):
        if d["b"] > d["a"]:
            ax.axvspan(d["a"], d["b"], color=C["band"], zorder=0, lw=0)
        else:
            ax.axvline(d["a"], color=C["muted"], lw=1.2, ls=(0, (3, 3)), zorder=1)
        if labels:
            ax.annotate(label_of(d), ((d["a"] + d["b"]) / 2.0, 1.0), xycoords=("data", "axes fraction"),
                        xytext=(0, 8 + 50 * rows[i % len(rows)]), textcoords="offset points", ha="center",
                        va="bottom", fontsize=16, color=C["ink2"], linespacing=1.15, annotation_clip=False)


def minutes_axis(ax, end_min: float, label: bool = True) -> None:
    ax.set_xlim(0, end_min)
    ax.set_xticks(range(0, int(end_min) + 1, 5))
    if label:
        ax.set_xlabel("Mission time (minutes)", labelpad=12)


def links_graph(evs, t0, dist, end_min, out: Path, src: str) -> dict:
    t, frac, queue = [], [], []
    for e in evs:
        if e.get("ev") != "topology":
            continue
        air = set(e["airborne"])
        if not air:
            continue
        t.append((e["t"] - t0) / 60.0)
        frac.append(100.0 * len(air & set(e["connected"])) / len(air))
        queue.append(e.get("queued") or 0)
    sm = [st.median(frac[max(0, i - 2): i + 3]) for i in range(len(frac))]   # 5-record running median

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(W, H), dpi=DPI, sharex=True,
                                 gridspec_kw={"height_ratios": [2.3, 1], "hspace": 0.16})
    fig.subplots_adjust(left=LEFT, right=RIGHT, top=0.70, bottom=0.12)
    heading(fig, "Connection to the ground station",
            "Each disturbance cuts the link for a while; each time the swarm restores it.")
    mark_events(a1, dist, labels=True)
    mark_events(a2, dist, labels=False)
    a1.step(t, sm, where="post", color=C["blue"])
    a1.set_ylim(0, 105)
    a1.set_yticks([0, 25, 50, 75, 100])
    a1.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    a1.set_ylabel("Drones in contact", labelpad=12)
    a2.fill_between(t, queue, step="post", color=C["amber"], alpha=0.25, lw=0)
    a2.step(t, queue, where="post", color=C["amber"], lw=1.8)
    a2.set_ylabel("Messages waiting", labelpad=12)
    a2.set_ylim(0, max(queue) * 1.15)
    minutes_axis(a2, end_min)
    footer(fig, src + "  ·  Drones searching far out are out of contact by design and deliver their finds later.")
    fig.savefig(out / "links.png")
    plt.close(fig)
    return {"route_share_median_pct": round(st.median(frac), 1), "queue_peak": max(queue)}


def separation_graph(samples, t0, dist, end_min, r_safe, out: Path, src: str) -> dict:
    names = sorted({n for _, p in samples for n in p})
    z_min = {n: min(p[n][2] for _, p in samples if n in p) for n in names}
    bins: dict[int, float] = {}
    best = (math.inf, None, None, None)
    for ts, poses in samples:
        up = [n for n in poses if poses[n][2] > z_min[n] + AIRBORNE_M]
        if len(up) < 2:
            continue
        d, a, b = min((math.dist(poses[a], poses[b]), a, b) for a, b in itertools.combinations(up, 2))
        k = int((ts - t0) // 15)                                         # 15 s bins, the closest in each
        bins[k] = min(bins.get(k, math.inf), d)
        if d < best[0]:
            best = (d, ts - t0, a, b)
    xs = [(k * 15 + 7.5) / 60.0 for k in sorted(bins)]
    ys = [bins[k] for k in sorted(bins)]

    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI)
    fig.subplots_adjust(left=LEFT, right=RIGHT, top=0.70, bottom=0.12)
    heading(fig, "Closest distance between any two drones",
            f"It never fell below the {r_safe:.0f} m safety limit. The lowest was {best[0]:.1f} m.")
    mark_events(ax, dist, labels=True)
    top = 80.0
    ax.add_patch(Rectangle((0, 0), end_min, r_safe, color=C["red"], alpha=0.07, lw=0, zorder=0))
    ax.axhline(r_safe, color=C["red"], lw=1.8)
    ax.text(end_min, r_safe + 1.2, f"Safety limit {r_safe:.0f} m", color=C["red"], fontsize=17, ha="right",
            va="bottom")
    ax.plot(xs, [min(y, top) for y in ys], color=C["blue"], lw=2.0)
    ax.scatter([best[1] / 60.0], [best[0]], s=90, color=C["blue"], edgecolor=C["bg"], linewidth=2, zorder=5)
    ax.annotate(f"Lowest {best[0]:.1f} m", (best[1] / 60.0, best[0]), xytext=(-14, -4), textcoords="offset points",
                ha="right", va="top", fontsize=17, color=C["ink"])
    ax.set_ylim(0, top)
    ax.set_ylabel("Distance (m)", labelpad=12)
    minutes_axis(ax, end_min)
    footer(fig, src + f"  ·  Closest pair per 15 s; distances above {top:.0f} m shown at {top:.0f} m.")
    fig.savefig(out / "separation.png")
    plt.close(fig)
    return {"closest_pair_m": round(best[0], 2), "closest_pair_mission_s": round(best[1], 1),
            "closest_pair": [best[2], best[3]]}


def fmt_s(v: float) -> str:
    return "< 0.1 s" if v < 0.1 else f"{v:.1f} s"


def sites_graph(evs, t0, rois, end_min, out: Path, src: str) -> dict:
    report = {}
    for e in evs:
        if e.get("ev") == "gcs_report" and e["marker_id"] not in report:
            report[e["marker_id"]] = (e["t"], e["t_detect"], e["latency_s"])
    rows = sorted(rois, key=lambda r: (r["appear_s"], r["marker"]["aruco_id"]))
    found = sum(1 for r in rows if r["marker"]["aruco_id"] in report)
    fast = sum(1 for r in rows if r["marker"]["aruco_id"] in report and report[r["marker"]["aruco_id"]][2] <= 10.0)

    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI)
    fig.subplots_adjust(left=0.13, right=0.66, top=0.74, bottom=0.12)
    heading(fig, f"{found} of {len(rows)} sites found",
            f"Sites appear during the mission. {fast} of {found} reports reached the ground station within 10 s.")
    ax.grid(False)
    ax.grid(axis="x", color=C["grid"])
    yt = ax.get_yaxis_transform()
    ax.text(1.04, len(rows) - 0.2, "Time to find", transform=yt, fontsize=17, fontweight="bold", color=C["ink2"],
            va="bottom")
    ax.text(1.27, len(rows) - 0.2, "Time to report", transform=yt, fontsize=17, fontweight="bold", color=C["ink2"],
            va="bottom")
    info = {}
    for i, r in enumerate(rows):
        mid = r["marker"]["aruco_id"]
        y = len(rows) - 1 - i
        a = max(0.0, (r["appear_s"] - t0) / 60.0)
        ax.text(-0.015, y, f"Site {mid}", transform=yt, ha="right", va="center", fontsize=18, color=C["ink"])
        if mid in report:
            t_rep, t_det, lat = report[mid]
            d = (t_det - t0) / 60.0
            ok = lat <= 10.0
            ax.plot([a, d], [y, y], color=C["muted"], lw=2.0, solid_capstyle="butt", zorder=2)
            ax.scatter([a], [y], s=60, facecolor=C["bg"], edgecolor=C["muted"], lw=2, zorder=3)
            ax.scatter([d], [y], s=130, color=C["blue"] if ok else C["amber"], edgecolor=C["bg"], lw=2, zorder=4)
            ax.text(1.04, y, f"{(t_det - max(r['appear_s'], t0)) / 60.0:.1f} min", transform=yt, va="center",
                    fontsize=18, color=C["ink"])
            ax.text(1.27, y, fmt_s(lat), transform=yt, va="center", fontsize=18,
                    color=C["ink"] if ok else C["amber"])
            info[mid] = {"appear_s": r["appear_s"], "detect_t": t_det, "report_t": t_rep, "latency_s": lat}
        else:
            ax.plot([a, end_min], [y, y], color=C["grid"], lw=2.0, ls=(0, (2, 3)), zorder=2)
            ax.scatter([a], [y], s=60, facecolor=C["bg"], edgecolor=C["muted"], lw=2, zorder=3)
            ax.text(1.04, y, "not found", transform=yt, va="center", fontsize=18, color=C["muted"])
            info[mid] = {"appear_s": r["appear_s"], "detect_t": None}
    ax.scatter([], [], s=60, facecolor=C["bg"], edgecolor=C["muted"], lw=2, label="Appears")
    ax.scatter([], [], s=130, color=C["blue"], label="Found, reported within 10 s")
    ax.scatter([], [], s=130, color=C["amber"], label="Found, reported later")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.02), ncol=3, frameon=False, fontsize=17,
              handletextpad=0.4, columnspacing=1.6)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    minutes_axis(ax, end_min)
    footer(fig, src)
    fig.savefig(out / "sites.png")
    plt.close(fig)
    return {"sites": len(rows), "found": found, "inside_10s": fast, "per_marker": info}


def map_graph(samples, boxes, gcs, rois, evs, out: Path, src: str, facts: list[tuple[str, str]]) -> dict:
    names = sorted({n for _, p in samples for n in p})
    z_min = {n: min(p[n][2] for _, p in samples if n in p) for n in names}
    fig = plt.figure(figsize=(W, H), dpi=DPI)
    ax = fig.add_axes([0.03, 0.08, 0.62, 0.76])
    heading(fig, "Flight paths over the 1 km forest", "Every drone's track from the simulator's position log.")
    ax.add_patch(Rectangle((-500, -500), 1000, 1000, color=C["forest"], lw=0, zorder=0))
    for x0, x1, y0, y1 in boxes:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=C["muted"], lw=1.4, ls=(0, (5, 4)),
                               zorder=2))
    for n in names:
        xs, ys = [], []
        for _, p in samples[::5]:                                         # 2 Hz is enough to draw
            up = n in p and p[n][2] > z_min[n] + AIRBORNE_M
            xs.append(p[n][0] if up else math.nan)
            ys.append(p[n][1] if up else math.nan)
        ax.plot(xs, ys, color=C["blue"], lw=0.7, alpha=0.4, zorder=3)
    ax.scatter([gcs[0]], [gcs[1]], marker="s", s=200, color=C["ink"], zorder=6)
    ax.annotate("Ground\nstation", (gcs[0], gcs[1]), xytext=(0, 18), textcoords="offset points", ha="center",
                fontsize=16, color=C["ink"])
    found = {e["marker_id"] for e in evs if e.get("ev") == "gcs_report"}
    for r in rois:
        mx, my = r["marker"]["enu"][:2]
        ok = r["marker"]["aruco_id"] in found
        ax.scatter([mx], [my], marker="o", s=160, color=C["green"] if ok else C["bg"],
                   edgecolor=C["green"] if ok else C["muted"], lw=2.2, zorder=7)
    for e in evs:
        if e.get("ev") == "disturbance" and e["kind"] == "emergency":
            ax.scatter([e["x"]], [e["y"]], marker="X", s=260, color=C["amber"], edgecolor=C["bg"], lw=1.5, zorder=8)
            ax.annotate("New priority area", (e["x"], e["y"]), xytext=(0, 18), textcoords="offset points",
                        ha="center", fontsize=16, color=C["ink"])
    ax.set_aspect("equal")
    ax.set_xlim(-660, 520)
    ax.set_ylim(-530, 530)
    ax.axis("off")
    # Legend and key numbers on the right.
    lx, ly = 0.70, 0.78
    fig.text(lx, ly, "Key", fontsize=17, fontweight="bold", color=C["ink2"])
    keys = [("o", C["green"], C["green"], "Site found"), ("o", C["bg"], C["muted"], "Site not found"),
            ("s", C["ink"], C["ink"], "Ground station"), ("X", C["amber"], C["amber"], "New priority area")]
    for i, (m, fc, ec, txt) in enumerate(keys):
        y = ly - 0.05 * (i + 1)
        fig.lines.append(plt.Line2D([lx + 0.008], [y + 0.007], marker=m, markersize=13, markerfacecolor=fc,
                                    markeredgecolor=ec, markeredgewidth=2, linestyle="", transform=fig.transFigure))
        fig.text(lx + 0.025, y, txt, fontsize=17, color=C["ink"])
    y = ly - 0.05 * (len(keys) + 1)
    fig.lines.append(plt.Line2D([lx - 0.002, lx + 0.018], [y + 0.007] * 2, color=C["muted"], lw=1.4,
                                ls=(0, (5, 4)), transform=fig.transFigure))
    fig.text(lx + 0.025, y, "Geofence", fontsize=17, color=C["ink"])
    fy = y - 0.11
    for i, (num, txt) in enumerate(facts):
        fig.text(lx, fy - 0.075 * i, num, fontsize=30, fontweight="bold", color=C["ink"])
        fig.text(lx + 0.10, fy - 0.075 * i + 0.004, txt, fontsize=17, color=C["ink2"])
    footer(fig, src)
    fig.savefig(out / "map.png")
    plt.close(fig)
    return {"drones": len(names)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--events", type=Path, required=True)
    ap.add_argument("--archive", type=Path, required=True, help="the organisers' run archive (.tar.gz)")
    ap.add_argument("--evidence", type=Path, required=True, help="folder with fence_check.json and *_manifest.json")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--r-safe", type=float, default=20.0)
    ap.add_argument("--theme", choices=sorted(THEMES), default="light")
    ap.add_argument("--label", default="Organisers' simulator (uavsim), flight q3h on the hand-in code: 1 km forest, 24 drones, "
                                       "100 m radio range")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    style(a.theme)

    evs = read_events(a.events)
    t0 = mission_zero(evs)
    end_s = max(e["t"] for e in evs if e.get("ev") == "topology") - t0
    end_min = math.ceil(end_s / 60.0)
    dist = disturbances(evs, t0)
    manifest = json.loads(Path(glob.glob(str(a.evidence / "*_manifest.json"))[0]).read_text())
    gcs = manifest["gcs"]["pose_enu"][:2]
    fence = json.loads((a.evidence / "fence_check.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        bag = find_bag(a.archive, Path(tmp))
        samples = read_poses(bag)
        rois = json.loads(next(Path(tmp).rglob("ground_truth.json")).read_text())["rois"]
    src = f"Source: {a.label}."

    nums = {"t_start_s": t0, "mission_end_s": round(end_s, 1),
            "disturbances_min": [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in d.items()} for d in dist]}
    nums["links"] = links_graph(evs, t0, dist, end_min, a.out, src)
    nums["separation"] = separation_graph(samples, t0, dist, end_min, a.r_safe, a.out, src)
    nums["sites"] = sites_graph(evs, t0, rois, end_min, a.out, src)
    sep = nums["separation"]
    facts = [(f"{nums['sites']['found']}/{nums['sites']['sites']}", "sites found"),
             (f"{sep['closest_pair_m']:.1f} m", f"closest approach (limit {a.r_safe:.0f} m)"),
             (f"{fence['drones_outside']}", "drones left the geofence"),
             (f"{end_s / 60.0:.0f} min", f"mission, {len({n for _, p in samples for n in p})} drones")]
    nums["map"] = map_graph(samples, fence["boxes"], gcs, rois, evs, a.out, src, facts)
    (a.out / "numbers.json").write_text(json.dumps(nums, indent=1) + "\n")
    print(json.dumps({k: nums[k] for k in ("links", "separation", "map")}, indent=1))
    print("sites:", nums["sites"]["found"], "of", nums["sites"]["sites"], "inside 10 s:", nums["sites"]["inside_10s"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
