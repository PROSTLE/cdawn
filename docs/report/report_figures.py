"""Every figure of the Stage 2 report, drawn at its printed size (6.45 in wide, 8 pt sans) from logged records.

    python3 docs/report/report_figures.py [fig ...]      (from the repository root; needs matplotlib, numpy, Pillow)

Inputs (nothing is typed in here but labels):
- twin statistics: eval_results/climbout_fix_20261201/gate34_747332d/rec_1km/ (160 flights on the hand-in flight code)
  and eval_results/final_rerun_747332d_20261201/ (packet loss, bit errors, settings sweep);
- `uavsim` flights: docs/report/tables/flights.json and series_<id>.json, made by docs/report/flight_metrics.py from
  each flight's events and the organisers' pose archive;
- the design comparison: eval_results/final_t3t5_20261130/rec_t5/ (earlier design) against the same batch, same seeds.
Titles and conclusions live in the report's captions, never inside a figure.
"""
from __future__ import annotations

import glob, json, math, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path.cwd()
OUT, TAB = ROOT / "docs/report/figures", ROOT / "docs/report/tables"
REC = ROOT / "eval_results/climbout_fix_20261201/gate34_747332d/rec_1km"
RERUN = ROOT / "eval_results/final_rerun_747332d_20261201"
SEV = ROOT / "eval_results/severity_r100_747332d_20261202"
W = 6.45
INK, INK2, GREY, GRID = "#1b1f24", "#4a5058", "#8b9098", "#e3e5e8"
BLUE, ORANGE, TEAL, RED = "#1f5fa8", "#d9661f", "#0f8a6c", "#b3261e"
LBLUE, BAND, FOREST = "#c6d8ec", "#eceef0", "#f4f7f2"
BLUES = LinearSegmentedColormap.from_list("b", ["#0f3a6b", "#1f5fa8", "#6fa0d4", "#c6d8ec", "#eef4fa"])
RNG = np.random.default_rng(20261202)

plt.rcParams.update({
    "font.family": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8,
    "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5, "legend.frameon": False,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6, "axes.edgecolor": INK2,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK, "text.color": INK, "lines.linewidth": 1.2,
    "axes.grid": False, "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True, "savefig.dpi": 300,
    "mathtext.default": "regular", "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial",
})


def panel(ax, letter, title="", x=0.0, y=1.04):
    ax.text(x, y, f"({letter})", transform=ax.transAxes, fontweight="bold", fontsize=8.5, va="bottom", ha="left")
    if title:
        ax.annotate(title, xy=(x, y), xycoords="axes fraction", xytext=(16, 0), textcoords="offset points",
                    va="bottom", ha="left", fontsize=8)


def save(fig, name):
    fig.savefig(OUT / name, facecolor="white"); plt.close(fig); print("wrote", name)


def twin():
    c = {}
    for p in sorted(REC.glob("conveyor_*.json")):
        r = json.loads(p.read_text()); c.setdefault((int(r["R_COMM"]), r["profile"]), []).append(r)
    for rs in c.values():
        rs.sort(key=lambda r: r["seed"])
    return c


def boot(x, n=10000):
    x = np.asarray(x, float)
    m = x[RNG.integers(0, len(x), (n, len(x)))].mean(1)
    return x.mean(), *np.percentile(m, [2.5, 97.5])


def flights():
    return json.loads((TAB / "flights.json").read_text())


def pick():
    f = flights()
    return ("b100h" if "b100h" in f else "b100"), ("q3h" if "q3h" in f else "q3f")


LABEL = {"b100": "b100", "b100h": "b100", "q3f": "q3f", "q3h": "q3h", "q3e": "q3e"}


def series(fid):
    return json.loads((TAB / f"series_{fid}.json").read_text())


# ---------------------------------------------------------------- architecture diagrams
def _box(ax, x, y, w, h, title, lines=(), fc="white", ec=BLUE, tc=None, dashed=False, fs=8):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=0.9, ls=(0, (3, 2)) if dashed else "-", zorder=2))
    if lines:
        ax.text(x + w / 2, y + h - 0.13, title, ha="center", va="top", fontsize=fs, fontweight="bold", color=tc or INK, zorder=3)
        ax.text(x + w / 2, y + (h - 0.34) / 2, "\n".join(lines), ha="center", va="center", fontsize=7, color=INK2, linespacing=1.3, zorder=3)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=fs, fontweight="bold", color=tc or INK, zorder=3, linespacing=1.2)


def _arr(ax, a, b, both=True, dashed=False, color=INK2):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="<|-|>" if both else "-|>", mutation_scale=6.5, lw=0.9, color=color,
                                 ls=(0, (3, 2)) if dashed else "-", shrinkA=0, shrinkB=0, zorder=4))


def _txt(ax, x, y, s, ha="center", va="center", c=INK2, fs=6.8, **k):
    ax.text(x, y, s, ha=ha, va=va, fontsize=fs, color=c, linespacing=1.2, zorder=5, **k)


