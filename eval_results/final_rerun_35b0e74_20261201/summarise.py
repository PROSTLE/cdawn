"""Twin tables for the Stage 2 report's packet-loss row (template §7), comms-severity curve (§7.3) and mid-flight BER
jump, re-flown on the hand-in code 35b0e74, 1 km only (twin only: no `uavsim` number here).

    python summarise.py [<this folder>]

Copied from eval_results/final_extra_20261130/summarise.py (flown on 81beeb5); changes:
- 1 km only (03 S73): the 500 m packet-loss part is dropped.
- Baselines come from ../final_91f_20261130/rec_1km/ (91f002d). 35b0e74 makes the same decisions as 91f002d when no
  emergency is marked (eval_results/emergency_dispatch_20261201/ gate 2), and no profile here marks one. The kept-log
  `combined` flight carries a mark and is checked against ../emergency_dispatch_20261201/records/ab2a26b/ (same flying
  code as 35b0e74).
- Records are `conveyor_*.json`; each has a `fence_<tag>.json` beside it (fence_watch.py: every pose against the
  organisers' geofence, 03 S72). table_fence.md has one row per set and cell.
- table_vs_81beeb5.md: every headline number against the same flights on 81beeb5 (../final_extra_20261130/ and its
  baselines ../final_20261129/rec_1km/).
- logs_check.md: the kept-log flights (R_COMM 100, mission log on) against the same flights with the log off.

Writes beside the records:
  table_packet_loss.md   `loss_20` (20 % of every link's attempts lost from 300 s), R_COMM 50 and 100, seeds 1-10
  table_severity.md      bit-error rate 0 (baseline), 1e-3, 1e-2, 1e-1 at R_COMM 50, seeds 1-5
  severity.csv, severity.png   the severity curve: sites found, reports inside 10 s, route to the mast against BER
  table_berjump.md       BER 1e-1 from 1200 s to the end (berjump) or to 1500 s (berpulse), seeds 1-5
  table_fence.md, table_vs_81beeb5.md, logs_check.md

Definitions are ../final_91f_20261130/summarise.py's. Sites are counted over marker-plate sites only.
- sites found: matched reports of the marker-plate sites; completion rate = found / marker-plate sites.
- inside 10 s: reports that reached the GCS within 10 s of detection (`in_deadline`).
- PDR (reports): delivered / originated `report` packets (the twin's `mission_end` network counts).
- detect→GCS p50: median seconds from detection to the report at the GCS.
- route to the mast: share of airborne drone-time with a route to the GCS (`connectivity`).
- hard-constraint events: collisions + separation violations + geofence exits + flat batteries + sorties over T_MAX.
- closest pair: the twin's minimum 3-D distance between two airborne drones over the flight.
"""
import csv, json, statistics as st, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
FINAL = ROOT.parent / "final_91f_20261130"
FINAL_L = "../final_91f_20261130/rec_1km"
OLD = ROOT.parent / "final_extra_20261130"
OLD_FINAL = ROOT.parent / "final_20261129"
EMERG = ROOT.parent / "emergency_dispatch_20261201" / "records" / "ab2a26b"
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
BERS = [("baseline", 0.0), ("bercurve_1e-3", 1e-3), ("bercurve_1e-2", 1e-2), ("bercurve_1e-1", 1e-1)]


def load(d, label, fleet=None, profiles=None):
    cells, bad = defaultdict(list), []
    if not d.exists():
        return cells, bad
    for p in sorted(d.glob("conveyor_*.json")):
        r = json.loads(p.read_text())
        if "metrics" not in r:
            bad.append((p.name, (r.get("error") or "")[-200:]))
            continue
        if fleet is not None and r.get("fleet") != fleet:
            continue
        if profiles is not None and r["profile"] not in profiles:
            continue
        r["_path"] = f"{label}/{p.name}"
        cells[(r["R_COMM"], r["profile"])].append(r)
    for k in cells:
        cells[k].sort(key=lambda r: r["seed"])
    return cells, bad


