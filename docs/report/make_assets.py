"""Figures and tables for the Stage 2 report (docs/report/STAGE2_REPORT.md), made from committed records only.

    python3 docs/report/make_assets.py [--frames <folder of uavsim mission-log images>]

Run from the repository root. Needs matplotlib (and Pillow for the camera montage). Writes docs/report/figures/*.png
and docs/report/tables/*.md. Inputs:
- eval_results/final_91f_20261130/rec_1km/ and fence_1km/: the final twin batch on the hand-in flying code 91f002d
  (1 km, fleet 24, seeds 1-10, R_COMM 50 and 100, 8 profiles, 160 flights).
- eval_results/final_t3t5_20261130/rec_t5/ and final_20261129/rec_1km/: our conveyor against our earlier frontier design.
- the uavsim closest-pair values listed in UAVSIM_FLIGHTS below, each with the evidence file it comes from.
Diagrams (figures 1-3) are drawn, not measured.
"""
import argparse, glob, json, statistics as st, shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Wedge

ROOT = Path.cwd()
OUT = ROOT / "docs/report"
FIG, TAB = OUT / "figures", OUT / "tables"
REC = ROOT / "eval_results/final_91f_20261130/rec_1km"
FENCE = ROOT / "eval_results/final_91f_20261130/fence_1km"

INK, MUTED, ACC, ACC2, WARN = "#1f2937", "#6b7280", "#2563eb", "#059669", "#d97706"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 200, "savefig.bbox": "tight"})

# uavsim flights on the 1 km forest: closest airborne pair (m) and the evidence it comes from (judged by
# tools/uavsim_bag_check.py from the organisers' pose archive). R_SAFE 20 unless stated.
UAVSIM_FLIGHTS = [
    ("A, R_COMM 50", 24.94, 20, "eval_results/uavsim_b14_20261124/ (flight A)"),
    ("B2, R_COMM 100", 23.14, 20, "eval_results/uavsim_b14_20261124/flight_b2/"),
    ("0c switch-off", 24.95, 20, "eval_results/uavsim_panel_1km_20261126/"),
    ("Q2 T_MAX drop", 25.00, 20, "eval_results/uavsim_q_1km_20261127/q2/"),
    ("Q1 outage+BER+region", 24.92, 20, "eval_results/uavsim_q_1km_20261127/q1/"),
    ("M1", 24.94, 20, "eval_results/uavsim_q_1km_20261127/m1/"),
    ("Q5 T_MAX 10->20", 24.21, 20, "docs/FLIGHTS_PENDING.md row Q5"),
    ("Q3 (undisturbed)", 24.99, 20, "docs/FLIGHTS_PENDING.md row Q3"),
    ("Q7", 24.9, 20, "docs/FLIGHTS_PENDING.md row Q7"),
    ("Q4 R_SAFE 15 (fail)", 12.79, 15, "eval_results/uavsim_q4_20261129/"),
]


def load(folder, mode="conveyor"):
    cells = {}
    for p in sorted(Path(folder).glob(f"{mode}_*.json")):
        r = json.loads(p.read_text())
        if "metrics" in r:
            cells.setdefault((r["R_COMM"], r["profile"]), []).append(r)
    return cells


def ms(xs, f="{:.2f}"):
    xs = [x for x in xs if x is not None]
    if not xs:
        return "—"
    return (f + " ± " + f).format(st.mean(xs), st.stdev(xs)) if len(xs) > 1 else f.format(xs[0])


def plates(m):
    # sites found over marker-plate sites only: the twin's emergency survivor has no plate (emergency_diag_20261130)
    return min(m["sites_found"], 10)