def fig1():
    fig, ax = plt.subplots(figsize=(W, 3.15)); ax.set_xlim(0, W); ax.set_ylim(0, 3.15); ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    ax.add_patch(Rectangle((1.28, 0.98), 5.1, 1.32, fc="#f3f6fa", ec=BLUE, lw=0.7, ls=(0, (3, 2)), zorder=0))
    _txt(ax, 6.3, 2.2, "Truth boundary: own camera, own telemetry, radio, manifest", ha="right", va="center", c=BLUE, fs=6.8)
    _box(ax, 0.04, 1.14, 0.98, 0.88, "Operator\nconsole", (), ec=GREY)
    _box(ax, 1.42, 1.1, 1.5, 0.98, "Ground control station", ("line designer and checks", "health and re-planning", "mission log"))
    _box(ax, 3.4, 1.1, 1.25, 0.98, "Radio network", ("link model, routing", "retries", "store and forward"))
    for d in (0.1, 0.05):
        ax.add_patch(Rectangle((5.1 + d, 1.1 - d), 1.1, 0.98, fc="white", ec=BLUE, lw=0.6, zorder=1))
    _box(ax, 5.1, 1.1, 1.1, 0.98, "UAV agent × 24", ("RGB camera payload", "marker detection", "clock slot, safety"))
    _box(ax, 1.42, 2.6, 1.5, 0.5, "Manifest, params.yaml", ("pads, $R_{COMM}$, $R_{SAFE}$, $T_{MAX}$",), ec=GREY)
    _box(ax, 3.72, 0.1, 2.48, 0.56, "Flight simulator", ("uavsim: ArduPilot SITL + Gazebo  |  twin",), ec=GREY)
    _arr(ax, (1.02, 1.58), (1.42, 1.58), dashed=True)
    _txt(ax, 0.53, 2.2, "commands, status", fs=6.5)
    _arr(ax, (2.92, 1.58), (3.4, 1.58)); _txt(ax, 3.16, 1.7, "plans", fs=6.5); _txt(ax, 3.16, 1.45, "reports", fs=6.5)
    _arr(ax, (4.65, 1.58), (5.1, 1.58)); _txt(ax, 4.875, 1.72, "packets", fs=6.5); _txt(ax, 4.875, 1.44, "images", fs=6.5)
    _arr(ax, (2.17, 2.6), (2.17, 2.08), both=False, dashed=True)
    _txt(ax, 2.24, 2.45, "read at start and on change", ha="left", fs=6.5)
    _arr(ax, (5.65, 1.0), (5.65, 0.66), dashed=True)
    _txt(ax, 5.58, 0.81, "MAVLink setpoints, telemetry; ROS 2 camera frames", ha="right", fs=6.5)
    _arr(ax, (2.17, 1.1), (2.17, 0.66), both=False, dashed=True)
    _box(ax, 1.42, 0.1, 1.5, 0.56, "Logs", ("mission.jsonl, images, events",), ec=GREY)
    h = [Rectangle((0, 0), 1, 1, fc="white", ec=BLUE), Rectangle((0, 0), 1, 1, fc="white", ec=GREY),
         Line2D([0], [0], color=INK2, lw=0.9), Line2D([0], [0], color=INK2, lw=0.9, ls=(0, (3, 2)))]
    ax.legend(h, ["C-DAWN software", "External", "Radio model", "Local link"], loc="lower left", bbox_to_anchor=(-0.005, -0.02),
              fontsize=6.5, handlelength=1.5, labelspacing=0.3)
    save(fig, "fig1_system_architecture.png")


def fig2():
    fig, ax = plt.subplots(figsize=(W, 3.55)); ax.set_xlim(0, W); ax.set_ylim(0, 3.55); ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    rows = [("Operator", [("Control panel", "web, server")], "commands, status"),
            ("Ground control\nstation", [("Line designer", "formation, pivot"), ("Outer search", "residual"), ("Failure response", "gcs, bridge"), ("Mission log", "mission_log")],
             "plans, acknowledgements\nreports, images"),
            ("Communication", [("Link model", "comms/link"), ("Routing, retries, queues", "comms/network")], "packets, hop by hop"),
            ("UAV agent\n(24 identical)", [("Slot follower", "conveyor"), ("State machine", "agent"), ("Safety, geofence", "safety"), ("Marker decode", "detect")],
             "setpoints, telemetry\ncamera frames"),
            ("Backend", [("uavsim adapter", "runner, link, camera, inject"), ("Twin", "sim, world, sensors")], "")]
    h, gap = 0.55, 0.17
    for i, (name, bs, lab) in enumerate(rows):
        y = 3.5 - (i + 1) * h - i * gap
        ax.add_patch(Rectangle((0, y), 5.12, h, fc="#f3f6fa" if i not in (0, 4) else "#f5f5f6", ec="none", zorder=0))
        ax.text(0.08, y + h / 2, name, fontsize=7.5, fontweight="bold", va="center", color=INK, linespacing=1.15)
        x0, x1 = 1.0, 5.05; n = len(bs); w = (x1 - x0 - 0.08 * (n - 1)) / n
        for k, (t, m) in enumerate(bs):
            x = x0 + k * (w + 0.08)
            ax.add_patch(Rectangle((x, y + 0.06), w, h - 0.12, fc="white", ec=BLUE if i not in (0, 4) else GREY, lw=0.8, zorder=2))
            ax.text(x + w / 2, y + h / 2 + 0.085, t, ha="center", va="center", fontsize=7.2, zorder=3)
            ax.text(x + w / 2, y + h / 2 - 0.095, m, ha="center", va="center", fontsize=6.3, color=GREY, zorder=3, style="italic")
        if lab:
            _arr(ax, (5.25, y - gap - 0.12), (5.25, y + 0.12), dashed=i in (0, 3))
            _txt(ax, 5.34, y - gap / 2, lab, ha="left", fs=6.5)
    save(fig, "fig2_software_modules.png")


# ---------------------------------------------------------------- figure 3: the line and its rotation
def _fence(ax, lw=0.7):
    ax.plot([-500, 500, 500, -500, -600, -600, -630, -630, -600, -600, -500, -500, 500],
            [500, 500, -500, -500, -500, -21, -21, 21, 21, 500, 500, 500, 500], color=INK2, lw=lw, ls=(0, (4, 2)), zorder=2)


def _map(ax):
    ax.add_patch(Rectangle((-500, -500), 1000, 1000, fc=FOREST, ec="none", zorder=0))
    _fence(ax)
    ax.add_patch(Rectangle((-630, -21), 30, 42, fc=INK, ec="none", zorder=5))
    ax.set_xlim(-650, 520); ax.set_ylim(-520, 520); ax.set_aspect("equal")
    ax.set_xticks([-500, -250, 0, 250, 500]); ax.set_yticks([-500, -250, 0, 250, 500])
    ax.set_xlabel("East (m)"); ax.set_ylabel("North (m)", labelpad=0)


def _line_states(fid):
    """The line's drones on station, from the runner's own position log."""
    import gzip
    d = {"q3f": "uavsim_q3f_20261201", "b100": "uavsim_b100_20261201", "q3h": "uavsim_q3h_20261202", "b100h": "uavsim_b100_28a8ae8_20261202"}[fid]
    evs = [json.loads(l) for l in gzip.open(ROOT / "eval_results" / d / "events.jsonl.gz", "rt") if l.strip()]
    t0 = next(e["t_start"] for e in evs if e.get("ev") == "conveyor_schedule" and "t_start" in e)
    n = next(e["n_slots"] for e in evs if e.get("ev") == "conveyor_schedule")
    out = []
    for e in evs:
        if e.get("ev") == "state" and "drones" in e:
            l = sorted((v["slot"]["slot"], k, v["pos"][0], v["pos"][1]) for k, v in e["drones"].items()
                       if (v.get("slot") or {}).get("phase") == "station" and "slot" in v["slot"])
            out.append((e["t"] - t0, l))
    return n, out