def ms(xs, n=2):
    xs = [x for x in xs if x is not None]
    if not xs:
        return "—"
    if len(xs) == 1:
        return f"{xs[0]:.{n}f}"
    return f"{st.mean(xs):.{n}f} ± {st.stdev(xs):.{n}f}"


def plates(m):
    """Marker-plate sites: spawned minus the twin's plateless emergency survivors."""
    return m["sites_spawned"] - (m.get("emergencies") or 0)


def found(m):
    return m["sites_found"]


def comp(m):
    return found(m) / plates(m) if plates(m) else None


def pdr(r, kind="report"):
    return ((r.get("network") or {}).get(kind) or {}).get("pdr")


def hard(m):
    return sum(m.get(h) or 0 for h in HARD)


def recovery(rs):
    rec, never, n = [], 0, 0
    for r in rs:
        for x in r["metrics"].get("conveyor_losses") or []:
            if x.get("after_line_end"):
                continue
            n += 1
            if x.get("never"):
                never += 1
            elif x.get("recovery_s") is not None:
                rec.append(x["recovery_s"])
    if not n:
        return "—"
    return (ms(rec, 0) + f" s (n {len(rec)})" if rec else "—") + (f" ; {never} never" if never else "")


def row(p, rs, seeds_note=""):
    m = [r["metrics"] for r in rs]
    npdr = sum(1 for r in rs if pdr(r) is not None)
    seps = [x["min_sep_m"] for x in m if x.get("min_sep_m") is not None]
    pl = sorted({plates(x) for x in m})
    return (f"| {p}{seeds_note} | {len(rs)} | {ms([found(x) for x in m])} of {pl[0] if len(pl) == 1 else pl} | "
            f"{ms([comp(x) for x in m], 3)} | {ms([x['priority_score'] for x in m], 3)} | "
            f"{ms([x['in_deadline'] for x in m])} | {ms([pdr(r) for r in rs], 3)}{'' if npdr == len(rs) else f' (n {npdr})'} | "
            f"{ms([x['detect_to_gcs_p50_s'] for x in m], 1)} | {ms([x['connectivity'] for x in m], 3)} | "
            f"{ms([x['downtime_s'] for x in m], 0)} | {ms([x['relay_reallocations'] for x in m], 1)} | {recovery(rs)} | "
            f"{min(seps):.2f} | {sum(hard(x) for x in m)} | {max(x['longest_sortie_s'] for x in m):.1f} |")


HEAD = ("| profile | flights | sites found (marker-plate) | completion rate | priority score | inside 10 s | PDR (reports) | "
        "detect→GCS p50 (s) | route to the mast | downtime (drone-s) | relay reallocations | recovery (s) | "
        "closest pair min (m) | hard-constraint events | longest sortie max (s) |\n|" + "---|" * 15)


def delta(base, rs, key, n=2, fn=None):
    b = {r["seed"]: r["metrics"] for r in base}
    get = fn or (lambda m: m.get(key))
    xs = [get(r["metrics"]) - get(b[r["seed"]]) for r in rs if r["seed"] in b
          and get(r["metrics"]) is not None and get(b[r["seed"]]) is not None]
    return (("+" if xs and st.mean(xs) >= 0 else "") + ms(xs, n) + f" (n {len(xs)})") if xs else "—"