# ---------------------------------------------------------------- §10 table in the template's own rows
def table10(cells):
    lines = ["# §10 results in the template's rows (twin, 1 km, fleet 24, code 91f002d)", "",
             "Made by `docs/report/make_assets.py` from `eval_results/final_91f_20261130/rec_1km/` (seeds 1-10, mean ± std "
             "over seeds). **Twin only.** Baseline = `baseline` profile; under disturbance = `combined` (bit errors from "
             "400 s, a relay switched off at 450-900 s, an emergency region at 900 s, a searcher switched off at "
             "1050-1200 s). Robustness row = `fail3` (three drones switched off at once) against baseline on the same seeds.", ""]
    for rc in (100, 50):
        b, d, f3 = cells[(rc, "baseline")], cells[(rc, "combined")], cells[(rc, "fail3")]
        net = lambda rs, k, q: [r["network"][k][q] for r in rs]
        allpdr = lambda rs: [sum(r["network"][k]["delivered"] for k in r["network"]) /
                             sum(r["network"][k]["originated"] for k in r["network"]) for r in rs]
        def eff(rs):
            lost = [l for r in rs for l in r["metrics"]["conveyor_losses"] if not l.get("after_line_end")]
            if not lost:
                return "— (no loss)"
            ok = sum(1 for l in lost if not l.get("never"))
            return f"{ok / len(lost):.2f} ({ok} of {len(lost)} losses healed)"
        def rec(rs):
            xs = [x for r in rs for x in r["metrics"]["conveyor_recovery_s"]]
            nev = sum(1 for r in rs for l in r["metrics"]["conveyor_losses"] if l.get("never"))
            return "—" if not xs else ms(xs, "{:.0f}") + f" (n {len(xs)}" + (f", {nev} never)" if nev else ")")
        def rel(k):
            pairs = {r["seed"]: r["metrics"][k] for r in b}
            v = [r["metrics"][k] / pairs[r["seed"]] for r in f3 if pairs.get(r["seed"])]
            return f"{100 * st.mean(v):.0f} %"
        M = lambda rs, k, f="{:.2f}": ms([r["metrics"][k] for r in rs], f)
        hard = lambda rs, k: str(sum(r["metrics"][k] for r in rs))
        realloc = lambda rs: ms([r["metrics"]["relay_reallocations"] for r in rs], "{:.1f}") + " (unplanned " + \
            ms([r["metrics"]["relay_reallocations"] - r["metrics"]["planned_reallocations"] for r in rs], "{:.1f}") + ")"
        rows = [
            ("Mission", "Completion rate (%)", ms([10 * plates(r["metrics"]) for r in b], "{:.0f}"),
             ms([10 * plates(r["metrics"]) for r in d], "{:.0f}")),
            ("Mission", "Completion time: mean site appearance → detection (s)", M(b, "spawn_to_detect_mean_s", "{:.0f}"),
             M(d, "spawn_to_detect_mean_s", "{:.0f}")),
            ("Mission", "Reports with image at the GCS inside 10 s (of 10)", M(b, "in_deadline", "{:.1f}"), M(d, "in_deadline", "{:.1f}")),
            ("Mission", "Priority-weighted mission score (our metric)", M(b, "priority_score", "{:.3f}"),
             M(d, "priority_score", "{:.3f}") + " *"),
            ("Communication", "Packet delivery ratio, detection reports (%)",
             ms([100 * x for x in net(b, "report", "pdr")], "{:.1f}"), ms([100 * x for x in net(d, "report", "pdr")], "{:.1f}")),
            ("Communication", "Packet delivery ratio, all packets (%)", ms([100 * x for x in allpdr(b)], "{:.1f}"),
             ms([100 * x for x in allpdr(d)], "{:.1f}")),
            ("Communication", "Latency, report packets p50 (ms)", ms(net(b, "report", "lat_p50_ms"), "{:.0f}"),
             ms(net(d, "report", "lat_p50_ms"), "{:.0f}")),
            ("Communication", "Latency, telemetry p50 (ms)", ms(net(b, "telemetry", "lat_p50_ms"), "{:.1f}"),
             ms(net(d, "telemetry", "lat_p50_ms"), "{:.1f}")),
            ("Communication", "Connectivity availability: airborne time with a route to the GCS (%)",
             ms([100 * r["metrics"]["connectivity"] for r in b], "{:.1f}"), ms([100 * r["metrics"]["connectivity"] for r in d], "{:.1f}")),
            ("Communication", "Communication downtime, summed over drones (drone-s)", M(b, "downtime_s", "{:.0f}"), M(d, "downtime_s", "{:.0f}")),
            ("Communication", "Longest single outage of one drone (s)", M(b, "longest_outage_s", "{:.0f}"), M(d, "longest_outage_s", "{:.0f}")),
            ("Autonomy", "Relay reallocations (count)", realloc(b), realloc(d)),
            ("Autonomy", "Recovery time: loss → every line slot held again (s)", rec(b), rec(d)),
            ("Autonomy", "Network reconfiguration efficiency (losses healed before the line ends)", eff(b), eff(d)),
            ("Robustness", "Sites found after 3 simultaneous failures (fail3, % of baseline)", "100 %", rel("sites_found")),
            ("Robustness", "Reports inside 10 s after 3 simultaneous failures (fail3, % of baseline)", "100 %", rel("in_deadline")),
            ("Safety", "Collision count (all flights)", hard(b, "collisions"), hard(d, "collisions")),
            ("Safety", "Min. inter-UAV separation (m), R_SAFE 20", f"{min(r['metrics']['min_sep_m'] for r in b):.2f}",
             f"{min(r['metrics']['min_sep_m'] for r in d):.2f}"),
            ("Safety", "Separation violations / geofence exits / flat batteries / sorties over T_MAX",
             " / ".join(hard(b, k) for k in ("separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")),
             " / ".join(hard(d, k) for k in ("separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime"))),
        ]
        lines += [f"## R_COMM {rc} m" + (" (the organisers' default, headline)" if rc == 100 else " (robustness)"), "",
                  "| Category | Performance metric | Baseline | Under disturbance (`combined`) |", "|---|---|---|---|"]
        lines += [f"| {a} | {m_} | {x} | {y} |" for a, m_, x, y in rows] + [""]
    lines += ["\\* The twin's `combined` profile places a plateless survivor at the emergency mark, which an RGB-only drone "
              "can never report; our priority score still counts it in the denominator, so this cell is lower than the "
              "swarm's real performance (`eval_results/emergency_diag_20261130/`). The organisers gave no formula for "
              "the priority score (03 S63); ours is defined in `cdawn/eval/metrics.py`.", ""]
    (TAB / "table10_template_rows.md").write_text("\n".join(lines))