def fig3():
    fid = pick()[0]
    n, st = _line_states(fid)
    fig = plt.figure(figsize=(W, 2.95))
    a = fig.add_axes([0.075, 0.14, 0.42, 0.75]); b = fig.add_axes([0.575, 0.14, 0.415, 0.75])
    _map(a)
    snaps = []
    for t, l in st:
        if len(l) == n and t < 1500:
            p = np.array([(x, y) for _, _, x, y in l[1:]])
            c = p - p.mean(0); u, s, _ = np.linalg.svd(c); off = s[1] / math.sqrt(len(p))
            if off < 4:
                snaps.append((math.degrees(math.atan2(p[-1, 1] - p[0, 1], p[-1, 0] - p[0, 0])), t, l))
    snaps.sort(key=lambda s: s[0])
    lo, hi = snaps[0][0], snaps[-1][0]
    chosen = []
    for k, f in enumerate((1, 0.64, 0.36, 0.0)):
        tgt = lo + f * (hi - lo); chosen.append(min(snaps, key=lambda s: abs(s[0] - tgt)))
    for s, col in zip(sorted(chosen, key=lambda s: s[1]), ("#9fbfe0", "#5f93cb", "#1f5fa8", "#0f3a6b")):
        _, t, l = s
        xs, ys = [-615] + [q[2] for q in l], [0] + [q[3] for q in l]
        a.plot(xs, ys, color=col, lw=1.0, zorder=3)
        a.scatter(xs[1:], ys[1:], s=11, color=col, edgecolor="white", lw=0.5, zorder=4)
        ex, ey = xs[-1], ys[-1]; ang = math.atan2(ey, ex + 567)
        a.annotate(f"{t / 60:.0f} min", (ex, ey), xytext=(-4 if ex > 350 else 6, 7 if ex > 350 else (0 if abs(ey) < 420 else (-2 if ey > 0 else 2))),
                   textcoords="offset points", fontsize=7, color=col, ha="right" if ex > 350 else "left", va="center", zorder=6)
    a.annotate("GCS", (-618, 24), xytext=(-632, 120), fontsize=7, ha="center", va="bottom", arrowprops=dict(arrowstyle="-", lw=0.5, color=INK2),
               bbox=dict(fc="white", ec="none", pad=0.4), zorder=6)
    a.set_xlim(-690, 520)
    panel(a, "a", "Relay line at four moments of one flight", x=-0.12)
    ser = series(fid)
    roster = {v for _, l in st for _, v, _, _ in l}
    roster = {k.rsplit("_", 1)[1] for k in roster}
    for d, tr in ser["tracks"].items():
        x = [p[3] / 60 if p else np.nan for p in tr]
        y = [math.hypot(p[0] + 615, p[1]) if p else np.nan for p in tr]
        line = d in roster
        if not line:
            b.plot(x, y, color="#c3c7cc", lw=0.6, zorder=1)
    hl = sorted(roster, key=int)[6]
    for d, tr in ser["tracks"].items():
        if d in roster:
            x = [p[3] / 60 if p else np.nan for p in tr]; y = [math.hypot(p[0] + 615, p[1]) if p else np.nan for p in tr]
            b.plot(x, y, color=ORANGE if d == hl else BLUE, lw=1.6 if d == hl else 0.55, alpha=1 if d == hl else 0.65, zorder=4 if d == hl else 2)
    b.set_xlim(0, math.ceil(ser["topology"][-1][0] / 60)); b.set_ylim(0, None); b.set_xlabel("Mission time (min)"); b.set_ylabel("Distance from GCS (m)")
    b.legend([Line2D([], [], color=BLUE, lw=0.8), Line2D([], [], color=ORANGE, lw=1.6), Line2D([], [], color="#c3c7cc", lw=0.8)],
             ["line drones", "one line drone", "outer search"], loc="upper left", bbox_to_anchor=(0.0, 1.015), ncol=3, handlelength=1.2,
             columnspacing=0.8, handletextpad=0.4, fontsize=6.8)
    b.set_ylim(0, 1420)
    panel(b, "b", "Rotation: each drone's distance over time", x=-0.16)
    save(fig, "fig6_line_and_rotation.png")


# ---------------------------------------------------------------- figure 4: robustness
def fig4():
    c = twin()
    fig, axs = plt.subplots(2, 2, figsize=(W, 4.5)); fig.subplots_adjust(left=0.085, right=0.985, top=0.94, bottom=0.095, wspace=0.27, hspace=0.46)
    for ax, key, sc, lab in ((axs[0, 0], "in_deadline", 1, "Reports within 10 s (of 10)"), (axs[0, 1], "connectivity", 100, "Airborne time with a route (%)")):
        for rc, col, dx in ((100, BLUE, 0.0),):
            m = []
            for k, p in enumerate(("baseline", "fail1", "fail2", "fail3")):
                v = np.array([r["metrics"][key] * sc for r in c[(rc, p)]])
                ax.scatter(k + dx + RNG.uniform(-0.045, 0.045, len(v)), v, s=7, color=col, alpha=0.3, lw=0, zorder=2)
                mu, l, h = boot(v); m.append(mu)
                ax.plot([k + dx] * 2, [l, h], color=col, lw=1.3, zorder=3)
            ax.plot(np.arange(4) + dx, m, color=col, marker="o", ms=4, mec="white", mew=0.6, lw=1.0, zorder=4, label=f"$R_{{COMM}}$ {rc} m")
        ax.set_xticks(range(4)); ax.set_xlabel("Drones switched off at once"); ax.set_ylabel(lab); ax.grid(axis="y")
    axs[0, 0].set_ylim(0, 10.4); axs[0, 1].set_ylim(60, 90)
    panel(axs[0, 0], "a", "Timeliness", -0.15); panel(axs[0, 1], "b", "Connectivity", -0.15)
    ax = axs[1, 0]
    for p, col, ls in (("fail1", "#8fb3da", "-"), ("fail2", BLUE, "-"), ("fail3", "#0f3a6b", "-"), ("combined", ORANGE, (0, (4, 1.5)))):
        x = np.sort([l["recovery_s"] / 60 for r in c[(100, p)] for l in r["metrics"]["conveyor_losses"] if l["recovery_s"] is not None])
        ax.step(np.r_[0, x, 27], np.r_[0, np.arange(1, len(x) + 1) / len(x), 1], where="post", color=col, ls=ls, lw=1.3,
                label=f"{dict(fail1='1 loss', fail2='2 losses', fail3='3 losses', combined='combined')[p]} (n = {len(x)})")
    ax.set_xlim(0, 26); ax.set_ylim(0, 1.02); ax.set_xlabel("Time until every slot is held again (min)"); ax.set_ylabel("Share of losses healed")
    ax.yaxis.set_major_formatter(mt.PercentFormatter(1)); ax.grid(axis="y"); ax.legend(loc="lower right", handlelength=1.6)
    panel(ax, "c", "Recovery from a lost drone", -0.15)
    ax = axs[1, 1]; cells = {}
    for p in SEV.glob("rec_sev_1km/conveyor_bercurve_*.json"):
        r = json.loads(p.read_text()); cells.setdefault(float(r["profile"].split("_")[1]), []).append(r["metrics"])
    cells[0.0] = [r["metrics"] for r in c[(100, "baseline")]]
    xs = sorted(cells); X = np.arange(len(xs))
    for key, col, lab, mk in (("sites_found", TEAL, "sites found", "s"), ("in_deadline", ORANGE, "reports within 10 s", "o")):
        v = [boot([m[key] for m in cells[x]]) for x in xs]
        ax.plot(X, [a for a, _, _ in v], color=col, marker=mk, ms=4, mec="white", mew=0.6, lw=1.1, label=lab, zorder=3)
        ax.vlines(X, [l for _, l, _ in v], [h for _, _, h in v], color=col, lw=1.3)
    ax.set_xticks(X); ax.set_xticklabels(["0"] + [f"$10^{{{round(math.log10(x))}}}$" for x in xs[1:]]); ax.set_ylim(-0.3, 10.6)
    ax.set_xlabel("Bit-error rate on every link, from take-off"); ax.set_ylabel("Count (of 10)"); ax.grid(axis="y"); ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.05), handlelength=1.6)
    panel(ax, "d", "Radio severity", -0.15)
    save(fig, "fig10_robustness.png")