def packet_loss():
    out, notes = [], []
    worlds = [("1 km", "rec_loss_1km", 24, FINAL / "rec_1km", FINAL_L)]
    for world, d, fleet, bdir, blabel in worlds:
        cells, bad = load(ROOT / d, d)
        base, _ = load(bdir, blabel, fleet=fleet, profiles={"baseline"})
        n = sum(len(v) for v in cells.values())
        notes.append(f"- {world} (fleet {fleet}): {n} `loss_20` records in `{d}/`, {len(bad)} without metrics"
                     + "".join(f"\n  - {b[0]}: {b[1]}" for b in bad)
                     + (f"; baseline: {sum(len(v) for v in base.values())} records in `{blabel}/`" if base else
                        f"; no fleet-{fleet} baseline records found (looked in `{blabel}/`)"))
        for rc in sorted({k[0] for k in cells}):
            rs = cells[(rc, "loss_20")]
            b = base.get((rc, "baseline"), [])
            out.append(f"\n### {world}, R_COMM {rc:g} m (twin, fleet {fleet}, policy.mode conveyor, 3500 s)\n")
            out.append(HEAD)
            if b:
                out.append(row("baseline", b))
            out.append(row("loss_20", rs))
            if b:
                out.append(f"\nChange `loss_20` − baseline, same seeds (mean ± std): sites found "
                           f"{delta(b, rs, None, 2, found)}; inside 10 s {delta(b, rs, 'in_deadline')}; "
                           f"PDR (reports) {_dpdr(b, rs)}; "
                           f"detect→GCS p50 {delta(b, rs, 'detect_to_gcs_p50_s', 1)} s; "
                           f"route to the mast {delta(b, rs, 'connectivity', 3)}.")
    return out, notes


def _dpdr(base, rs):
    b = {r["seed"]: pdr(r) for r in base}
    xs = [pdr(r) - b[r["seed"]] for r in rs if pdr(r) is not None and b.get(r["seed"]) is not None]
    return (("+" if xs and st.mean(xs) >= 0 else "") + ms(xs, 3) + f" (n {len(xs)})") if xs else "—"


def severity():
    sev, bad = load(ROOT / "rec_sev_1km", "rec_sev_1km")
    base, _ = load(FINAL / "rec_1km", FINAL_L, fleet=24, profiles={"baseline"})
    seeds = sorted({r["seed"] for v in sev.values() for r in v})
    b = [r for r in base.get((50.0, "baseline"), []) if r["seed"] in seeds]
    groups = [("baseline", 0.0, b)] + [(p, ber, sev.get((50.0, p), [])) for p, ber in BERS[1:]]
    out = ["\n### 1 km, R_COMM 50 m (twin, fleet 24, policy.mode conveyor, 3500 s), seeds " + ", ".join(map(str, seeds)) + "\n",
           "| bit-error rate (every link, from 0 s) | profile | flights | sites found (marker-plate) | inside 10 s | "
           "route to the mast | PDR (reports) | PDR (telemetry) | detect→GCS p50 (s) | Δ sites | Δ inside 10 s | "
           "Δ route | closest pair min (m) | hard-constraint events | longest sortie max (s) |",
           "|" + "---|" * 15]
    rows = []
    for p, ber, rs in groups:
        if not rs:
            continue
        m = [r["metrics"] for r in rs]
        seps = [x["min_sep_m"] for x in m if x.get("min_sep_m") is not None]
        d = ("—", "—", "—") if p == "baseline" else (delta(b, rs, None, 2, found), delta(b, rs, "in_deadline"),
                                                    delta(b, rs, "connectivity", 3))
        out.append(f"| {ber:g} | `{p}` | {len(rs)} | {ms([found(x) for x in m])} of {plates(m[0])} | "
                   f"{ms([x['in_deadline'] for x in m])} | {ms([x['connectivity'] for x in m], 3)} | "
                   f"{ms([pdr(r) for r in rs], 3)} | {ms([pdr(r, 'telemetry') for r in rs], 3)} | "
                   f"{ms([x['detect_to_gcs_p50_s'] for x in m], 1)} | "
                   f"{d[0]} | {d[1]} | {d[2]} | {f'{min(seps):.2f}' if seps else '— (none airborne)'} | "
                   f"{sum(hard(x) for x in m)} | {max(x['longest_sortie_s'] for x in m):.1f} |")
        rw = {"ber": ber, "profile": p, "flights": len(rs)}
        for key, fn in (("sites_found", found), ("in_deadline", lambda x: x["in_deadline"]),
                        ("connectivity", lambda x: x["connectivity"])):
            xs = [v for v in (fn(x) for x in m) if v is not None]     # route: None when no drone flew
            rw[key + "_mean"] = round(st.mean(xs), 4) if xs else None
            rw[key + "_std"] = (round(st.stdev(xs), 4) if len(xs) > 1 else 0.0) if xs else None
        for kind in ("report", "telemetry"):
            xs = [pdr(r, kind) for r in rs if pdr(r, kind) is not None]
            rw[f"pdr_{kind}_mean"] = round(st.mean(xs), 4) if xs else None
        rw["longest_sortie_max_s"] = max(x["longest_sortie_s"] for x in m)
        rw["records"] = " ".join(r["_path"] for r in rs)
        rows.append(rw)
    note = (f"- {sum(len(v) for v in sev.values())} records in `rec_sev_1km/`, {len(bad)} without metrics"
            + "".join(f"\n  - {x[0]}: {x[1]}" for x in bad)
            + f"; baseline (BER 0) = `{FINAL_L}/` R_COMM 50, seeds {', '.join(map(str, seeds))}")
    return out, rows, note