# ---------------------------------------------------------------- figures
def box(ax, x, y, w, h, title, lines=(), fc="#eef2ff", ec=ACC, tsize=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h - 0.12, title, ha="center", va="top", fontsize=tsize, weight="bold", color=INK)
    for i, s in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.42 - 0.24 * i, s, ha="center", va="top", fontsize=7.4, color=INK)


def arrow(ax, a, b, label="", color=MUTED, both=False, off=(0, 0.08)):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color=color, lw=1.2))
    if label:
        ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], label, ha="center", fontsize=7, color=color)


OURS, ORG, OPR, LINE = "#1F3864", "#6B7280", "#B45309", "#374151"


def node(ax, x, y, w, h, title, sub="", kind=OURS, stack=0, tsize=9):
    """A box with a coloured title strip (colour = who owns it) and a short plain description."""
    for k in range(stack, 0, -1):     # offset shadows: "one of many"
        ax.add_patch(FancyBboxPatch((x + 0.09 * k, y - 0.09 * k), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                    fc="white", ec=kind, lw=0.9, zorder=1))
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06", fc="white", ec=kind, lw=1.3, zorder=2))
    ax.add_patch(Rectangle((x, y + h - 0.36), w, 0.36, fc=kind, ec=kind, lw=0, zorder=3))
    ax.text(x + w / 2, y + h - 0.18, title, ha="center", va="center", fontsize=tsize, weight="bold", color="white", zorder=4)
    if sub:
        ax.text(x + w / 2, y + (h - 0.36) / 2, sub, ha="center", va="center", fontsize=7.8, color=INK, zorder=4, linespacing=1.35)


def link(ax, a, b, top="", bottom="", dashed=False, both=True, lx=0.0, ly=0.0):
    ax.annotate("", xy=b, xytext=a, zorder=5, arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color=LINE, lw=1.3,
                linestyle=(0, (4, 3)) if dashed else "-", shrinkA=0, shrinkB=0, mutation_scale=11))
    mx, my = (a[0] + b[0]) / 2 + lx, (a[1] + b[1]) / 2 + ly
    if top:
        ax.text(mx, my + 0.1, top, ha="center", va="bottom", fontsize=7.3, color=LINE, zorder=6)
    if bottom:
        ax.text(mx, my - 0.1, bottom, ha="center", va="top", fontsize=7.3, color=LINE, zorder=6)