# ---------------------------------------------------------------- figure 5: effect of each disturbance (paired)
PROF = [("ber_1e-4", "Bit errors, BER $10^{-4}$"), ("loss_20", "Packet loss, 20 %"), ("emergency", "New emergency region"), ("gcs_outage", "GCS outage, 90 s"),
        ("fail1", "1 drone lost"), ("fail2", "2 drones lost"), ("fail3", "3 drones lost"), ("combined", "All combined")]


def effects():
    c = twin(); extra = {}
    for p in (RERUN / "rec_loss_1km").glob("conveyor_loss_20_r100_*.json"):
        r = json.loads(p.read_text()); extra[r["seed"]] = r
    c[(100, "loss_20")] = [extra[s] for s in sorted(extra)]
    base = {r["seed"]: r for r in c[(100, "baseline")]}
    out = {}
    for p, _ in PROF:
        rs = c[(100, p)]
        g = lambda f: boot([f(r) - f(base[r["seed"]]) for r in rs])
        out[p] = {"n": len(rs), "sites": g(lambda r: min(r["metrics"]["sites_found"], 10)), "in10": g(lambda r: r["metrics"]["in_deadline"]),
                  "conn": g(lambda r: 100 * r["metrics"]["connectivity"]), "pdr": g(lambda r: 100 * r["network"]["report"]["pdr"]),
                  "hard": sum(r["metrics"][k] for r in rs for k in ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime"))}
    return out


def fig5():
    e = effects(); fig, axs = plt.subplots(1, 3, figsize=(W, 2.35), sharey=True)
    fig.subplots_adjust(left=0.235, right=0.985, top=0.87, bottom=0.185, wspace=0.12)
    y = np.arange(len(PROF))[::-1]
    for ax, k, lab, lim in ((axs[0], "sites", "Δ sites found (of 10)", (-2.6, 0.6)), (axs[1], "in10", "Δ reports within 10 s (of 10)", (-2.6, 0.6)),
                            (axs[2], "conn", "Δ time with a route (points)", (-11, 2))):
        ax.axvline(0, color=INK2, lw=0.7, zorder=1)
        for yy, (p, _) in zip(y, PROF):
            m, l, h = e[p][k]
            ax.plot([l, h], [yy, yy], color=BLUE, lw=1.3, zorder=2); ax.plot([m], [yy], "o", ms=4.2, color=BLUE, mec="white", mew=0.6, zorder=3)
        ax.set_xlim(*lim); ax.set_xlabel(lab); ax.grid(axis="x"); ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
    axs[0].set_yticks(y); axs[0].set_yticklabels([l for _, l in PROF], color=INK)
    for ax, a, t in zip(axs, "abc", ("Completion", "Timeliness", "Connectivity")):
        panel(ax, a, t)
    save(fig, "fig9_paired_effects.png")


# ---------------------------------------------------------------- figure 6: separation
def fig6():
    c = twin(); f = flights()
    fig = plt.figure(figsize=(W, 3.1)); a = fig.add_axes([0.175, 0.14, 0.375, 0.765]); b = fig.add_axes([0.665, 0.14, 0.325, 0.765])
    order = ["baseline", "fail1", "fail2", "fail3", "gcs_outage", "ber_1e-4", "emergency", "combined"]
    names = ["undisturbed", "1 drone lost", "2 drones lost", "3 drones lost", "GCS outage", "bit errors", "emergency", "combined"]
    for i, p in enumerate(order):
        for rc, col, dy in ((100, BLUE, 0.0),):
            v = [r["metrics"]["min_sep_m"] for r in c[(rc, p)]]
            a.scatter(v, len(order) - 1 - i + dy + RNG.uniform(-0.09, 0.09, len(v)), s=8, color=col, alpha=0.6, lw=0)
    a.set_yticks(range(len(order))); a.set_yticklabels(names[::-1], color=INK); a.tick_params(axis="y", length=0); a.spines["left"].set_visible(False)
    a.axvline(20, color=RED, lw=0.9); a.axvline(25, color=GREY, lw=0.7, ls=(0, (3, 2)))
    a.text(20.07, 7.62, "$R_{SAFE}$", color=RED, fontsize=7, va="bottom"); a.text(24.95, 7.62, "planned", color=INK2, fontsize=7, va="bottom", ha="right")
    a.set_xlim(19, 25.6); a.set_ylim(-0.6, 7.6); a.grid(axis="x"); a.set_xlabel("Closest airborne pair per flight (m)")
    a.set_title("", pad=0); panel(a, "a", "Twin, 80 flights, hand-in flight code", x=-0.4, y=1.055)
    ids = [k for k in ("A", "B", "B2", "P1", "P2", "Q2", "Q1", "M1", "Q4", "Q5", "Q3", "Q7", "q3f", "b100", "q3e", "b100h", "q3h") if k in f]
    for i, k in enumerate(ids):
        v, rs = f[k]["pose"]["min_sep_m"], f[k]["R_SAFE"]; y = len(ids) - 1 - i; bad = v < rs
        b.plot([rs, v], [y, y], color=RED if bad else LBLUE, lw=1.4, zorder=1)
        b.plot([rs, rs], [y - 0.28, y + 0.28], color=INK2, lw=1.0, zorder=2)
        b.plot([v], [y], "X" if bad else "o", ms=5 if bad else 4.2, color=RED if bad else BLUE, mec="white", mew=0.5, zorder=3)
        b.text(30.6, y, f"{v:.1f}", ha="right", va="center", fontsize=7, color=RED if bad else INK)
    b.set_yticks(range(len(ids))); b.set_yticklabels([("b100 (hand-in)" if k == "b100h" else "b100a" if k == "b100" and "b100h" in ids else LABEL.get(k, k)) for k in ids[::-1]], color=INK)
    b.tick_params(axis="y", length=0); b.spines["left"].set_visible(False); b.set_xlim(0, 30.8); b.set_xticks([0, 5, 10, 15, 20, 25]); b.set_ylim(-0.7, len(ids) - 0.3); b.set_xlabel("Closest airborne pair (m)")
    b.legend([Line2D([], [], color=INK2, marker="|", ls="", ms=6), Line2D([], [], marker="o", ls="", color=BLUE, ms=4), Line2D([], [], marker="X", ls="", color=RED, ms=4.5)],
             ["limit in force", "held", "broken"], loc="lower left", bbox_to_anchor=(-0.03, 0.06), handletextpad=0.1, labelspacing=0.2)
    panel(b, "b", f"uavsim, {len(ids)} flights on the 1 km forest", x=-0.3, y=1.055)
    save(fig, "fig11_separation.png")


# ---------------------------------------------------------------- figure 7: one disturbed flight, three signals
def _dist(fl):
    t0, o, out = fl["t0"], {}, []
    for e in fl["disturbance"]:
        if e["ev"] != "disturbance":
            continue
        m = (e["t"] - t0) / 60; k = e["kind"]
        if k == "gcs_outage": o["o"] = m
        elif k == "gcs_restored": out.append(("GCS radio off", o.pop("o"), m))
        elif k == "param" and e["name"] == "loss":
            if e["value"]: o["l"] = m
            else: out.append(("20 % packet loss", o.pop("l"), m))
        elif k == "uav_failure": out.append(("gate relay off" if e.get("slot_kind") == "link" else "search drone off", m, m))
        elif k == "emergency": out.append(("emergency region", m, m))
    return out


def fig7():
    fid = pick()[1]; s = series(fid); fl = flights()[fid]; D = _dist(fl)
    fig, axs = plt.subplots(3, 1, figsize=(W, 2.85), sharex=True, gridspec_kw={"height_ratios": [1.5, 0.85, 1.2]})
    fig.subplots_adjust(left=0.085, right=0.985, top=0.86, bottom=0.135, hspace=0.2)
    t = np.array([x[0] for x in s["topology"]]) / 60; air = np.array([x[1] for x in s["topology"]]); con = np.array([x[2] for x in s["topology"]]); q = np.array([x[3] for x in s["topology"]])
    axs[0].fill_between(t, air, step="post", color="#dfe3e8", lw=0); axs[0].fill_between(t, con, step="post", color=BLUE, alpha=0.85, lw=0)
    axs[0].set_ylabel("Drones"); axs[0].set_ylim(0, 24)
    axs[0].legend([Rectangle((0, 0), 1, 1, fc=BLUE, alpha=0.85), Rectangle((0, 0), 1, 1, fc="#dfe3e8")], ["with a route to the GCS", "airborne, out of contact"],
                  loc="upper right", ncol=2, handlelength=1, columnspacing=1.2, bbox_to_anchor=(1.0, 1.04))
    axs[1].fill_between(t, q, step="post", color=ORANGE, alpha=0.35, lw=0); axs[1].step(t, q, where="post", color=ORANGE, lw=0.8); axs[1].set_ylabel("Queued"); axs[1].set_ylim(0, None)
    x, y = zip(*s["sep"]); x = np.array(x) / 60
    axs[2].plot(x, np.minimum(y, 80), color=BLUE, lw=0.9); axs[2].axhline(fl["R_SAFE"], color=RED, lw=0.9)
    axs[2].axhspan(0, fl["R_SAFE"], color=RED, alpha=0.06, lw=0); axs[2].text(0.3, 18.6, "$R_{SAFE}$ 20 m", color=RED, fontsize=7, va="top")
    k = int(np.argmin(y)); axs[2].plot([x[k]], [y[k]], "o", ms=3.8, color=BLUE, mec="white", mew=0.5)
    axs[2].annotate(f"minimum {fl['pose']['min_sep_m']:.2f} m", (x[k], y[k]), xytext=(x[k] + 0.6, 9), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5, color=INK2), va="center")
    axs[2].set_ylabel("Pair (m)"); axs[2].set_ylim(0, 82); axs[2].set_xlabel("Mission time (min)")
    for a, l in zip(axs, "abc"):
        a.text(-0.075, 1.0, f"({l})", transform=a.transAxes, fontweight="bold", fontsize=8.5, va="bottom")
        for _, p0, p1 in D:
            if p1 > p0: a.axvspan(p0, p1, color=BAND, lw=0, zorder=0)
            else: a.axvline(p0, color=INK2, lw=0.7, ls=(0, (2, 2)), zorder=3)
    for n, (lab, p0, p1) in enumerate(sorted(D, key=lambda d: d[1])):
        axs[0].annotate(lab, ((p0 + p1) / 2, 1.0), xycoords=("data", "axes fraction"), xytext=(0, 4 + 11 * (n % 2)), textcoords="offset points", ha="center", va="bottom", fontsize=7, color=INK)
    axs[2].set_xlim(0, t[-1]); axs[2].xaxis.set_major_locator(mt.MultipleLocator(5))
    save(fig, "fig7_disturbed_flight.png")


# ---------------------------------------------------------------- figure 8: trajectories, both flights
def fig8():
    F = flights(); ids = pick()
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.75), sharey=True); fig.subplots_adjust(left=0.08, right=0.99, top=0.91, bottom=0.2, wspace=0.06)
    for ax, fid, l in zip(axs, ids, "ab"):
        _map(ax); fl, s = F[fid], series(fid)
        for tr in s["tracks"].values():
            ax.plot([p[0] if p else np.nan for p in tr], [p[1] if p else np.nan for p in tr], color=BLUE, lw=0.3, alpha=0.45, zorder=1)
        hits = fl["mission"]["hits"]
        for r in fl["rois"]:
            h = hits.get(str(r["id"])); fast = h and h["img_latency_s"] is not None and h["img_latency_s"] <= 10
            ax.scatter(*r["xy"], s=24, marker="o" if h else "X", color=TEAL if fast else (ORANGE if h else "white"), edgecolor="white" if h else RED, lw=0.7, zorder=6)
        for e in fl["disturbance"]:
            if e["ev"] == "disturbance" and e["kind"] == "emergency":
                ax.scatter([e["x"]], [e["y"]], marker="D", s=20, fc="none", ec=INK, lw=1.0, zorder=7)
        panel(ax, l, {0: "Undisturbed", 1: "Four disturbances"}[ids.index(fid)] + f" ({LABEL[fid]}, code {fl['code']})", x=0)
    axs[1].set_ylabel("")
    h = [Line2D([], [], color=BLUE, lw=0.8), Line2D([], [], marker="o", ls="", color=TEAL, ms=5), Line2D([], [], marker="o", ls="", color=ORANGE, ms=5),
         Line2D([], [], marker="X", ls="", mfc="white", mec=RED, ms=5.5), Line2D([], [], marker="D", ls="", mfc="none", mec=INK, ms=4.5), Line2D([], [], color=INK2, lw=0.7, ls=(0, (4, 2)))]
    fig.legend(h, ["drone tracks", "site, image within 10 s", "site, reported later", "site not found", "emergency region", "geofence"], loc="lower center", ncol=6,
               bbox_to_anchor=(0.53, -0.005), handlelength=1.3, columnspacing=1.0, handletextpad=0.35, fontsize=7)
    save(fig, "fig12_trajectories.png")