def berjump():
    """Mid-flight BER 1e-1 (rec_ber_1km/): per profile against the same seeds' baseline flown by the same wrapper."""
    cells, bad = load(ROOT / "rec_ber_1km", "rec_ber_1km")
    if not cells:
        return [], ""
    final, _ = load(FINAL / "rec_1km", FINAL_L, fleet=24, profiles={"baseline"})
    same = [r for (rc, p), v in cells.items() if p == "baseline" for r in v
            if any(f["seed"] == r["seed"] and f["metrics"] == r["metrics"] for f in final.get((rc, "baseline"), []))]
    nb = sum(len(v) for (rc, p), v in cells.items() if p == "baseline")
    note = (f"- {sum(len(v) for v in cells.values())} records in `rec_ber_1km/`, {len(bad)} without metrics; the "
            f"baselines here were flown again through the same wrapper (mission log on, for the windows): {len(same)} of "
            f"{nb} have `metrics` identical, key for key, to `{FINAL_L}/`'s same flight (91f002d)")
    out = ["\n### Whole flight (twin, 1 km, fleet 24, conveyor, 3500 s, seeds 1-5)\n",
           "| R_COMM | profile | flights | hard-constraint events (coll / sep / fence / flat / sorties over T_MAX, tolerated or not) | "
           "sites found (marker-plate) | Δ sites | inside 10 s | Δ inside 10 s | route to the mast | airborne at 1200 s | "
           "take-offs after 1200 s | last drone down (s) | end: on its pad / landed out (open ground, D142) |",
           "|" + "---|" * 13]
    for rc in sorted({k[0] for k in cells}):
        b = cells.get((rc, "baseline"), [])
        for p in ("baseline", "berjump_1e-1", "berpulse_1e-1"):
            rs = cells.get((rc, p))
            if not rs:
                continue
            m = [r["metrics"] for r in rs]
            a = [r.get("after_ber") or {} for r in rs]
            hc = " / ".join(str(sum(x.get(h) or 0 for x in m)) for h in HARD)
            d = ("—", "—") if p == "baseline" else (delta(b, rs, None, 2, found), delta(b, rs, "in_deadline"))
            out.append(f"| {rc:g} | `{p}` | {len(rs)} | {hc} | {ms([found(x) for x in m])} of {plates(m[0])} | {d[0]} | "
                       f"{ms([x['in_deadline'] for x in m])} | {d[1]} | {ms([x['connectivity'] for x in m], 3)} | "
                       f"{ms([x.get('airborne_at_jump') for x in a], 1)} | {ms([x.get('takeoffs_after_jump') for x in a], 1)} | "
                       f"{ms([x.get('last_airborne_s') for x in a], 0)} | "
                       f"{ms([x.get('end_home') for x in a], 1)} / {ms([x.get('end_landed_out') for x in a], 1)} |")
    out += ["\n### By time window (twin, 1 km, R_COMM 50 m, mean ± std over seeds 1-5)\n",
            "Route to the mast = connected / airborne drone-seconds in the window (the twin's `topology` events). "
            "Telemetry delivery = telemetry messages heard at the GCS, by send time, / (fleet × seconds) (every drone "
            "sends one a second; mission log). Detections = the twin's `detection` events (one per drone sighting) "
            "in the window; reaching the GCS = those whose report reached the GCS at any time.\n",
            "| window (s) | profile | route to the mast | telemetry delivery | detections | reaching the GCS | inside 10 s |",
            "|---|---|---|---|---|---|---|"]
    rc = 50.0
    for k in range(4):
        for p in ("baseline", "berjump_1e-1", "berpulse_1e-1"):
            rs = [r for r in cells.get((rc, p), []) if len((r.get("after_ber") or {}).get("windows", [])) == 4]
            if not rs:
                continue
            w = [r["after_ber"]["windows"][k] for r in rs]
            out.append(f"| {w[0]['from_s']:g}-{w[0]['to_s']:g} | `{p}` | {ms([x['route_share'] for x in w], 3)} | "
                       f"{ms([x['telemetry_pdr'] for x in w], 3)} | {ms([x['detections'] for x in w], 1)} | "
                       f"{ms([x['detections_at_gcs'] for x in w], 1)} | {ms([x['at_gcs_inside_10s'] for x in w], 1)} |")
    return out, note


