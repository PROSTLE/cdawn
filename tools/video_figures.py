"""The two explainer figures for the demo video (shots 1 and 2), in the same style as `tools/video_graphs.py`.

`idea.png`: the relay line at four moments of one `uavsim` flight, read from the runner's own position log
(`events.jsonl[.gz]`, `state` events: the drones on a line station), with the ground station and the geofence.
`architecture.png`: the system diagram of report figure 1 (`docs/report/report_figures.py` `fig1`), redrawn at
1920x1080 with the fair-play boundary.

    python3 tools/video_figures.py --events eval_results/uavsim_q3h_20261202/events.jsonl.gz \
        --evidence eval_results/uavsim_q3h_20261202 --out eval_results/uavsim_q3h_20261202/video_graphs_dark --theme dark
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import video_graphs as vg  # noqa: E402

C = vg.C


# ---------------------------------------------------------------- shot 1: the idea
def line_snapshots(evs: list[dict], t0: float) -> tuple[int, list[tuple[float, list[tuple[float, float]]]]]:
    """Moments when every line station is held and the drones stand in a straight line."""
    n = next(e["n_slots"] for e in evs if e.get("ev") == "conveyor_schedule" and "n_slots" in e)
    snaps = []
    for e in evs:
        if e.get("ev") != "state" or "drones" not in e:
            continue
        line = sorted((v["slot"]["slot"], v["pos"][0], v["pos"][1]) for v in e["drones"].values()
                      if (v.get("slot") or {}).get("phase") == "station" and "slot" in v["slot"])
        if len(line) != n:
            continue
        p = np.array([(x, y) for _, x, y in line[1:]])
        c = p - p.mean(0)
        s = np.linalg.svd(c, compute_uv=False)
        if s[1] / math.sqrt(len(p)) < 4:                                  # straight: < 4 m rms off the line
            ang = math.degrees(math.atan2(p[-1, 1] - p[0, 1], p[-1, 0] - p[0, 0]))
            snaps.append((ang, e["t"] - t0, [(x, y) for _, x, y in line]))
    return n, snaps


def idea(evs, t0, boxes, gcs, standoff, out: Path, src: str) -> dict:
    n, snaps = line_snapshots(evs, t0)
    early = [s for s in snaps if s[1] < 25 * 60]                          # first sweep across the forest
    lo, hi = min(s[0] for s in early), max(s[0] for s in early)
    chosen = sorted({id(s): s for s in (min(early, key=lambda s: abs(s[0] - (lo + f * (hi - lo))))
                                        for f in (1.0, 0.64, 0.36, 0.0))}.values(), key=lambda s: s[1])
    fig = plt.figure(figsize=(vg.W, vg.H), dpi=vg.DPI)
    vg.heading(fig, "One relay line, swung like a clock hand",
               "Drones hold a straight radio chain from the ground station and sweep it across the forest.")
    ax = fig.add_axes([0.03, 0.08, 0.62, 0.76])
    ax.add_patch(Rectangle((-500, -500), 1000, 1000, color=C["forest"], lw=0, zorder=0))
    for x0, x1, y0, y1 in boxes:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=C["muted"], lw=1.4, ls=(0, (5, 4)), zorder=2))
    shades = [C["muted"], "#6f9fd8", "#4f8ddc", C["blue"]][-len(chosen):]
    for (_, t, pts), col in zip(chosen, shades):
        xs, ys = [gcs[0]] + [p[0] for p in pts], [gcs[1]] + [p[1] for p in pts]
        ax.plot(xs, ys, color=col, lw=2.4, zorder=3)
        ax.scatter(xs[1:], ys[1:], s=70, color=col, edgecolor=C["bg"], lw=1.2, zorder=4)
        ex, ey = xs[-1], ys[-1]
        ax.annotate(f"T+{t / 60:.0f} min", (ex, ey), xytext=(14, 0), textcoords="offset points", ha="left",
                    va="center", fontsize=18, color=C["ink"], zorder=6)
    ax.scatter([gcs[0]], [gcs[1]], marker="s", s=200, color=C["ink"], zorder=6)
    ax.annotate("Ground\nstation", (gcs[0], gcs[1]), xytext=(0, 18), textcoords="offset points", ha="center",
                fontsize=16, color=C["ink"])
    ax.set_aspect("equal")
    ax.set_xlim(-660, 560)
    ax.set_ylim(-530, 530)
    ax.axis("off")
    r_comm = next(e["value"] for e in evs if e.get("ev") == "param" and e.get("name") == "r_comm") if any(
        e.get("ev") == "param" and e.get("name") == "r_comm" for e in evs) else next(
        e["r_comm"] for e in evs if e.get("ev") == "topology")
    t_max = next((e["t_max_s"] / 60 for e in evs if "t_max_s" in e), 20.0)
    lx, ly = 0.70, 0.78
    fig.text(lx, ly, "Key", fontsize=17, fontweight="bold", color=C["ink2"])
    fig.lines.append(plt.Line2D([lx - 0.002, lx + 0.018], [ly - 0.043] * 2, color=C["blue"], lw=2.4,
                                marker="o", markersize=7, markevery=[1], transform=fig.transFigure))
    fig.text(lx + 0.025, ly - 0.05, "The line at one moment", fontsize=17, color=C["ink"])
    fig.lines.append(plt.Line2D([lx + 0.008], [ly - 0.093], marker="s", markersize=13, color=C["ink"], linestyle="",
                                transform=fig.transFigure))
    fig.text(lx + 0.025, ly - 0.10, "Ground station", fontsize=17, color=C["ink"])
    fig.lines.append(plt.Line2D([lx - 0.002, lx + 0.018], [ly - 0.143] * 2, color=C["muted"], lw=1.4, ls=(0, (5, 4)),
                                transform=fig.transFigure))
    fig.text(lx + 0.025, ly - 0.15, "Geofence", fontsize=17, color=C["ink"])
    facts = [(f"{standoff:.0f} m", "ground station to forest centre"), (f"{r_comm:.0f} m", "radio range of one drone"),
             (f"{n}", "drones hold the line at a time"), (f"{t_max:.0f} min", "battery each: drones take turns,\nthe line keeps going")]
    fy = ly - 0.26
    for i, (num, txt) in enumerate(facts):
        fig.text(lx, fy - 0.085 * i, num, fontsize=30, fontweight="bold", color=C["ink"])
        fig.text(lx + 0.10, fy - 0.085 * i + 0.004, txt, fontsize=17, color=C["ink2"], va="top" if "\n" in txt else "baseline",
                 linespacing=1.3)
    vg.footer(fig, src)
    fig.savefig(out / "idea.png")
    plt.close(fig)
    return {"line_drones": n, "snapshots_min": [round(s[1] / 60, 1) for s in chosen]}


# ---------------------------------------------------------------- shot 2: the architecture
def architecture(out: Path, src: str) -> None:
    fig = plt.figure(figsize=(vg.W, vg.H), dpi=vg.DPI)
    vg.heading(fig, "How the system is built",
               "Everything inside the blue line sees only its own camera, its own telemetry, the radio and the manifest.")
    ax = fig.add_axes([0.03, 0.07, 0.94, 0.76])
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 7.6)
    ax.axis("off")
    blue, grey, ink2 = C["blue"], C["muted"], C["ink2"]

    def box(x, y, w, h, title, lines=(), ec=blue, stack=False):
        if stack:
            for d in (0.16, 0.08):
                ax.add_patch(Rectangle((x + d, y - d), w, h, fc=C["bg"], ec=ec, lw=1.4, zorder=1))
        ax.add_patch(Rectangle((x, y), w, h, fc=C["bg"], ec=ec, lw=2.0, zorder=2))
        if lines:
            ax.text(x + w / 2, y + h - 0.28, title, ha="center", va="top", fontsize=22, fontweight="bold", color=C["ink"], zorder=3)
            ax.text(x + w / 2, y + (h - 0.7) / 2, "\n".join(lines), ha="center", va="center", fontsize=17, color=ink2,
                    linespacing=1.45, zorder=3)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=22, fontweight="bold", color=C["ink"], zorder=3)

    def arrow(a, b, both=True, dashed=False):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="<|-|>" if both else "-|>", mutation_scale=22, lw=1.8, color=ink2,
                                     ls=(0, (4, 3)) if dashed else "-", shrinkA=0, shrinkB=0, zorder=4))

    def txt(x, y, s, ha="center", va="center", c=None, fs=16):
        ax.text(x, y, s, ha=ha, va=va, fontsize=fs, color=c or ink2, linespacing=1.3, zorder=5)

    # Fair-play boundary.
    ax.add_patch(Rectangle((3.25, 2.25), 12.6, 3.45, fc=C["band"], ec=blue, lw=1.6, ls=(0, (6, 4)), zorder=0))
    txt(15.7, 5.42, "Fair-play boundary: own camera, own telemetry, radio, manifest", ha="right", c=blue, fs=17)
    box(0.1, 2.85, 2.5, 2.2, "Operator\nconsole", ec=grey)
    box(3.6, 2.6, 3.9, 2.55, "Ground control station", ("line designer and checks", "health and re-planning", "mission log"))
    box(8.35, 2.6, 3.1, 2.55, "Radio network", ("link model, routing", "retries", "store and forward"))
    box(12.25, 2.6, 3.2, 2.55, "UAV agent × 24", ("RGB camera", "marker detection", "clock slot, safety"), stack=True)
    box(3.6, 6.25, 3.9, 1.2, "Manifest, params.yaml", ("pads, R_COMM, R_SAFE, T_MAX",), ec=grey)
    box(3.6, 0.1, 3.9, 1.2, "Logs", ("mission.jsonl, images, events",), ec=grey)
    box(9.6, 0.1, 5.85, 1.2, "Flight simulator", ("uavsim: ArduPilot SITL + Gazebo   |   twin",), ec=grey)
    arrow((2.6, 3.95), (3.6, 3.95), dashed=True)
    txt(1.35, 2.55, "commands, status", fs=15)
    arrow((7.5, 3.95), (8.35, 3.95))
    txt(7.92, 4.3, "plans")
    txt(7.92, 3.6, "reports")
    arrow((11.45, 3.95), (12.25, 3.95))
    txt(11.85, 4.3, "packets")
    txt(11.85, 3.6, "images")
    arrow((5.55, 6.25), (5.55, 5.15), both=False, dashed=True)
    txt(5.75, 5.95, "read at start and on change", ha="left")
    arrow((5.55, 2.6), (5.55, 1.3), both=False, dashed=True)
    arrow((13.85, 2.44), (13.85, 1.3), dashed=True)
    txt(13.65, 1.85, "MAVLink setpoints and telemetry · ROS 2 camera frames", ha="right")
    # Key, bottom left.
    kx, ky = 0.12, 1.25
    for i, (kind, label) in enumerate([("blue", "C-DAWN software"), ("grey", "Outside it"),
                                       ("solid", "Through the radio model"), ("dash", "Local link")]):
        y = ky - 0.36 * i
        if kind in ("blue", "grey"):
            ax.add_patch(Rectangle((kx, y - 0.1), 0.42, 0.22, fc=C["bg"], ec=blue if kind == "blue" else grey, lw=2.0))
        else:
            ax.plot([kx, kx + 0.42], [y, y], color=ink2, lw=1.8, ls="-" if kind == "solid" else (0, (4, 3)))
        txt(kx + 0.6, y, label, ha="left", fs=15)
    vg.footer(fig, src)
    fig.savefig(out / "architecture.png")
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--events", type=Path, required=True)
    ap.add_argument("--evidence", type=Path, required=True, help="flight folder with fence_check.json and *_manifest.json")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--theme", choices=sorted(vg.THEMES), default="dark")
    ap.add_argument("--label", default="Organisers' simulator (uavsim), flight q3h on the hand-in code: 1 km forest, "
                                        "24 drones, 100 m radio range")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    vg.style(a.theme)
    evs = vg.read_events(a.events)
    t0 = vg.mission_zero(evs)
    boxes = json.loads((a.evidence / "fence_check.json").read_text())["boxes"]
    man = json.loads(next(a.evidence.glob("*_manifest.json")).read_text())
    gcs, standoff = man["gcs"]["pose_enu"][:2], man["gcs"]["distance_to_roi_m"]
    nums = idea(evs, t0, boxes, gcs, standoff, a.out, "Source: " + a.label + ". Line positions from the flight's own log.")
    architecture(a.out, "C-DAWN, the code handed in. The same agents run in the organisers' simulator and in our twin.")
    (a.out / "figures.json").write_text(json.dumps(nums, indent=1) + "\n")
    print(json.dumps(nums))
    return 0


if __name__ == "__main__":
    sys.exit(main())