# ---------------------------------------------------------------- figure 9: coverage over time
def fig9():
    F = flights(); ids = pick()
    fig = plt.figure(figsize=(W, 2.75)); a = fig.add_axes([0.08, 0.16, 0.43, 0.74]); b = fig.add_axes([0.565, 0.16, 0.34, 0.74]); cb = fig.add_axes([0.9, 0.2, 0.014, 0.66])
    for fid, col, ls, lab in ((ids[0], BLUE, "-", "undisturbed"), (ids[1], ORANGE, (0, (4, 1.5)), "four disturbances")):
        s = series(fid); t, v = zip(*s["coverage"]); a.plot(np.array(t) / 60, 100 * np.array(v), color=col, ls=ls, label=f"{lab} ({LABEL[fid]}): {100 * v[-1]:.1f} %")
    a.axvline(30, color=GREY, lw=0.7, ls=(0, (3, 2))); a.text(30.5, 62, "last site\nappears", fontsize=6.8, ha="left", va="center", color=INK2)
    a.set_xlim(0, 47); a.set_ylim(0, 101); a.set_xlabel("Mission time (min)"); a.set_ylabel("Forest seen at least once (%)"); a.grid(axis="y"); a.legend(loc="lower right", bbox_to_anchor=(1.0, 0.02), handlelength=1.8)
    panel(a, "a", "Cumulative camera coverage", -0.15)
    g = np.array([[np.nan if v is None else v / 60 for v in r] for r in series(ids[0])["first"]])
    cm = BLUES.copy(); cm.set_bad("white")
    im = b.imshow(g, origin="lower", extent=(-500, 500, -500, 500), cmap=cm, vmin=0, vmax=30, interpolation="nearest")
    b.set_xticks([-500, 0, 500]); b.set_yticks([-500, 0, 500]); b.set_xlabel("East (m)"); b.set_ylabel("North (m)", labelpad=-6)
    c = fig.colorbar(im, cax=cb, extend="max"); c.outline.set_linewidth(0.4); c.set_label("First seen (min)", fontsize=7.5); c.set_ticks([0, 10, 20, 30]); cb.tick_params(width=0.5, size=2)
    panel(b, "b", f"When each cell was first seen ({LABEL[ids[0]]})", -0.12)
    save(fig, "fig13_coverage.png")