def plot(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, ink2, grid, bg, col = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#2a78d6"
    panels = [("sites_found", "Sites found (of 10 marker-plate sites)"), ("in_deadline", "Reports inside 10 s"),
              ("connectivity", "Route to the mast (share of airborne time)")]
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.2), dpi=150)
    fig.patch.set_facecolor(bg)
    x = list(range(len(rows)))
    for ax, (key, title) in zip(axs, panels):
        ax.set_facecolor(bg)
        ok = [i for i, r in enumerate(rows) if r[key + "_mean"] is not None]
        ax.errorbar([x[i] for i in ok], [rows[i][key + "_mean"] for i in ok], yerr=[rows[i][key + "_std"] for i in ok],
                    color=col, lw=2, marker="o", ms=7, capsize=3, elinewidth=1.2, mec=bg, mew=1.5)
        for i, r in enumerate(rows):
            if r[key + "_mean"] is None:
                ax.text(x[i], 0.5, "no drone\nlaunched", ha="center", va="center", color=ink2, fontsize=8)
            elif r["longest_sortie_max_s"] == 0:
                ax.annotate("no drone launched", (x[i], r[key + "_mean"]), xytext=(0, 12),
                            textcoords="offset points", ha="center", color=ink2, fontsize=8)
        ax.set_title(title, color=ink, fontsize=11, loc="left")
        ax.set_xticks(x)
        ax.set_xticklabels(["0\n(baseline)" if r["ber"] == 0 else f"{r['ber']:.0e}".replace("e-0", "e-") for r in rows])
        ax.set_xlabel("Bit-error rate on every link", color=ink2, fontsize=9)
        ax.grid(axis="y", color=grid, lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(grid)
        ax.tick_params(colors=ink2, labelsize=9)
    axs[0].set_ylim(0, 10.8)
    axs[1].set_ylim(bottom=0)
    axs[2].set_ylim(0, 1)
    fig.suptitle("Twin, 35b0e74: degradation against comms severity (1 km, fleet 24, R_COMM 50 m, conveyor, mean ± std over "
                 f"seeds 1-{rows[0]['flights']})", color=ink, fontsize=12, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, facecolor=bg)


SETS = [("packet loss", "rec_loss_1km", ["loss_20"]),
        ("comms severity", "rec_sev_1km", ["bercurve_1e-3", "bercurve_1e-2", "bercurve_1e-1"]),
        ("BER jump", "rec_ber_1km", ["baseline", "berjump_1e-1", "berpulse_1e-1"]),
        ("kept logs", "rec_logs", ["baseline", "fail3", "combined"])]


def fence_table():
    """One row per set, R_COMM and profile, from each record's fence_<tag>.json (fence_watch.py). Returns the flagged
    flights: no fence verdict, a drone outside, or a hard-constraint event in the record."""
    out = ["# Organisers' geofence, every pose (twin, 35b0e74)\n",
           "Twin only. `fence_watch.py` (`eval_results/geofence_20261130/`) judged every drone's pose at every step against "
           "the organisers' geofence (03 S72: forest x, y in [-500, 500]; corridor x in [-600, -500] full width; apron "
           "x in [-630, -600], y in [-21, 21]), tolerance 0 m. Closest pair is fence_watch's own 3-D minimum over the same "
           "poses. Hard-constraint events are the record's own (`metrics`).\n",
           "| set | R_COMM | profile | flights | fence verdicts | drones outside (sum) | drone-s outside (sum) | deepest (m) | "
           "closest pair min (m) | hard-constraint events |", "|" + "---|" * 10]
    tot, flagged = [0, 0, 0, 0.0, 0], []
    for name, d, profs in SETS:
        cells, bad = load(ROOT / d, d)
        for b in bad:
            flagged.append(f"{d}/{b[0]}: no metrics")
        for rc in sorted({k[0] for k in cells}):
            for pr in profs:
                rs = cells.get((rc, pr))
                if not rs:
                    continue
                fen = []
                for r in rs:
                    f = ROOT / d / ("fence_" + Path(r["_path"]).name)
                    fv = json.loads(f.read_text()) if f.exists() else None
                    fen += [fv] if fv else []
                    if not fv:
                        flagged.append(f"{r['_path']}: no fence verdict")
                    elif fv["drones_outside"]:
                        flagged.append(f"{r['_path']}: {fv['drones_outside']} drones outside the geofence")
                    if hard(r["metrics"]):
                        flagged.append(f"{r['_path']}: {hard(r['metrics'])} hard-constraint events")
                seps = [f["min_sep_m"] for f in fen if f.get("min_sep_m") is not None]
                h = sum(hard(r["metrics"]) for r in rs)
                tot[0] += len(rs); tot[1] += len(fen); tot[2] += sum(f["drones_outside"] for f in fen)
                tot[3] += sum(f["drone_s_outside"] for f in fen); tot[4] += h
                out.append(f"| {name} | {rc:g} | `{pr}` | {len(rs)} | {len(fen)} | {sum(f['drones_outside'] for f in fen)} | "
                           f"{sum(f['drone_s_outside'] for f in fen):.1f} | {max((f['max_depth_m'] for f in fen), default=0):.2f} | "
                           f"{f'{min(seps):.2f}' if seps else '— (none airborne together)'} | {h} |")
    out.append(f"\nAll: {tot[0]} flights, {tot[1]} fence verdicts, {tot[2]} drones outside, {tot[3]:.1f} drone-s outside, "
               f"{tot[4]} hard-constraint events.")
    (ROOT / "table_fence.md").write_text("\n".join(out) + "\n")
    return tot, flagged


KEYS = [("sites found", lambda r: found(r["metrics"]), 2), ("inside 10 s", lambda r: r["metrics"]["in_deadline"], 2),
        ("route to the mast", lambda r: r["metrics"]["connectivity"], 3), ("PDR (reports)", lambda r: pdr(r), 3),
        ("detect→GCS p50 (s)", lambda r: r["metrics"]["detect_to_gcs_p50_s"], 1)]


def vs_old():
    """Every set's headline numbers on 81beeb5 (../final_extra_20261130/, baselines ../final_20261129/rec_1km/) and
    on 35b0e74 (this folder, baselines ../final_91f_20261130/rec_1km/), same seeds and profiles."""
    out = ["# Against 81beeb5 (twin)\n",
           "Twin only. 81beeb5 = the pre-geofence hand-in, flown as `217af60` (`../final_extra_20261130/`, baselines "
           "`../final_20261129/rec_1km/`); 35b0e74 = this folder (baselines `../final_91f_20261130/rec_1km/`). Same seeds, "
           "profiles, harness and 3500 s. Cells: 81beeb5 → 35b0e74, mean ± std over the seeds; closest pair is the min, "
           "hard-constraint events the sum. 81beeb5 was not judged against the organisers' geofence.\n",
           "| set | R_COMM | profile | flights | " + " | ".join(k[0] for k in KEYS) + " | closest pair min (m) | "
           "hard-constraint events |", "|" + "---|" * (6 + len(KEYS))]
    groups = [("packet loss", "rec_loss_1km", ["loss_20"], True), ("comms severity", "rec_sev_1km",
              ["bercurve_1e-3", "bercurve_1e-2", "bercurve_1e-1"], True),
              ("BER jump", "rec_ber_1km", ["baseline", "berjump_1e-1", "berpulse_1e-1"], False)]
    for name, d, profs, with_base in groups:
        new, _ = load(ROOT / d, d)
        old, _ = load(OLD / d, f"../final_extra_20261130/{d}")
        if with_base:
            for c, src, lab in ((new, FINAL / "rec_1km", FINAL_L), (old, OLD_FINAL / "rec_1km", "../final_20261129/rec_1km")):
                b, _ = load(src, lab, fleet=24, profiles={"baseline"})
                for rc in {k[0] for k in c}:
                    seeds = {r["seed"] for p in profs for r in c.get((rc, p), [])}
                    c[(rc, "baseline")] = [r for r in b.get((rc, "baseline"), []) if r["seed"] in seeds]
        for rc in sorted({k[0] for k in new}):
            for p in ["baseline"] + [x for x in profs if x != "baseline"]:
                a, b = old.get((rc, p), []), new.get((rc, p), [])
                if not b:
                    continue
                cells = []
                for _, fn, n in KEYS:
                    cells.append(f"{ms([fn(r) for r in a], n)} → {ms([fn(r) for r in b], n)}")
                sep = lambda rs: min((r["metrics"]["min_sep_m"] for r in rs if r["metrics"].get("min_sep_m") is not None),
                                     default=None)
                f2 = lambda x: "—" if x is None else f"{x:.2f}"
                out.append(f"| {name} | {rc:g} | `{p}`{' (baseline batch)' if with_base and p == 'baseline' else ''} | "
                           f"{len(a)} → {len(b)} | " + " | ".join(cells) + f" | {f2(sep(a))} → {f2(sep(b))} | "
                           f"{sum(hard(r['metrics']) for r in a)} → {sum(hard(r['metrics']) for r in b)} |")
    (ROOT / "table_vs_81beeb5.md").write_text("\n".join(out) + "\n")


def logs_check():
    """Kept-log flights (mission log on) against the same flights with the log off: 91f002d's final batch for the
    no-mark profiles, the emergency-dispatch records (ab2a26b, flying code = 35b0e74) for `combined` (it marks a region)."""
    cells, bad = load(ROOT / "rec_logs", "rec_logs")
    out = ["# Kept-log flights against the same flights with the log off (twin)\n",
           "`Simulation(..., mission_log=True)` is logging only. Each kept-log record's `metrics` is compared key for key "
           "with the same seed and profile flown with the log off: `../final_91f_20261130/rec_1km/` (91f002d; same "
           "decisions as 35b0e74 with no emergency mark) for baseline and fail3, and "
           "`../emergency_dispatch_20261201/records/ab2a26b/` (same flying code as 35b0e74) for combined, whose emergency "
           "mark at 900 s brings the dispatch in. `schedule_flown` is compared too.\n",
           "| record | compared with | metrics identical | schedule_flown identical | keys that differ |", "|---|---|---|---|---|"]
    res = []
    for (rc, p), rs in sorted(cells.items()):
        for r in rs:
            ref = (EMERG if p in ("combined", "emergency") else FINAL / "rec_1km") / f"conveyor_{p}_r{rc:g}_s{r['seed']}.json"
            lab = ("../emergency_dispatch_20261201/records/ab2a26b" if p in ("combined", "emergency") else FINAL_L) + "/" + ref.name
            if not ref.exists():
                out.append(f"| `{r['_path']}` | `{lab}` (missing) | — | — | — |"); res.append(False); continue
            o = json.loads(ref.read_text())
            diff = sorted(k for k in set(o["metrics"]) | set(r["metrics"]) if o["metrics"].get(k) != r["metrics"].get(k))
            same_s = o.get("schedule_flown") == r.get("schedule_flown")
            res.append(not diff and same_s)
            out.append(f"| `{r['_path']}` | `{lab}` | {'yes' if not diff else 'no'} | {'yes' if same_s else 'no'} | "
                       f"{', '.join(diff) or '—'} |")
    (ROOT / "logs_check.md").write_text("\n".join(out) + "\n")
    return f"- kept logs: {sum(res)} of {len(res)} records identical to the log-off flight (metrics and schedule_flown)"


def main():
    head = ("Twin only (our simulator on the Mac, not `uavsim`). Made by `summarise.py` from committed records; every "
            "cell is mean ± std over the flights listed unless it says min, max or a count. Sites are marker-plate "
            "sites only.\n\n")
    pl, notes = packet_loss()
    (ROOT / "table_packet_loss.md").write_text(
        "# Template §7 row \"Packet loss\": `loss_20` (twin)\n\n" + head + "\n".join(notes) + "\n"
        + "\nProfile `loss_20` (`scenarios/eval_profiles.yaml`): from 300 s, 20 % of every link's transmission "
          "attempts are lost (on top of the distance model); ARQ retries and store-and-forward carry on.\n"
        + "\n".join(pl) + "\n")
    sv, rows, note = severity()
    (ROOT / "table_severity.md").write_text(
        "# Template §7.3: degradation against comms severity (twin)\n\n" + head + note + "\n\n"
        + "Profiles `bercurve_<BER>`: the bit-error rate is set on every link at 0 s for the whole flight. Δ = profile − "
          "baseline on the same seed (mean ± std). Plot: `severity.png`; data: `severity.csv`.\n"
        + "\n".join(sv) + "\n")
    bj, bnote = berjump()
    if bj:
        (ROOT / "table_berjump.md").write_text(
            "# Mid-flight bit-error jump (twin): the panel's BER slider moved to 1e-1 while the line is up (03 S25)\n\n"
            + head + bnote + "\n\nProfiles (added by `harness/fly_ber.py`, plain `set_param ber` steps, same time on "
              "every seed): `berjump_1e-1` BER 0 until 1200 s, then 1e-1 to the end; `berpulse_1e-1` 1e-1 from 1200 s to "
              "1500 s, then 0. Δ = profile − baseline on the same seed. 'Last drone down' = the last second any drone "
              "was airborne. End state from the twin's own home test (alive, on the ground, inside the pad radius).\n"
            + "\n".join(bj) + "\n")
        print(bnote)
    if rows:
        with open(ROOT / "severity.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
        plot(rows, ROOT / "severity.png")
    tot, flagged = fence_table()
    vs_old()
    lnote = logs_check()
    print("\n".join(notes)); print(note); print(lnote)
    print(f"fence: {tot[0]} flights, {tot[1]} verdicts, {tot[2]} drones outside, {tot[4]} hard-constraint events; "
          f"flagged {len(flagged)}" + "".join(f"\n  {x}" for x in flagged))


if __name__ == "__main__":
    main()