def legend(ax, x, y):
    items = [("box", OURS, "C-DAWN software (ours)"), ("box", ORG, "Organisers' software and files"), ("box", OPR, "Operator / evaluator"),
             ("solid", LINE, "Packets through our radio model (range R_COMM, bit errors, loss)"), ("dash", LINE, "Local interface (MAVLink, ROS 2, files, web)")]
    for i, (k, c, t) in enumerate(items):
        xx, yy = x + (i % 3) * 3.55 if i < 3 else x + (i - 3) * 5.4, y if i < 3 else y - 0.32
        if k == "box":
            ax.add_patch(Rectangle((xx, yy - 0.07), 0.32, 0.16, fc=c, ec=c))
        else:
            ax.plot([xx, xx + 0.32], [yy, yy], color=c, lw=1.3, ls="-" if k == "solid" else (0, (4, 3)))
        ax.text(xx + 0.42, yy, t, va="center", fontsize=7.5, color=INK)


def fig_system():
    fig, ax = plt.subplots(figsize=(12, 6.1)); ax.set_xlim(0, 12.3); ax.set_ylim(-0.65, 5.6); ax.axis("off")
    # truth boundary
    ax.add_patch(FancyBboxPatch((2.55, 1.5), 8.95, 2.3, boxstyle="round,pad=0,rounding_size=0.1", fc="#F2F6FC", ec=OURS,
                                lw=1.0, ls=(0, (2, 2)), zorder=0))
    ax.text(2.7, 1.64, "C-DAWN autonomy  ·  truth boundary: sees only its own camera, its own telemetry, the radio and the manifest",
            fontsize=7.6, color=OURS, va="center", style="italic")
    node(ax, 2.75, 4.25, 2.5, 0.95, "Mission configuration", "manifest.json  ·  params.yaml\n(R_COMM, R_SAFE, T_MAX)", ORG)
    node(ax, 0.15, 2.0, 1.75, 1.35, "Operator console", "monitors the swarm\ninjects disturbances", OPR)
    node(ax, 2.75, 1.95, 2.5, 1.55, "Ground control station", "designs and checks the line\nre-plans on events\nwrites the mission log")
    node(ax, 6.1, 1.95, 2.0, 1.55, "Radio network", "multi-hop relay\nretries, store-and-forward")
    node(ax, 8.95, 1.95, 2.0, 1.55, "UAV agent × 24", "flies its clock slot\ndetects markers\nfilters every setpoint", stack=2)
    node(ax, 8.95, 0.05, 2.0, 0.95, "Flight simulator", "ArduPilot SITL + Gazebo\n(uavsim), or our twin", ORG)
    link(ax, (4.0, 4.25), (4.0, 3.5), dashed=True, both=False, top="", bottom="")
    ax.text(4.1, 3.95, "read at start and on change", fontsize=7.3, color=LINE, va="center")
    link(ax, (1.9, 2.72), (2.75, 2.72), "commands", "status", dashed=True)
    link(ax, (5.25, 2.72), (6.1, 2.72), "plans", "reports")
    link(ax, (8.1, 2.72), (8.95, 2.72), "relayed", "hop by hop")
    link(ax, (9.95, 1.5), (9.95, 1.0), dashed=True)
    ax.text(10.1, 1.25, "MAVLink setpoints / telemetry\nROS 2 camera frames", fontsize=7.3, color=LINE, va="center", ha="left")
    legend(ax, 0.2, -0.25)
    fig.savefig(FIG / "fig1_system_architecture.png"); plt.close(fig)