# ---------------------------------------------------------------- figure 10: sites
def fig10():
    F = flights(); ids = pick()
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.65), sharex=True); fig.subplots_adjust(left=0.135, right=0.99, top=0.9, bottom=0.24, wspace=0.3)
    nm = {"survivor": "survivor", "wreckage": "wreckage", "tent": "tent", "crate": "crate", "signal_fire": "signal fire"}
    for ax, fid, l in zip(axs, ids, "ab"):
        fl = F[fid]; t0 = fl["t0"]; H = fl["mission"]["hits"]; rows = sorted(fl["rois"], key=lambda r: (r["appear_s"], r["id"]))
        for i, r in enumerate(rows):
            y = len(rows) - 1 - i; a = max(0, (r["appear_s"] - t0) / 60); h = H.get(str(r["id"]))
            ax.plot([a], [y], marker="|", ms=6.5, color=INK2, mew=1.0)
            if h:
                d = (h["t_detect"] - t0) / 60; lat = h["img_latency_s"]; ok = lat is not None and lat <= 10
                ax.plot([a, d], [y, y], color="#b9bec5", lw=1.2, zorder=1); ax.plot([d], [y], "o", ms=4.8, color=TEAL if ok else ORANGE, mec="white", mew=0.6, zorder=3)
                ax.text(47.5, y, f"{lat:.1f} s" if lat is not None else "no image", ha="right", va="center", fontsize=6.8, color=INK if ok else ORANGE)
            else:
                ax.text(47.5, y, "not found", ha="right", va="center", fontsize=6.8, color=RED)
        ax.set_yticks(range(len(rows))); ax.set_yticklabels([f"{r['id']}  {nm[r['type']]}" for r in rows[::-1]], color=INK, fontsize=7); ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False); ax.set_xlim(0, 48); ax.set_ylim(-0.6, 9.6); ax.grid(axis="x"); ax.set_xlabel("Mission time (min)"); ax.xaxis.set_major_locator(mt.MultipleLocator(10))
        panel(ax, l, ("Undisturbed" if l == "a" else "Four disturbances") + f" ({LABEL[fid]})", x=-0.27)
        ax.text(1.0, 1.045, "image latency", transform=ax.transAxes, ha="right", va="bottom", fontsize=6.8, color=INK2)
    fig.legend([Line2D([], [], marker="|", ls="", color=INK2, ms=6.5), Line2D([], [], marker="o", ls="", color=TEAL, ms=5), Line2D([], [], marker="o", ls="", color=ORANGE, ms=5)],
               ["site appears", "found, image at GCS within 10 s", "found, image later"], loc="lower center", ncol=3, bbox_to_anchor=(0.55, -0.01), handletextpad=0.3)
    save(fig, "fig14_sites.png")


