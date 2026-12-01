"""Report figures in the same plain publication style as tools/video_graphs.py (white background, one accent colour,
short left-aligned titles, a source line). Every mark comes from a logged run; nothing is drawn by hand.

    python3 docs/report/report_figures.py            (from the repository root; needs matplotlib)

Writes docs/report/figures/:
  fig3_line_snapshots.png   the relay line at four moments, from uavsim flight q3f's own position log (events.jsonl.gz)
  fig4_robustness.png       twin, 1 km: reports inside 10 s and route to the GCS against 0-3 simultaneous failures
  fig_safety_separation.png twin (160 flights, 91f002d) and every 1 km uavsim flight: closest pair against R_SAFE
  fig_innovation_vs_frontier.png  twin, 1 km: our line against our earlier frontier design, same seeds
"""
from __future__ import annotations

import csv, gzip, json, math, statistics as st, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "tools"))
import video_graphs as vg  # noqa: E402  (style, palette, heading/footer helpers)

OUT = ROOT / "docs/report/figures"
Q3F = ROOT / "eval_results/uavsim_q3f_20261201"
W, H, DPI = 12.0, 6.75, 160
C = vg.C


def style():
    vg.style("light")
    plt.rcParams.update({"font.size": 13, "axes.labelsize": 13, "xtick.labelsize": 12, "ytick.labelsize": 12,
                         "lines.linewidth": 2.0, "xtick.major.pad": 6, "ytick.major.pad": 6})


def heading(fig, title, sub, left=0.075):
    fig.text(left, 0.94, title, fontsize=21, fontweight="bold", color=C["ink"], ha="left", va="baseline")
    fig.text(left, 0.895, sub, fontsize=13, color=C["ink2"], ha="left", va="baseline")


def footer(fig, text, left=0.075):
    fig.text(left, 0.02, text, fontsize=10, color=C["muted"], ha="left", va="bottom")