def fig_software():
    fig, ax = plt.subplots(figsize=(12, 7.0)); ax.set_xlim(0, 12); ax.set_ylim(-0.15, 6.75); ax.axis("off")
    layers = [
        ("Operator", [("Console", "web/  ·  server/", OPR)]),
        ("Planning\n(GCS)", [("Line designer", "formation · pivot", OURS), ("Outer search", "residual.py", OURS),
                             ("Health, re-planning", "gcs.py", OURS), ("Mission log", "mission_log.py", OURS)]),
        ("Communication", [("Link model", "comms/link.py", OURS), ("Routing & delivery", "comms/network.py", OURS)]),
        ("UAV agent\n(× 24)", [("Clock-slot follower", "conveyor.py", OURS), ("State machine", "agent.py", OURS),
                               ("Safety & geofence", "safety · geofence", OURS), ("Marker detector", "detect.py (OpenCV)", OURS)]),
        ("Simulator\nbackend", [("uavsim adapter", "runner · link (MAVLink) · camera (ROS 2) · inject", OURS),
                                 ("Twin", "sim.py · world.py · sensors.py", OURS)]),
    ]
    band_h, gap, top = 1.05, 0.22, 6.6
    x0, x1 = 2.0, 10.6
    for i, (name, boxes) in enumerate(layers):
        y = top - (i + 1) * band_h - i * gap
        ax.add_patch(Rectangle((0.1, y), 10.6, band_h, fc="#F2F6FC" if i % 2 == 0 else "#F9FAFB", ec="#D1D5DB", lw=0.8, zorder=0))
        ax.text(0.25, y + band_h / 2, name, fontsize=9, weight="bold", color=OURS, va="center", linespacing=1.2)
        n = len(boxes); w = (x1 - x0 - 0.25 * (n - 1)) / n if n > 1 else 3.2
        xs = [x0 + k * (w + 0.25) for k in range(n)] if n > 1 else [x0 + (x1 - x0 - w) / 2]
        for (t, sub, kind), xx in zip(boxes, xs):
            node(ax, xx, y + 0.12, w, band_h - 0.24, t, "", kind, tsize=8.6 if n < 4 else 7.9)
            ax.text(xx + w / 2, y + 0.12 + (band_h - 0.6) / 2, sub, ha="center", va="center", fontsize=7.2 if n < 4 else 6.5, color=MUTED,
                    family="DejaVu Sans Mono", zorder=4)
    # flows between layers, in a right-hand column
    labels = ["commands / status", "plans, acks / reports, images", "packets, hop by hop", "setpoints / telemetry, frames"]
    for i, lab in enumerate(labels):
        ya = top - (i + 1) * band_h - i * gap
        yb = ya - gap
        link(ax, (11.05, ya + 0.35), (11.05, yb - 0.35), dashed=(i in (0, 3)))
        ax.text(11.2, (ya + yb) / 2, lab, fontsize=7.2, color=LINE, va="center", ha="left", rotation=0)
    ax.add_patch(Rectangle((10.9, 0), 0.01, 0.01, alpha=0))
    ax.text(0.1, -0.05, "One code base: the four upper layers are identical in both simulators; only the backend layer changes. "
            "Python 3.10 inside the organisers' container (their OpenCV, pymavlink, ROS 2 Humble); Python 3.13 for the twin and console.",
            fontsize=7.3, color=MUTED, style="italic", va="top")
    ax.set_xlim(0, 12.9)
    fig.savefig(FIG / "fig2_software_modules.png"); plt.close(fig)