# ---------------------------------------------------------------- figure 11: frames
def fig11():
    from PIL import Image
    B = pick()[0]                                                    # the undisturbed flight in the report
    RUN = ROOT.parent / {"b100": "uavsim_runs/b100_20261130T230149Z/mission_log/images",
                         "b100h": "uavsim_runs/b100_20261201T125910Z/b100_20261201T125910Z/mission_log/images"}[B]
    if not RUN.exists():
        print("fig11 skipped: mission-log images not on this machine"); return
    want = {"b100": [("survivor", 0, "gimbal_5_607.80_m0"), ("wreckage", 1, "gimbal_13_1099.40_m1"), ("crate", 3, "gimbal_13_2360.20_m3"), ("signal fire", 4, "gimbal_4_309.90_m4"), ("tent", 7, "gimbal_17_1839.40_m7")],
            "b100h": [("survivor", 0, "gimbal_5_607.40_m0"), ("wreckage", 1, "gimbal_13_1099.20_m1"), ("crate", 3, "gimbal_13_2360.20_m3"), ("signal fire", 4, "gimbal_4_309.70_m4"), ("tent", 7, "gimbal_18_1775.80_m7")]}[B]
    import cv2
    fl = flights()[B]; typ = {r["id"]: r["type"].replace("_", " ") for r in fl["rois"]}
    fig, axs = plt.subplots(1, len(want), figsize=(W, 1.72)); fig.subplots_adjust(left=0.003, right=0.997, top=0.99, bottom=0.2, wspace=0.04)
    for ax, (_, mid, stem) in zip(axs, want):
        im = np.array(Image.open(RUN / f"ardupilot_iris_{stem}.png").convert("RGB")); H, Wd = im.shape[:2]
        det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)) if hasattr(cv2.aruco, "ArucoDetector") else None
        cs, ii, _ = det.detectMarkers(im) if det else cv2.aruco.detectMarkers(im, cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50))
        ii = [] if ii is None else ii.flatten().tolist(); k = ii.index(mid); p = cs[k].reshape(4, 2); cx, cy = p.mean(0); R = 72
        x0 = int(np.clip(cx - R, 0, Wd - 2 * R)); y0 = int(np.clip(cy - R, 0, H - 2 * R))
        ax.imshow(im[y0:y0 + 2 * R, x0:x0 + 2 * R], interpolation="lanczos"); q = np.r_[p, p[:1]] - [x0, y0]
        ax.plot(q[:, 0], q[:, 1], color="#ff7a1a", lw=1.2); ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values(): sp.set_visible(False)
        t = float(stem.split("_")[2]) - fl["t0"]
        ax.set_xlabel(f"{typ[mid]} (id {mid})\ndrone {stem.split('_')[1]}, {int(t // 60)}:{int(t % 60):02d} min", fontsize=7, labelpad=2, linespacing=1.25)
    save(fig, "fig15_camera_frames.png")


# ---------------------------------------------------------------- figure 12: design comparison
def fig12():
    c = twin(); fr = {}
    for p in (ROOT / "eval_results/final_t3t5_20261130/rec_t5").glob("frontier_*.json"):
        r = json.loads(p.read_text())
        if "metrics" in r: fr.setdefault((int(r["R_COMM"]), r["profile"]), []).append(r)
    rows = [(100, "baseline", "undisturbed"), (100, "fail1", "1 drone lost")]
    mets = [("Sites found (of 10)", lambda m: min(m["sites_found"], 10), (0, 10.4)), ("Reports within 10 s (of 10)", lambda m: m["in_deadline"], (-0.3, 10.4)),
            ("Time with a route (%)", lambda m: 100 * m["connectivity"], (0, 100)), ("Breaches per flight", lambda m: m["separation_violations"], (-0.3, 8))]
    fig, axs = plt.subplots(1, 4, figsize=(W, 1.55), sharey=True); fig.subplots_adjust(left=0.125, right=0.99, top=0.86, bottom=0.42, wspace=0.13)
    for ax, (lab, f, lim) in zip(axs, mets):
        for i, (rc, p, _) in enumerate(rows):
            y = len(rows) - 1 - i; a = [f(r["metrics"]) for r in c[(rc, p)] if r["seed"] <= 5]; b = [f(r["metrics"]) for r in fr[(rc, p)]]
            ax.plot([np.mean(b), np.mean(a)], [y, y], color="#c3c7cc", lw=1.4, zorder=1)
            for v, col, mk in ((b, ORANGE, "s"), (a, BLUE, "o")):
                ax.scatter(v, [y + RNG.uniform(-0.12, 0.12) for _ in v], s=5, color=col, alpha=0.35, lw=0, zorder=2); ax.plot([np.mean(v)], [y], mk, ms=5, color=col, mec="white", mew=0.6, zorder=3)
        ax.set_xlim(*lim); ax.set_xlabel(lab, fontsize=7.2); ax.grid(axis="x"); ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0); ax.set_ylim(-0.5, 1.5)
    axs[0].set_yticks(range(2)); axs[0].set_yticklabels([r[2] for r in rows[::-1]], color=INK)
    for ax, l in zip(axs, "abcd"): panel(ax, l)
    fig.legend([Line2D([], [], marker="o", ls="", color=BLUE, ms=5), Line2D([], [], marker="s", ls="", color=ORANGE, ms=5)], ["pivot relay line (final)", "separate searchers and relays (earlier design)"],
               loc="lower center", ncol=2, bbox_to_anchor=(0.58, -0.01), handletextpad=0.2)
    save(fig, "fig16_design_comparison.png")


