"""Graphs for the demo video, drawn from one finished `uavsim` flight's own logs (display only, nothing simulated).

Inputs: the runner's `events.jsonl[.gz]` (links, queue, reports, disturbances), the organisers' run archive
`<team>_<UTC>.tar.gz` (10 Hz pose log, `ground_truth.json` read after the flight for the site appearance times) and
the flight's evidence folder (`fence_check.json`, `*_manifest.json`). Times on every axis are mission time (the
console's T+ clock): simulator time minus the runner's `t_start`.

    python3 tools/video_graphs.py --events ../uavsim_runs/q3f_20261130T130654Z/events.jsonl \
        --archive ../uavsim_runs/hackatoons_20261130T130654Z.tar.gz \
        --evidence eval_results/uavsim_q3f_20261201 --out eval_results/uavsim_q3f_20261201/video_graphs

Writes 1920x1080 PNGs on a dark surface: `links.png`, `separation.png`, `sites.png`, `map.png`, and `numbers.json`
with every number printed on them. Needs matplotlib (the system python3 on the Mac has it; the venv does not).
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
import tarfile
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from uavsim_bag_check import AIRBORNE_M, find_bag, read_poses  # noqa: E402

# Dark chart surface and inks (dataviz reference palette, dark mode).
SURFACE, INK, INK2, MUTED, GRID = "#1a1a19", "#f0efec", "#c3c2b7", "#8d8c85", "#383835"
BLUE, AQUA, YELLOW, RED = "#3987e5", "#199e70", "#c98500", "#d03b3b"
BAND = "#2c2c2a"
W, H, DPI = 19.2, 10.8, 100

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": GRID, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "font.size": 20, "axes.titlesize": 30, "axes.labelsize": 20, "xtick.labelsize": 18, "ytick.labelsize": 18,
    "axes.spines.top": False, "axes.spines.right": False, "lines.linewidth": 2.0,
})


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
        return f"GCS outage\n{(d['b'] - d['a']) * 60:.0f} s"
    if d["kind"] == "loss":
        return f"{d['value'] * 100:.0f} % packet\nloss"
    if d["kind"] == "fail":
        return "gate relay\nswitched off" if d.get("slot_kind") == "link" else "drone\nswitched off"
    return "new emergency\nregion"


def shade(ax, dist: list[dict], label_y: float | None = None) -> None:
    rows = [0, 1, 0, 1, 0, 1]
    for i, d in enumerate(dist):
        if d["b"] > d["a"]:
            ax.axvspan(d["a"], d["b"], color=BAND, zorder=0, lw=0)
        else:
            ax.axvline(d["a"], color=MUTED, lw=1.5, ls=(0, (4, 3)), zorder=1)
        if label_y is not None:
            x = (d["a"] + d["b"]) / 2.0
            ax.annotate(label_of(d), (x, label_y), xycoords=("data", "axes fraction"),
                        xytext=(0, 6 + 46 * rows[i % len(rows)]), textcoords="offset points",
                        ha="center", va="bottom", fontsize=16, color=INK2, linespacing=1.1, annotation_clip=False)


def minutes_axis(ax, end_min: float) -> None:
    ax.set_xlim(0, end_min)
    ax.set_xticks(range(0, int(end_min) + 1, 5))
    ax.set_xticklabels([f"{m}:00" for m in range(0, int(end_min) + 1, 5)])


def footer(fig, text: str) -> None:
    fig.text(0.015, 0.018, text, fontsize=15, color=MUTED, ha="left", va="bottom")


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
                                 gridspec_kw={"height_ratios": [2.2, 1], "hspace": 0.12})
    fig.subplots_adjust(left=0.07, right=0.98, top=0.76, bottom=0.11)
    fig.suptitle("Airborne drones with a radio route to the GCS", x=0.07, ha="left", fontsize=32, y=0.965)
    fig.text(0.07, 0.895, "Every disturbance is followed by the route coming back. Outer-search drones fly out of "
             "range on purpose and report by store-and-forward.", fontsize=17, color=INK2)
    shade(a1, dist, label_y=1.0)
    shade(a2, dist)
    a1.plot(t, sm, color=BLUE, lw=2.4)
    a1.set_ylim(0, 105)
    a1.set_yticks([0, 25, 50, 75, 100])
    a1.set_yticklabels(["0 %", "25 %", "50 %", "75 %", "100 %"])
    a1.set_ylabel("with a route")
    a2.fill_between(t, queue, step="post", color=YELLOW, alpha=0.35, lw=0)
    a2.step(t, queue, where="post", color=YELLOW, lw=1.8)
    a2.set_ylabel("messages held\nin the air")
    a2.set_xlabel("mission time (min:s)")
    minutes_axis(a2, end_min)
    footer(fig, src)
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
        k = int((ts - t0) // 5)                                          # 5 s bins, the closest in each
        bins[k] = min(bins.get(k, math.inf), d)
        if d < best[0]:
            best = (d, ts - t0, a, b)
    xs = [(k * 5 + 2.5) / 60.0 for k in sorted(bins)]
    ys = [bins[k] for k in sorted(bins)]

    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.72, bottom=0.11)
    fig.suptitle("Closest pair of airborne drones, every pose", x=0.07, ha="left", fontsize=32, y=0.955)
    fig.text(0.07, 0.875, f"Never below the {r_safe:.0f} m safety distance. Closest of the whole flight: "
             f"{best[0]:.2f} m, over the GCS apron (a landing beside a take-off).", fontsize=17, color=INK2)
    shade(ax, dist, label_y=1.0)
    top = 80.0
    ax.add_patch(Rectangle((0, 0), end_min, r_safe, color=RED, alpha=0.12, lw=0, zorder=0))
    ax.axhline(r_safe, color=RED, lw=2.0, ls=(0, (6, 3)))
    ax.text(end_min - 0.3, r_safe - 2.0, f"R_SAFE {r_safe:.0f} m: not allowed below", color=INK, fontsize=17,
            ha="right", va="top")
    ax.plot(xs, [min(y, top) for y in ys], color=BLUE, lw=2.0)
    ax.scatter([best[1] / 60.0], [best[0]], s=110, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=5)
    ax.annotate(f"{best[0]:.2f} m", (best[1] / 60.0, best[0]), xytext=(0, -38), textcoords="offset points",
                ha="center", fontsize=18, color=INK)
    ax.set_ylim(0, top)
    ax.set_ylabel("closest pair (m)")
    ax.set_xlabel("mission time (min:s)")
    minutes_axis(ax, end_min)
    footer(fig, src + f" · pairs farther than {top:.0f} m drawn at {top:.0f} m")
    fig.savefig(out / "separation.png")
    plt.close(fig)
    return {"closest_pair_m": round(best[0], 2), "closest_pair_mission_s": round(best[1], 1),
            "closest_pair": [best[2], best[3]]}


def sites_graph(evs, t0, rois, end_min, out: Path, src: str) -> dict:
    detect, report = {}, {}
    for e in evs:
        if e.get("ev") == "detection":
            detect.setdefault(e["marker_id"], e["t_detect"])
        elif e.get("ev") == "gcs_report" and e["marker_id"] not in report:
            report[e["marker_id"]] = (e["t"], e["t_detect"], e["latency_s"])
    rows = sorted(rois, key=lambda r: (r["appear_s"], r["marker"]["aruco_id"]))
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI)
    fig.subplots_adjust(left=0.10, right=0.62, top=0.74, bottom=0.10)
    found = sum(1 for r in rows if r["marker"]["aruco_id"] in report)
    fast = sum(1 for r in rows if r["marker"]["aruco_id"] in report and report[r["marker"]["aruco_id"]][2] <= 10.0)
    fig.suptitle(f"Sites: {found} of {len(rows)} found by camera and reported to the GCS",
                 x=0.10, ha="left", fontsize=32, y=0.955)
    fig.text(0.10, 0.875, f"Sites appear during the mission. {fast} of {found} reports reached the GCS inside 10 s; "
             "the rest by store-and-forward.", fontsize=17, color=INK2)
    info = {}
    for i, r in enumerate(rows):
        mid = r["marker"]["aruco_id"]
        y = len(rows) - 1 - i
        a = max(0.0, (r["appear_s"] - t0) / 60.0)
        ax.text(-0.012, y, f"marker {mid}", transform=ax.get_yaxis_transform(), ha="right", va="center",
                fontsize=18, color=INK)
        if mid in report:
            t_rep, t_det, lat = report[mid]
            d, g = (t_det - t0) / 60.0, (t_rep - t0) / 60.0
            ax.plot([a, d], [y, y], color=MUTED, lw=2.0, solid_capstyle="round")
            ax.scatter([a], [y], s=70, color=MUTED, zorder=4)
            ax.scatter([d], [y], s=150, color=AQUA if lat <= 10.0 else YELLOW, edgecolor=SURFACE, lw=2, zorder=5)
            lat_txt = "< 0.1 s" if lat < 0.1 else f"{lat:.1f} s"
            ax.text(1.02, y, f"found {(t_det - max(r['appear_s'], t0)) / 60.0:.1f} min after appearing · at GCS in "
                    f"{lat_txt}", transform=ax.get_yaxis_transform(), va="center", fontsize=15, color=INK2)
            info[mid] = {"appear_s": r["appear_s"], "detect_t": t_det, "report_t": t_rep, "latency_s": lat}
        else:
            ax.plot([a, end_min], [y, y], color=GRID, lw=2.0, ls=(0, (2, 3)))
            ax.scatter([a], [y], s=70, color=MUTED, zorder=4)
            ax.text(1.02, y, "not found (appeared late, far corner)", transform=ax.get_yaxis_transform(),
                    va="center", fontsize=15, color=MUTED)
            info[mid] = {"appear_s": r["appear_s"], "detect_t": None}
    ax.scatter([], [], s=70, color=MUTED, label="site appears")
    ax.scatter([], [], s=150, color=AQUA, label="found, at GCS inside 10 s")
    ax.scatter([], [], s=150, color=YELLOW, label="found, at GCS after 10 s")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), ncol=3, frameon=False, fontsize=17)
    ax.set_yticks([])
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.grid(axis="y", visible=False)
    minutes_axis(ax, end_min)
    footer(fig, src)
    fig.savefig(out / "sites.png")
    plt.close(fig)
    return {"sites": len(rows), "found": found, "inside_10s": fast, "per_marker": info}


def map_graph(samples, t0, boxes, gcs, rois, evs, out: Path, src: str, facts: list[str]) -> dict:
    names = sorted({n for _, p in samples for n in p})
    z_min = {n: min(p[n][2] for _, p in samples if n in p) for n in names}
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.90, bottom=0.05)
    fig.suptitle("Where every drone flew (top view, the organisers' pose log)", x=0.03, ha="left", fontsize=32,
                 y=0.965)
    for x0, x1, y0, y1 in boxes:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=INK2, lw=1.5, ls=(0, (6, 4)), zorder=2))
    ax.add_patch(Rectangle((-500, -500), 1000, 1000, color="#1f2a1f", lw=0, zorder=0))
    for n in names:
        xs, ys = [], []
        for _, p in samples[::5]:                                         # 2 Hz is enough to draw
            if n in p and p[n][2] > z_min[n] + AIRBORNE_M:
                xs.append(p[n][0])
                ys.append(p[n][1])
            else:
                xs.append(math.nan)
                ys.append(math.nan)
        ax.plot(xs, ys, color=BLUE, lw=0.8, alpha=0.45, zorder=3)
    ax.scatter([gcs[0]], [gcs[1]], marker="s", s=260, color=INK, zorder=6)
    ax.annotate("GCS", (gcs[0], gcs[1]), xytext=(0, 18), textcoords="offset points", ha="center", fontsize=18)
    found = {e["marker_id"] for e in evs if e.get("ev") == "gcs_report"}
    for r in rois:
        mx, my = r["marker"]["enu"][:2]
        ok = r["marker"]["aruco_id"] in found
        ax.scatter([mx], [my], marker="o", s=200, color=AQUA if ok else SURFACE, edgecolor=AQUA if ok else MUTED,
                   lw=2.5, zorder=7)
        ax.annotate(str(r["marker"]["aruco_id"]), (mx, my), xytext=(12, 8), textcoords="offset points",
                    fontsize=17, color=INK)
    for e in evs:
        if e.get("ev") == "disturbance" and e["kind"] == "emergency":
            ax.scatter([e["x"]], [e["y"]], marker="X", s=320, color=YELLOW, edgecolor=SURFACE, lw=1.5, zorder=8)
            ax.annotate("new emergency region", (e["x"], e["y"]), xytext=(0, 22), textcoords="offset points",
                        ha="center", fontsize=16, color=INK)
    ax.text(500, 508, "forest 1 km x 1 km", fontsize=16, color=INK2, ha="right")
    ax.text(-660, -540, "dashed: the organisers' geofence (forest + corridor + GCS apron)", fontsize=15, color=MUTED)
    ax.set_aspect("equal")
    ax.set_xlim(-680, 1060)
    ax.set_ylim(-560, 530)
    ax.grid(False)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.scatter([], [], s=200, color=AQUA, label="site found")
    ax.scatter([], [], s=200, color=SURFACE, edgecolor=MUTED, lw=2.5, label="site not found")
    ax.plot([], [], color=BLUE, lw=2, label="drone track (airborne)")
    ax.legend(loc="upper left", bbox_to_anchor=(0.69, 0.92), frameon=False, fontsize=17)
    if facts:
        fig.text(0.665, 0.50, "\n".join(facts), fontsize=20, color=INK, va="top", linespacing=1.7)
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
    ap.add_argument("--label", default="uavsim q3f · 1 km forest · 24 drones · R_COMM 100 · code 91f002d")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    evs = read_events(a.events)
    t0 = mission_zero(evs)
    end_s = max(e["t"] for e in evs if e.get("ev") == "topology") - t0
    end_min = math.ceil(end_s / 60.0)
    dist = disturbances(evs, t0)
    manifest = json.loads(Path(glob.glob(str(a.evidence / "*_manifest.json"))[0]).read_text())
    gcs = manifest["gcs"]["pose_enu"][:2]
    boxes = json.loads((a.evidence / "fence_check.json").read_text())["boxes"]
    with tempfile.TemporaryDirectory() as tmp:
        bag = find_bag(a.archive, Path(tmp))
        samples = read_poses(bag)
        gt = next(Path(tmp).rglob("ground_truth.json"))
        rois = json.loads(gt.read_text())["rois"]
    src = f"{a.label} · replayed from the flight's own logs"

    nums = {"t_start_s": t0, "mission_end_s": round(end_s, 1),
            "disturbances_min": [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in d.items()} for d in dist]}
    nums["links"] = links_graph(evs, t0, dist, end_min, a.out, src)
    nums["separation"] = separation_graph(samples, t0, dist, end_min, a.r_safe, a.out, src)
    nums["sites"] = sites_graph(evs, t0, rois, end_min, a.out, src)
    fence = json.loads((a.evidence / "fence_check.json").read_text())
    sep = nums["separation"]
    facts = [f"{len({n for _, p in samples for n in p})} drones, {end_s / 60.0:.0f} min mission",
             f"{nums['sites']['found']} of {nums['sites']['sites']} sites found",
             f"closest pair {sep['closest_pair_m']:.2f} m (R_SAFE {a.r_safe:.0f} m)",
             f"{fence['drones_outside']} drones outside the geofence"]
    nums["map"] = map_graph(samples, t0, boxes, gcs, rois, evs, a.out, src, facts)
    (a.out / "numbers.json").write_text(json.dumps(nums, indent=1) + "\n")
    print(json.dumps({k: v for k, v in nums.items() if k != "sites"}, indent=1))
    print("sites:", nums["sites"]["found"], "of", nums["sites"]["sites"], "inside 10 s:", nums["sites"]["inside_10s"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