def fig_pivot():
    """Schematic of the pivot relay line on the 1 km forest (not to scale for slot count; geometry from the manifest)."""
    import math
    fig, ax = plt.subplots(figsize=(7.4, 6.2)); ax.set_aspect("equal")
    ax.add_patch(Rectangle((-500, -500), 1000, 1000, fc="#ecfdf5", ec=ACC2, lw=1.2))
    ax.add_patch(Rectangle((-600, -500), 100, 1000, fc="#f9fafb", ec=MUTED, lw=0.8, ls="--"))
    ax.add_patch(Rectangle((-630, -21), 30, 42, fc="#fef3c7", ec=WARN, lw=1.0))
    ax.text(-480, 470, "forest 1000 m × 1000 m\n(sites appear until 30 min)", ha="left", va="top", fontsize=8, color=ACC2)
    ax.text(-550, 300, "corridor", rotation=90, ha="center", fontsize=7, color=MUTED)
    ax.text(-615, -60, "GCS +\n24 pads", ha="center", fontsize=7, color=WARN)
    px, py, ray = -567.5, 0.0, 900.0
    th = math.radians(60)
    ax.add_patch(Wedge((px, py), ray, -60, 60, fc="#dbeafe", ec="none", alpha=0.6))
    for a, ls, col in ((-th, ":", MUTED), (th, ":", MUTED), (math.radians(25), "-", ACC)):
        L = ray
        xs = [px + L * f * math.cos(a) for f in (0, 1)]; ys = [py + L * f * math.sin(a) for f in (0, 1)]
        ax.plot(xs, ys, ls=ls, color=col, lw=1.5 if ls == "-" else 1)
    a = math.radians(25); n = 11
    for k in range(n):
        f = (k + 0.6) / n
        x, y = px + ray * f * math.cos(a), py + ray * f * math.sin(a)
        ax.add_patch(Circle((x, y), 14, fc=ACC if k else WARN, ec="white", lw=0.8, zorder=3))
    ax.annotate("", xy=(px + 700 * math.cos(math.radians(40)), py + 700 * math.sin(math.radians(40))),
                xytext=(px + 700 * math.cos(math.radians(28)), py + 700 * math.sin(math.radians(28))),
                arrowprops=dict(arrowstyle="-|>", color=ACC, lw=1.5, connectionstyle="arc3,rad=0.15"))
    ax.text(px + 640 * math.cos(math.radians(36)) - 160, py + 640 * math.sin(math.radians(36)) + 20, "line sweeps\nabout the GCS", fontsize=7.5, color=ACC)
    ax.text(px + 830 * math.cos(a) + 20, py + 830 * math.sin(a) - 70, "tip leaves for home\n(oldest battery)", fontsize=7, color=INK)
    ax.text(px + 20, py - 55, "gate relay:\nnew drone enters", fontsize=7, color=WARN)
    for (x, y) in ((-380, -400), (-200, -440), (300, -380), (330, 420), (330, 450)):
        ax.plot([x, x + 120], [y, y], color=INK, lw=1, alpha=0.5)
    ax.text(200, -470, "outer search: spare drones fly full-battery lanes\nwhere the line does not pass, report on return",
            fontsize=7, color=INK, ha="center")
    ax.set_xlim(-660, 540); ax.set_ylim(-520, 520); ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
    ax.set_title("Figure 3. Pivot relay line + outer search on the 1 km forest (schematic)", fontsize=9)
    fig.savefig(FIG / "fig3_pivot_line_schematic.png"); plt.close(fig)


def fig_separation(cells, fences):
    vals = [r["metrics"]["min_sep_m"] for v in cells.values() for r in v]
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.hist(vals, bins=24, color=ACC, alpha=0.8, label=f"twin, 160 flights on 91f002d (R_SAFE 20)")
    ok = [d for _, d, rs, _ in UAVSIM_FLIGHTS if d >= rs]
    for i, (name, d, rs, _) in enumerate(UAVSIM_FLIGHTS):
        ax.plot([d], [-1.5 - 0.8 * (i % 3)], "D", color="#dc2626" if d < rs else ACC2, ms=6)
    ax.text(12.8, -3.9, "Q4, R_SAFE 15: 12.79 m (fixed, 07 D262)", fontsize=7, color="#dc2626", ha="center")
    ax.text(24.0, -4.4, f"{len(ok)} uavsim flights: {min(ok):.2f}-{max(ok):.2f} m", fontsize=7, color=ACC2, ha="center")
    ax.axvline(20, color="#dc2626", ls="--", lw=1); ax.text(20.15, ax.get_ylim()[1] * 0.9, "R_SAFE 20 m", color="#dc2626", fontsize=7.5)
    ax.axvline(15, color="#dc2626", ls=":", lw=1); ax.text(15.15, ax.get_ylim()[1] * 0.75, "R_SAFE 15 m (Q4)", color="#dc2626", fontsize=7.5)
    ax.set_xlabel("closest pair of airborne drones over the whole flight (m)"); ax.set_ylabel("twin flights")
    ax.set_ylim(-5.0, None); ax.set_xlim(11, 27)
    ax.text(11.2, -0.7, "uavsim flights ◆ (green pass, red fail)", fontsize=7, color=INK)
    ax.legend(loc="upper left", fontsize=7, frameon=False)
    fig.savefig(FIG / "fig_safety_separation.png"); plt.close(fig)