# ---------------------------------------------------------------- the console, replayed from a flight's log
def console():
    """Full-window captures (1920 x 1080 at 2x) of the console replaying q3h: tools/replay_uavsim.py at T+25:48 and T+26:32."""
    from PIL import Image
    for f, out, marks in (("console_map_q3h.jpg", "fig3_console_map.jpg", ((622, 690), (622, 1180), (2335, 200), (2640, 1300), (3030, 1870), (3790, 985), (3790, 1115), (735, 1985))),
                          ("console_3d_q3h.jpg", "fig4_console_3d.jpg", ())):
        fig = plt.figure(figsize=(W, W * 9 / 16)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(Image.open(OUT / f), interpolation="lanczos", aspect="auto"); ax.axis("off")
        for n, (x, y) in enumerate(marks, 1):
            ax.text(x, y, str(n), ha="center", va="center", fontsize=6.5, fontweight="bold", color="white", bbox=dict(boxstyle="circle,pad=0.22", fc=ORANGE, ec="white", lw=0.7))
        fig.savefig(OUT / out, dpi=480, pil_kwargs=dict(quality=90, subsampling=0)); plt.close(fig); print("wrote", out)


def sweep():
    """Six frames of the console's cinema view replaying b100 on 28a8ae8 (the hand-in log), camera fixed, black bars trimmed: tools/replay_uavsim.py --speed 8."""
    from PIL import Image
    ims = [(t, Image.open(OUT / f"sweep_b100_{t}.jpg")) for t in ("0901", "1102", "1300", "1500", "1701", "1901")]
    w, g, lab = 0.326, 0.011, 0.17; hi = w * W * ims[0][1].height / ims[0][1].width; FH = 2 * (hi + lab) + 0.06
    fig = plt.figure(figsize=(W, FH))
    for k, (t, im) in enumerate(ims):
        x, y = (k % 3) * (w + g), (1 - (lab + hi) / FH if k < 3 else 0.0)
        ax = fig.add_axes([x, y, w, hi / FH]); ax.axis("off"); ax.imshow(im, interpolation="lanczos", aspect="auto")
        fig.text(x, y + hi / FH + 0.008, f"T+{int(t[:2])}:{t[2:]}", fontsize=7.5, va="bottom")
    fig.savefig(OUT / "fig5_sweep.jpg", dpi=480, pil_kwargs=dict(quality=90, subsampling=0)); plt.close(fig); print("wrote fig5_sweep.jpg")


# ---------------------------------------------------------------- the relay break, from the log
def relay_break():
    """The disturbed flight around the gate relay's switch-off: positions, one-minute trails and radio links as the runner logged them, over
    the organisers' own tree positions (their roi_forest.yaml, drawn only if their checkout is beside the repository)."""
    import gzip
    import yaml
    fid = pick()[1]; spare = {"q3f": "20", "q3h": "23"}[fid]                  # the spare that bridges the gate
    times = {"q3f": (1495, 1580, 1630, 1645), "q3h": (1495, 1525, 1560, 1590)}[fid]
    evs = [json.loads(x) for x in gzip.open(ROOT / "eval_results" / {"q3f": "uavsim_q3f_20261201", "q3h": "uavsim_q3h_20261202"}[fid] / "events.jsonl.gz", "rt") if x.strip()]
    t0 = next(e["t_start"] for e in evs if e.get("ev") == "conveyor_schedule" and "t_start" in e)
    off = next(e["t"] for e in evs if e.get("ev") == "switched_off" and e["drone"].endswith("_9")) - t0
    sts = [e for e in evs if e.get("ev") == "state" and "drones" in e]; tops = [e for e in evs if e.get("ev") == "topology"]
    f = ROOT.parent / "upstream/uavsim/worlds/fragments/roi_forest.yaml"
    trees = np.array(yaml.safe_load(f.read_text())["trees"], float) if f.exists() else np.zeros((0, 2))
    sh = lambda k: k.rsplit("_", 1)[-1]
    X, Y = (-680, 515), (-515, 225)
    fig, axs = plt.subplots(2, 2, figsize=(W, 4.0), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.08, right=0.99, top=0.945, bottom=0.155, wspace=0.06, hspace=0.16)
    for ax, l, t, title in zip(axs.flat, "abcd", times, ("before", "gate relay off", "spare on its way", "spare in place")):
        s = min(sts, key=lambda e: abs(e["t"] - t0 - t)); T = min(tops, key=lambda e: abs(e["t"] - s["t"]))
        pos = {k: v["pos"][:2] for k, v in s["drones"].items()}; pos["GCS"] = [-615.0, 0.0]
        conn, air = set(T["connected"]), set(T["airborne"])
        ax.scatter(trees[:, 0], trees[:, 1], s=1.6, color="#c9d2c4", lw=0, zorder=0); _fence(ax, 0.6)
        past = [e for e in sts if s["t"] - 60 <= e["t"] <= s["t"]]
        for k in air:
            P = np.array([e["drones"][k]["pos"][:2] for e in past if k in e["drones"]])
            ax.plot(P[:, 0], P[:, 1], color="#9aa0a7", lw=0.5, zorder=1)
        for p, q, *_ in T["links"]:
            if not {p, q} <= air | {"GCS"} or {p, q} & {"GCS"} and not ({p, q} & conn): continue
            on = {p, q} <= conn | {"GCS"}
            ax.plot(*zip(pos[p], pos[q]), color=BLUE if on else GREY, lw=0.9, ls="-" if on else (0, (2, 2)), zorder=3)
        for k in air:
            hl = sh(k) == spare
            if pos[k][1] > Y[1] - 12: continue                         # north of the map: counted, not drawn
            ax.plot(*pos[k], marker="D" if hl else "o", ms=4.6 if hl else 3.6, color=ORANGE if hl else (BLUE if k in conn else "white"), mec="white" if k in conn or hl else INK2, mew=0.5 if k in conn or hl else 0.7, zorder=6 if hl else 5)
        ax.plot(*pos["GCS"], marker="s", ms=4.6, color=INK, zorder=6)
        if t > off:
            ax.plot(*pos[next(k for k in pos if sh(k) == "9")], marker="x", ms=7.5, mew=1.3, color=RED, zorder=7)
        ax.set_xlim(*X); ax.set_ylim(*Y); ax.set_aspect("equal"); ax.set_xticks([-500, -250, 0, 250, 500]); ax.set_yticks([-500, -250, 0])
        m = s["t"] - t0; nl = sum(1 for k in air if k in conn)
        panel(ax, l, f"T+{int(m // 60)}:{int(m % 60):02d}, {title}: {nl} of {len(air)} connected", y=1.01)
        print(l, round(m, 1), nl, len(air), round(s["t"] - T["t"], 2), len(past), len(trees))
    for ax in axs[1]: ax.set_xlabel("East (m)")
    for ax in axs[:, 0]: ax.set_ylabel("North (m)", labelpad=1)
    h = [Line2D([], [], marker="s", ls="", color=INK, ms=4.6), Line2D([], [], color=BLUE, lw=0.9, marker="o", mec="white", ms=4.2), Line2D([], [], color=GREY, lw=0.9, ls=(0, (2, 2)), marker="o", mfc="white", mec=INK2, ms=4),
         Line2D([], [], marker="D", ls="", color=ORANGE, ms=4.6), Line2D([], [], marker="x", ls="", color=RED, mew=1.3, ms=5.5), Line2D([], [], color="#9aa0a7", lw=0.6), Line2D([], [], marker=".", ls="", color="#c9d2c4", ms=4)]
    fig.legend(h, ["GCS", "route to GCS", "no route", "spare", "switched off", "last 60 s", "tree"], loc="lower center", ncol=7, bbox_to_anchor=(0.53, -0.008), handlelength=1.6, columnspacing=1.2, handletextpad=0.4, fontsize=7)
    save(fig, "fig8_relay_break.png")


ALL = dict(console=console, sweep=sweep, relay_break=relay_break, fig1=fig1, fig2=fig2, fig3=fig3, fig4=fig4, fig5=fig5, fig6=fig6, fig7=fig7, fig8=fig8, fig9=fig9, fig10=fig10, fig11=fig11, fig12=fig12)
if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for n in sys.argv[1:] or ALL:
        ALL[n]()