# ------------------------------------------------------------------ figure 3: the line, from q3f's own log
def fig_line():
    manifest = json.loads(next(Q3F.glob("*_manifest.json")).read_text())
    evs = [json.loads(l) for l in gzip.open(Q3F / "events.jsonl.gz", "rt") if l.strip()]
    t0 = vg.mission_zero(evs)
    snaps = []                      # (mission s, [(slot, x, y)], ...) for states with the whole line on station
    every = []                      # every on-station position (the area the line passed over)
    n_slots = next(e["n_slots"] for e in evs if e.get("ev") == "conveyor_schedule" and "n_slots" in e)
    for e in evs:
        if e.get("ev") != "state" or "drones" not in e:
            continue
        line = [(v["slot"]["slot"], v["pos"][0], v["pos"][1]) for v in e["drones"].values()
                if (v.get("slot") or {}).get("phase") == "station" and "slot" in v["slot"]]
        every += [(x, y) for _, x, y in line]
        if len(line) == n_slots and e["t"] - t0 < 890:            # before the first drone is switched off (900 s)
            line.sort()
            tip = line[-1]
            ang = math.degrees(math.atan2(tip[2] - line[0][2], tip[1] - line[0][1]))
            ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            off = max(abs(-(x - line[0][1]) * uy + (y - line[0][2]) * ux) for _, x, y in line)
            if off < 12:                                           # a settled, straight line (not mid-step)
                snaps.append((e["t"] - t0, ang, line))
    # four moments spread over the sweep: the extremes of the tip's angle and two between
    snaps.sort(key=lambda s: s[1])
    pick = [snaps[0], snaps[len(snaps) // 3], snaps[2 * len(snaps) // 3], snaps[-1]]
    pick.sort(key=lambda s: s[0])

    gcs = manifest.get("gcs", {})
    style()
    fig = plt.figure(figsize=(W, H * 1.12), dpi=DPI)
    ax = fig.add_axes([0.075, 0.12, 0.6, 0.74])
    ax.add_patch(Rectangle((-500, -500), 1000, 1000, fc=C["forest"], ec="none", zorder=0))
    fence_x = [-500, 500, 500, -500, -500, -600, -600, -630, -630, -600, -600, -500]
    fence_y = [-500, -500, 500, 500, 500, 500, 21, 21, -21, -21, -500, -500]
    ax.plot(fence_x, fence_y, color=C["muted"], lw=1.0, ls=(0, (4, 3)), zorder=1)
    xs, ys = zip(*every)
    ax.scatter(xs, ys, s=2, color=C["blue"], alpha=0.035, lw=0, zorder=1)
    shades = ["#9cc3ee", "#5f9fe2", "#2a78d6", "#1a4f93"]
    for (tm, _, line), col in zip(pick, shades):
        px = [-615.0] + [x for _, x, _ in line]
        py = [0.0] + [y for _, _, y in line]
        ax.plot(px, py, color=col, lw=1.6, zorder=3)
        ax.scatter([x for _, x, _ in line], [y for _, _, y in line], s=34, color=col, edgecolor="white", lw=0.8, zorder=4)
        ax.text(line[-1][1] + 14, line[-1][2], f"T+{int(tm // 60)}:{int(tm % 60):02d}", fontsize=11, color=col,
                va="center", ha="left", fontweight="bold", zorder=5)
    ax.add_patch(Rectangle((-630, -21), 30, 42, fc=C["ink"], ec="none", zorder=5))
    ax.annotate("Ground station\nand 24 pads", xy=(-630, -10), xytext=(-735, -170), fontsize=10.5, color=C["ink"], ha="left",
                va="top", arrowprops=dict(arrowstyle="-", color=C["ink2"], lw=0.8))
    ax.set_xlim(-740, 560); ax.set_ylim(-530, 530); ax.set_aspect("equal")
    ax.grid(False)
    ax.set_xlabel("East (m)"); ax.set_ylabel("North (m)")
    for s_ in ("left", "bottom"):
        ax.spines[s_].set_color(C["grid"])
    # side panel: what the reader should take from it, all from the schedule
    sched = json.JSONDecoder().raw_decode(next(Q3F.glob("*_schedule.txt")).read_text())[0]
    k = fig.add_axes([0.70, 0.12, 0.28, 0.74]); k.axis("off")
    rows = [(f"{sched['n_slots']}", "drones in the line"), (f"{sched['relay_spacing_fraction'] * 100:.0f} m", "between neighbours (R_COMM 100 m)"),
            (f"{sched['period_s']:.0f} s", "between rotation steps"), (f"{sched['covered_fraction'] * 100:.0f} %", "of the forest under the line's cameras"),
            (f"{sched['fleet_needed']} of 24", "drones keep the line flying;\nthe rest search beyond it")]
    for i, (big, small) in enumerate(rows):
        y = 0.92 - i * 0.16
        k.text(0.0, y, big, fontsize=22, fontweight="bold", color=C["ink"], va="baseline")
        k.text(0.0, y - 0.06, small, fontsize=11, color=C["ink2"], va="baseline", wrap=True)
    k.plot([0, 0.3], [0.08, 0.08], color=C["muted"], lw=1.0, ls=(0, (4, 3)))
    k.text(0.34, 0.08, "organisers' geofence", fontsize=10.5, color=C["ink2"], va="center")
    k.scatter([0.15], [0.01], s=40, color=C["blue"], alpha=0.25, lw=0)
    k.text(0.34, 0.01, "everywhere the line flew", fontsize=10.5, color=C["ink2"], va="center")
    k.set_xlim(0, 1); k.set_ylim(-0.05, 1)
    heading(fig, "The relay line sweeps the forest about the ground station",
            "Positions of the line's drones at four moments, logged in flight. Each drone is a relay and a camera.")
    footer(fig, "Source: organisers' simulator (uavsim), flight q3f, code 91f002d: 1 km forest, 24 drones, R_COMM 100 m. "
                "Before any drone was switched off.")
    fig.savefig(OUT / "fig3_line_snapshots.png"); plt.close(fig)
    return [round(p[0], 1) for p in pick]


# ------------------------------------------------------------------ figure 4: robustness against failures (twin)
def fig_robustness():
    rows = list(csv.DictReader(open(ROOT / "eval_results/final_91f_20261130/robustness.csv")))
    style()
    fig, axs = plt.subplots(1, 2, figsize=(W, H), dpi=DPI)
    fig.subplots_adjust(left=0.075, right=0.97, top=0.78, bottom=0.15, wspace=0.28)
    for ax, (key, title, scale, unit) in zip(axs, [("in_deadline", "Reports at the ground station within 10 s (of 10)", 1, ""),
                                                   ("connectivity", "Airborne time with a route to the ground station", 100, "%")]):
        for rc, col, lab in (("100.0", C["blue"], "R_COMM 100 m"), ("50.0", C["muted"], "R_COMM 50 m")):
            r = [x for x in rows if x["R_COMM"] == rc]
            f = [int(x["failures"]) for x in r]
            m = [float(x[key + "_mean"]) * scale for x in r]
            s = [float(x[key + "_std"]) * scale for x in r]
            ax.errorbar(f, m, yerr=s, color=col, marker="o", ms=7, capsize=4, lw=2, label=lab)
            ax.text(3.12, m[-1], f"{m[-1]:.1f}{unit}", color=col, va="center", fontsize=11, fontweight="bold")
        ax.set_title(title, fontsize=13, loc="left", color=C["ink"], pad=10)
        ax.set_xticks([0, 1, 2, 3]); ax.set_xlabel("Drones switched off at once")
        ax.set_xlim(-0.2, 3.6)
    axs[0].set_ylim(0, 10); axs[1].set_ylim(50, 100)
    axs[1].yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    axs[0].legend(frameon=False, loc="lower left", fontsize=11)
    heading(fig, "Losing drones costs report speed, never sites",
            "All 10 sites were found in every one of the 80 flights below. Mean ± std over 10 seeds per point.")
    footer(fig, "Source: our twin simulator, code 91f002d, 1 km forest, 24 drones (eval_results/final_91f_20261130/).")
    fig.savefig(OUT / "fig4_robustness_failures.png"); plt.close(fig)


# ------------------------------------------------------------------ safety: closest pair, every flight
UAVSIM = [  # (flight, closest airborne pair m, R_SAFE, code) from each flight's judged pose log
    ("q3f", 23.49, 20, "91f002d"), ("B2", 23.14, 20, "518649d"), ("A", 24.94, 20, "5439ba7"), ("0c", 24.95, 20, "c120f9e"),
    ("Q2", 25.00, 20, "352382e"), ("Q1", 24.92, 20, "d7b3d0d"), ("M1", 24.94, 20, "477d5e4"), ("Q5", 24.21, 20, "1547526"),
    ("Q3", 24.99, 20, "81beeb5"), ("Q7", 24.9, 20, "81beeb5"), ("Q4", 12.79, 15, "1547526"),
]


def fig_separation():
    vals = []
    for p in (ROOT / "eval_results/final_91f_20261130/rec_1km").glob("conveyor_*.json"):
        vals.append(json.loads(p.read_text())["metrics"]["min_sep_m"])
    style()
    fig = plt.figure(figsize=(W, H), dpi=DPI)
    a1 = fig.add_axes([0.075, 0.42, 0.88, 0.36]); a2 = fig.add_axes([0.075, 0.13, 0.88, 0.2], sharex=a1)
    a1.hist(vals, bins=[x / 2 for x in range(24, 56)], color=C["blue"], edgecolor="white", lw=0.6)
    a1.set_ylabel("Twin flights")
    a1.text(0.0, 1.04, f"Twin: {len(vals)} flights on the hand-in code, all eight disturbance profiles, R_SAFE 20 m",
            transform=a1.transAxes, fontsize=12, color=C["ink"])
    for i, (n, d, rs, _) in enumerate(sorted(UAVSIM, key=lambda u: u[1])):
        col = C["red"] if d < rs else C["green"]
        a2.scatter([d], [0], s=70, color=col, marker="D", zorder=3, edgecolor="white", lw=0.8)
    a2.text(0.0, 1.12, f"Organisers' simulator: every 1 km flight ({len(UAVSIM)})", transform=a2.transAxes, fontsize=12, color=C["ink"])
    a2.annotate("Q4: 12.79 m against R_SAFE 15 m\n(two returning drones at the apron; fixed)", xy=(12.79, 0), xytext=(13.5, 0.55),
                fontsize=10.5, color=C["red"], va="center", arrowprops=dict(arrowstyle="-", color=C["red"], lw=0.8))
    ok = [d for _, d, rs, _ in UAVSIM if d >= rs]
    a2.text(min(ok) - 0.3, 0.55, f"{len(ok)} flights at R_SAFE 20 m: {min(ok):.1f}–{max(ok):.1f} m", fontsize=10.5,
            color=C["green"], ha="right", va="center")
    a2.set_yticks([]); a2.set_ylim(-0.5, 1.0); a2.grid(False)
    a2.spines["left"].set_visible(False)
    for ax in (a1, a2):
        ax.axvline(20, color=C["red"], lw=1.3)
        ax.axvspan(10, 20, color=C["red"], alpha=0.06, lw=0)
    a1.text(19.8, a1.get_ylim()[1] * 0.92, "R_SAFE 20 m", color=C["red"], ha="right", fontsize=11)
    a1.set_xlim(11, 27); a2.set_xlabel("Closest distance between any two airborne drones over the whole flight (m)")
    plt.setp(a1.get_xticklabels(), visible=False)
    heading(fig, "Drones kept their distance in every flight but one",
            "The exception (Q4, at a lower limit than the default) was traced and fixed; the fix is shown in the twin only.")
    footer(fig, "Sources: eval_results/final_91f_20261130/ (twin); each uavsim flight's judged pose log (§9.2).")
    fig.savefig(OUT / "fig_safety_separation.png"); plt.close(fig)


# ------------------------------------------------------------------ innovation: our line against our earlier design
def fig_innovation():
    def load(folder, mode):
        out = {}
        for p in Path(folder).glob(f"{mode}_baseline_*.json"):
            r = json.loads(p.read_text())
            if r["seed"] <= 5 and "metrics" in r:
                out.setdefault(int(r["R_COMM"]), []).append(r["metrics"])
        return out
    conv = load(ROOT / "eval_results/final_20261129/rec_1km", "conveyor")
    fr = load(ROOT / "eval_results/final_t3t5_20261130/rec_t5", "frontier")
    metrics = [("Sites found (of 10)", lambda m: min(m["sites_found"], 10), 10),
               ("Reports within 10 s (of 10)", lambda m: m["in_deadline"], 10),
               ("Airborne time with a route\nto the ground station (%)", lambda m: 100 * m["connectivity"], 100),
               ("Separation violations\nper flight", lambda m: m["separation_violations"], None)]
    style()
    fig, axs = plt.subplots(1, 4, figsize=(W, H), dpi=DPI)
    fig.subplots_adjust(left=0.075, right=0.98, top=0.74, bottom=0.17, wspace=0.45)
    for ax, (title, f, top) in zip(axs, metrics):
        for j, (rc, x0) in enumerate(((100, 0), (50, 1))):
            a = st.mean(f(m) for m in conv[rc]); b = st.mean(f(m) for m in fr[rc])
            ax.bar(x0 - 0.19, a, 0.36, color=C["blue"]); ax.bar(x0 + 0.19, b, 0.36, color="#c9c8c1")
            for xx, v in ((x0 - 0.19, a), (x0 + 0.19, b)):
                ax.text(xx, v, f"{v:.0f}" if v >= 10 or v == 0 else f"{v:.1f}", ha="center", va="bottom", fontsize=10.5, color=C["ink"])
        ax.set_xticks([0, 1]); ax.set_xticklabels(["R_COMM\n100 m", "R_COMM\n50 m"], fontsize=11)
        ax.set_title(title, fontsize=12, loc="left", color=C["ink"], pad=8)
        if top:
            ax.set_ylim(0, top * 1.12)
    axs[0].bar([0], [0], color=C["blue"], label="Relay line (final design)")
    axs[0].bar([0], [0], color="#c9c8c1", label="Separate searchers and relays (earlier design)")
    fig.legend(loc="upper left", bbox_to_anchor=(0.07, 0.86), ncol=2, frameon=False, fontsize=11)
    heading(fig, "Every drone a camera and a relay: final design against our earlier one",
            "Same seeds, same harness, undisturbed flights.")
    footer(fig, "Source: our twin simulator, 1 km forest, 24 drones, seeds 1–5 (eval_results/final_t3t5_20261130/; line on code 81beeb5).")
    fig.savefig(OUT / "fig_innovation_vs_frontier.png"); plt.close(fig)


if __name__ == "__main__":
    print("line snapshots at mission s:", fig_line())
    fig_robustness(); fig_separation(); fig_innovation()