def fig_compare():
    conv = load(ROOT / "eval_results/final_20261129/rec_1km")
    fr = load(ROOT / "eval_results/final_t3t5_20261130/rec_t5", mode="frontier")
    keys = [(50, "baseline"), (50, "fail1"), (100, "baseline"), (100, "fail1")]
    lab = [f"{rc} m\n{p}" for rc, p in keys]
    def m(c, k, f, seeds=range(1, 6)):
        return st.mean(f(r["metrics"]) for r in c[k] if r["seed"] in seeds)
    fig, axs = plt.subplots(1, 3, figsize=(10, 3.2))
    for ax, (title, f) in zip(axs, [("sites found (of 10)", plates), ("reports inside 10 s (of 10)", lambda m_: m_["in_deadline"]),
                                    ("separation violations / flight", lambda m_: m_["separation_violations"])]):
        x = range(len(keys))
        ax.bar([i - 0.2 for i in x], [m(conv, k, f) for k in keys], 0.4, color=ACC, label="conveyor pivot line (ours)")
        ax.bar([i + 0.2 for i in x], [m(fr, k, f) for k in keys], 0.4, color="#9ca3af", label="frontier search + relays (our earlier design)")
        ax.set_xticks(list(x)); ax.set_xticklabels(lab, fontsize=7); ax.set_title(title, fontsize=9)
    axs[0].legend(fontsize=7, frameon=False, loc="lower left")
    fig.suptitle("Twin, 1 km, fleet 24, seeds 1-5 (conveyor on 81beeb5, frontier same harness)", fontsize=8, color=MUTED)
    fig.savefig(FIG / "fig_innovation_vs_frontier.png"); plt.close(fig)


def fig_frames(folder):
    from PIL import Image
    pick = ["ardupilot_iris_gimbal_0_419.50_m4_marked.png", "ardupilot_iris_gimbal_7_980.60_m4_marked.png",
            "ardupilot_iris_gimbal_13_1248.70_m1_marked.png", "ardupilot_iris_gimbal_18_1601.10_m6_marked.png"]
    ims = [Image.open(Path(folder) / p) for p in pick if (Path(folder) / p).exists()]
    if not ims:
        return
    fig, axs = plt.subplots(1, len(ims), figsize=(2.6 * len(ims), 2.3))
    for ax, im, p in zip(axs, ims, pick):
        ax.imshow(im); ax.axis("off"); parts = p.split("_")
        ax.set_title(f"{parts[2]}_{parts[3]} · t {parts[4]} s · marker {parts[5][1:]}", fontsize=7)
    fig.suptitle("uavsim flight M1 (1 km, R_COMM 50): frames our drones decoded and sent with their reports", fontsize=8)
    fig.savefig(FIG / "fig_uavsim_camera_frames.png", dpi=150); plt.close(fig)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--frames", default="")
    a = ap.parse_args()
    FIG.mkdir(parents=True, exist_ok=True); TAB.mkdir(parents=True, exist_ok=True)
    cells = load(REC)
    fences = [json.loads(p.read_text()) for p in FENCE.glob("*.json")]
    table10(cells)
    fig_system(); fig_software(); fig_pivot(); fig_separation(cells, fences); fig_compare()
    if a.frames:
        fig_frames(a.frames)
    copies = {
        "eval_results/final_91f_20261130/robustness.png": "fig4_robustness_failures.png",
        "eval_results/final_extra_20261130/severity.png": "fig5_robustness_comms_severity.png",
        "eval_results/final_extra_20261130/plots/conveyor_fail3_r50_s1_logs_connectivity.png": "fig6_connectivity_fail3.png",
        "eval_results/final_extra_20261130/plots/conveyor_combined_r50_s1_logs_trajectories.png": "fig7_trajectories_combined.png",
        "eval_results/final_extra_20261130/plots/conveyor_combined_r50_s1_logs_sites.png": "fig8_sites_over_time_combined.png",
        "eval_results/final_extra_20261130/plots/conveyor_combined_r50_s1_logs_connectivity.png": "fig9_connectivity_combined.png",
        "eval_results/uavsim_b14_20261124/flight_b2/tracks.png": "fig10_uavsim_tracks_rcomm100.png",
    }
    for src, dst in copies.items():
        shutil.copyfile(ROOT / src, FIG / dst)
    print("fence: drones outside in", len(fences), "flights:", sum(f["drones_outside"] for f in fences))


if __name__ == "__main__":
    main()
