"""Twin tables for the Stage 2 report from the final batch's records alone (twin only: no `uavsim` number here).

    python summarise.py [<folder holding rec_1km/ and rec_500/>]      (default: this script's folder)

Writes beside the records:
  table_s10.md      template §10: per world and R_COMM, baseline and each disturbance, mean ± std over seeds
  table_s7.md       template §7: one row per disturbance (detection, response, recovery, mission impact against baseline)
  robustness.csv    template §7.3 plot data: sites found, reports inside 10 s, route to the mast against 0-3 failures
  robustness.png    the plot (both worlds, R_COMM 50 solid and 100 dashed)

Every number comes from `<world>/<mode>_<profile>_r<R_COMM>_s<seed>.json` (`metrics` = `cdawn.eval.metrics.from_logs`,
plus `network` = the twin's `mission_end` packet counts and `dist_events` = disturbance-related events, both added to
the harness at 22:50 / 23:05 IST; records without them are re-flown, see README). Definitions:
- sites found: matched reports of the 10 spawned sites; completion rate = found / spawned.
- inside 10 s: reports that reached the GCS within comms.report_deadline_s (10 s) of detection (`in_deadline`).
- PDR: delivered / originated for `report` packets (the detection reports), from `network`.
- detect-to-GCS p50: median seconds from detection to the report at the GCS.
- route to the mast (connectivity): share of airborne drone-time with a route to the GCS.
- downtime: drone-seconds airborne without a route, summed over drones.
- relay reallocations: role changes into or out of relay (the line's planned steps count, 07 D121).
- recovery: per injected loss, seconds until every slot of the line is held again (07 D121, `conveyor_losses`);
  "never" = the line stayed short until its end, "after end" = the loss came after the line's end (not counted).
- hard-constraint events: collisions + separation violations + geofence exits + flat batteries + sorties over T_MAX.
- closest pair: the twin's minimum 3-D distance between two airborne drones over the flight (`min_sep_m`).
"""
import csv, json, math, statistics as st, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
WORLDS = [("1 km", "rec_1km"), ("500 m", "rec_500")]
PROFILES = ["baseline", "fail1", "fail2", "fail3", "gcs_outage", "ber_1e-4", "emergency", "combined"]
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")


def load(d):
    cells, bad = defaultdict(list), []
    for p in sorted((ROOT / d).glob("*.json")):
        r = json.loads(p.read_text())
        if "metrics" not in r:
            bad.append((p.name, (r.get("error") or "")[-200:]))
            continue
        r["_path"] = f"{d}/{p.name}"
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


def spawned(m):
    v = sorted({x["sites_spawned"] for x in m})
    return str(v[0]) if len(v) == 1 else ms([x["sites_spawned"] for x in m], 1)


def pdr(r, kind="report"):
    net = r.get("network") or {}
    k = net.get(kind) or {}
    return k.get("pdr")


def hard(m):
    return sum(m.get(h) or 0 for h in HARD)


def losses(rs):
    rec, never, after, n = [], 0, 0, 0
    for r in rs:
        for x in r["metrics"].get("conveyor_losses") or []:
            n += 1
            if x.get("after_line_end"):
                after += 1
            elif x.get("never"):
                never += 1
            elif x.get("recovery_s") is not None:
                rec.append(x["recovery_s"])
    return rec, never, after, n


def rec_text(rs):
    rec, never, after, n = losses(rs)
    if not n:
        return "—"
    s = ms(rec, 0) + f" s (n {len(rec)})" if rec else "—"
    extra = [f"{never} never" for _ in [0] if never] + [f"{after} after end" for _ in [0] if after]
    return s + (" ; " + ", ".join(extra) if extra else "")


def s10(world, cells):
    out = []
    for rc in sorted({k[0] for k in cells}):
        out.append(f"\n### {world}, R_COMM {rc:g} m (twin, fleet 24, policy.mode conveyor, 3500 s)\n")
        out.append("| profile | flights | sites found | completion rate | priority score | inside 10 s | PDR (reports) | "
                   "detect→GCS p50 (s) | route to the mast | downtime (drone-s) | relay reallocations | recovery (s) | "
                   "closest pair min (m) | hard-constraint events | longest sortie max (s) |")
        out.append("|" + "---|" * 15)
        for p in PROFILES:
            rs = cells.get((rc, p))
            if not rs:
                continue
            m = [r["metrics"] for r in rs]
            npdr = sum(1 for r in rs if pdr(r) is not None)
            seps = [x["min_sep_m"] for x in m if x.get("min_sep_m") is not None]
            out.append(
                f"| {p} | {len(rs)} | {ms([x['sites_found'] for x in m])} of {spawned(m)} | {ms([x['completion_rate'] for x in m], 3)} | "
                f"{ms([x['priority_score'] for x in m], 3)} | {ms([x['in_deadline'] for x in m])} | "
                f"{ms([pdr(r) for r in rs], 3)}{'' if npdr == len(rs) else f' (n {npdr})'} | "
                f"{ms([x['detect_to_gcs_p50_s'] for x in m], 1)} | {ms([x['connectivity'] for x in m], 3)} | "
                f"{ms([x['downtime_s'] for x in m], 0)} | {ms([x['relay_reallocations'] for x in m], 1)} | "
                f"{rec_text(rs)} | {min(seps):.2f} | {sum(hard(x) for x in m)} | "
                f"{max(x['longest_sortie_s'] for x in m):.1f} |")
    return out


def by_seed(cells, rc, p):
    return {r["seed"]: r for r in cells.get((rc, p), [])}


def delta(cells, rc, p, key, n=2):
    """Mean ± std over seeds of (profile - baseline) on the same seed."""
    b, d = by_seed(cells, rc, "baseline"), by_seed(cells, rc, p)
    xs = [d[s]["metrics"][key] - b[s]["metrics"][key] for s in d if s in b
          and d[s]["metrics"].get(key) is not None and b[s]["metrics"].get(key) is not None]
    return (("+" if xs and st.mean(xs) >= 0 else "") + ms(xs, n)) if xs else "—"


def ev(r, name):
    return [e for e in (r.get("dist_events") or []) if e.get("ev") == name]


def failure_times(r):
    """(t, drone) of every injected switch-off, from the twin's own disturbance events (else the loss list)."""
    out = [(e["t"], e.get("drone")) for e in ev(r, "disturbance") if e.get("kind") == "uav_failure"]
    if not out:
        out = [(x["t"], x.get("drone")) for x in r["metrics"].get("conveyor_losses") or []]
    return out


def fail_detect(rs):
    det, resp, nb, ne = [], [], 0, 0
    for r in rs:
        if r.get("dist_events") is None:
            continue
        ne += 1
        lost = {e["drone"]: e["t"] for e in ev(r, "drone_lost_detected")}
        bridges = ev(r, "bridge_ordered")
        for t, d in failure_times(r):
            if d in lost and lost[d] >= t:
                det.append(lost[d] - t)
            b = [e["t"] for e in bridges if e.get("lost") == d and e["t"] >= t]
            if b:
                resp.append(min(b) - t); nb += 1
    return det, resp, nb, ne


def outage_resp(rs):
    """GCS outage: outage length and how long after the GCS radio came back the GCS stepped its plan again."""
    down, lag = [], []
    for r in rs:
        offs = [s["t"] for s in r.get("schedule_flown") or [] if s.get("cmd") == "gcs_outage" and not s.get("on")]
        ons = [s["t"] for s in r.get("schedule_flown") or [] if s.get("cmd") == "gcs_outage" and s.get("on")]
        if ons and offs:
            down.append(offs[0] - ons[0])
        res = ev(r, "gcs_resumed")
        if res and offs:
            after = [e["t"] - offs[0] for e in res if e["t"] >= offs[0] - 1e-6]
            if after:
                lag.append(min(after))
    return down, lag


def emerg_resp(rs):
    task, turn = [], []
    for r in rs:
        t0 = [s["t"] for s in r.get("schedule_flown") or [] if s.get("cmd") == "emergency"]
        if not t0 or r.get("dist_events") is None:
            continue
        a = [e["t"] - t0[0] for e in ev(r, "emergency_task") if e["t"] >= t0[0] - 1e-6]
        b = [e["t"] - t0[0] for e in ev(r, "sweep_turn") if e["t"] >= t0[0] - 1e-6]
        if a:
            task.append(min(a))
        if b:
            turn.append(min(b))
    return task, turn


def impact(cells, rc, p):
    return (f"sites {delta(cells, rc, p, 'sites_found')}; inside 10 s {delta(cells, rc, p, 'in_deadline')}; "
            f"route {delta(cells, rc, p, 'connectivity', 3)}")


def s7(world, cells):
    out = [f"\n### {world} (twin, fleet 24, conveyor, 3500 s, seeds 1-10)\n",
           "| disturbance | profile (injection) | R_COMM | flights | detection | response | recovery | mission impact vs baseline, same seeds (Δ mean ± std) | hard-constraint events |",
           "|---|---|---|---|---|---|---|---|---|"]
    rows = [("Drone failure (1)", "fail1", "switch-off of a random airborne drone at 450-1050 s"),
            ("Drone failure (2)", "fail2", "two at once, 450-1050 s"),
            ("Drone failure (3)", "fail3", "three at once, 450-1050 s"),
            ("Comms outage", "gcs_outage", "GCS radio silent 90 s, starting 450-1050 s"),
            ("Bit errors / packet loss", "ber_1e-4", "BER 1e-4 on every link from 300 s"),
            ("New emergency", "emergency", "emergency region at (0.8, 0.8) of the area at 900 s"),
            ("Combined", "combined", "BER 1e-5 at 400 s, relay lost 450-900 s, emergency 900 s, searcher lost 1050-1200 s")]
    for rc in sorted({k[0] for k in cells}):
        for name, p, inj in rows:
            rs = cells.get((rc, p))
            if not rs:
                continue
            det = resp = rec = "—"
            if p.startswith("fail") or p == "combined":
                d, rsp, nb, ne = fail_detect(rs)
                det = (f"known {ms(d, 1)} s after the switch-off (n {len(d)}): the GCS issues the panel's switch-off "
                       f"itself (07 D145, `why: switched_off`), so this is not a silence test") if d else "—"
                resp = (f"bridge ordered {ms(rsp, 1)} s after (n {nb} of the losses in {ne} flights)" if rsp
                        else ("no bridge ordered" if ne else "—"))
                rec = rec_text(rs)
            if p in ("gcs_outage",):
                down, lag = outage_resp(rs)
                det = "drones keep flying the schedule (no GCS needed in flight, 07 D99)"
                resp = (f"GCS plans again {ms(lag, 1)} s after its radio returns (outage {ms(down, 0)} s)" if lag
                        else f"outage {ms(down, 0)} s")
                rec = f"route {ms([r['metrics']['connectivity'] for r in rs], 3)}"
            if p == "ber_1e-4":
                det = "link BER estimated from measured frame success (cdawn/comms/network.py)"
                resp = (f"PDR (reports) {ms([pdr(r) for r in rs], 3)}; p50 {ms([r['metrics']['detect_to_gcs_p50_s'] for r in rs], 1)} s")
                b = cells.get((rc, "baseline"), [])
                rec = f"baseline PDR {ms([pdr(r) for r in b], 3)}, p50 {ms([r['metrics']['detect_to_gcs_p50_s'] for r in b], 1)} s"
            if p in ("emergency", "combined"):
                task, turn = emerg_resp(rs)
                m = [r["metrics"] for r in rs]
                e = (f"; emergency: GCS task {ms(task, 1)} s, line turns {ms(turn, 1)} s after marking, region covered "
                     f"{ms([x['emergency_response_s'] for x in m], 0)} s (covered {sum(x['emergencies_covered'] for x in m)}/"
                     f"{sum(x['emergencies'] for x in m)})")
                if p == "emergency":
                    det, resp = "operator marks the region (panel command)", e[2:]
                    rep = [x["emergency_report_s"] for x in m if x.get("emergency_report_s") is not None]
                    rec = (f"the survivor the twin places in the region reported in {len(rep)} of {len(m)} flights"
                           + (f", {ms(rep, 0)} s after it appears" if rep else
                              " (the region is covered, 07 D154's measure; the site itself is not reported)"))
                else:
                    resp += e
            out.append(f"| {name} | `{p}`: {inj} | {rc:g} | {len(rs)} | {det} | {resp} | {rec} | {impact(cells, rc, p)} | "
                       f"{sum(hard(r['metrics']) for r in rs)} |")
    return out


def robustness(all_cells):
    rows = []
    for world, cells in all_cells:
        for rc in sorted({k[0] for k in cells}):
            for k, p in enumerate(["baseline", "fail1", "fail2", "fail3"]):
                rs = cells.get((rc, p), [])
                if not rs:
                    continue
                m = [r["metrics"] for r in rs]
                row = {"world": world, "R_COMM": rc, "failures": k, "profile": p, "flights": len(rs)}
                for key in ("sites_found", "in_deadline", "connectivity"):
                    xs = [x[key] for x in m]
                    row[key + "_mean"] = round(st.mean(xs), 4)
                    row[key + "_std"] = round(st.stdev(xs), 4) if len(xs) > 1 else 0.0
                row["records"] = " ".join(r["_path"] for r in rs)
                rows.append(row)
    return rows


def plot(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, ink2, grid = "#0b0b0b", "#52514e", "#e4e3df"
    col = {"1 km": "#2a78d6", "500 m": "#eb6834"}
    panels = [("sites_found", "Sites found (of 10)"), ("in_deadline", "Reports inside 10 s"),
              ("connectivity", "Route to the mast (share of airborne time)")]
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.2), dpi=150)
    fig.patch.set_facecolor("#fcfcfb")
    for ax, (key, title) in zip(axs, panels):
        ax.set_facecolor("#fcfcfb")
        for world in ("1 km", "500 m"):
            for rc, ls in ((50.0, "-"), (100.0, "--")):
                rr = sorted([r for r in rows if r["world"] == world and r["R_COMM"] == rc], key=lambda r: r["failures"])
                if not rr:
                    continue
                off = {("1 km", 50.0): -0.09, ("1 km", 100.0): -0.03, ("500 m", 50.0): 0.03, ("500 m", 100.0): 0.09}
                x = [r["failures"] + off.get((world, rc), 0.0) for r in rr]
                y = [r[key + "_mean"] for r in rr]
                e = [r[key + "_std"] for r in rr]
                ax.errorbar(x, y, yerr=e, color=col[world], ls=ls, lw=2, marker="o" if rc == 50 else "s", ms=6,
                            capsize=3, elinewidth=1.2, mec="#fcfcfb", mew=1.5,
                            label=f"{world}, R_COMM {rc:g} m")
        ax.set_title(title, color=ink, fontsize=11, loc="left")
        ax.set_xticks([0, 1, 2, 3])
        ax.set_xlabel("Drones switched off in flight", color=ink2, fontsize=9)
        ax.grid(axis="y", color=grid, lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(grid)
        ax.tick_params(colors=ink2, labelsize=9)
    axs[0].set_ylim(bottom=0)
    axs[1].set_ylim(bottom=0)
    axs[2].set_ylim(0, 1)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=9, labelcolor=ink2)
    fig.suptitle("Twin: robustness to drone failures (fleet 24, conveyor, mean ± std over seeds 1-10)",
                 color=ink, fontsize=12, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    fig.savefig(path, facecolor=fig.get_facecolor())


def main():
    all_cells, s10_out, s7_out, notes = [], [], [], []
    for world, d in WORLDS:
        if not (ROOT / d).exists():
            continue
        cells, bad = load(d)
        all_cells.append((world, cells))
        n = sum(len(v) for v in cells.values())
        missing = [r["_path"] for v in cells.values() for r in v if r.get("dist_events") is None or r.get("network") is None]
        notes.append(f"- {world}: {n} records in `{d}/`; {len(bad)} without metrics"
                     + ("".join(f"\n  - {b[0]}: {b[1]}" for b in bad))
                     + (f"; {len(missing)} without network/dist_events (PDR, detection and response cells leave them out)"
                        if missing else ""))
        s10_out += s10(world, cells)
        s7_out += s7(world, cells)
    head = ("Twin only (our simulator on the Mac, not `uavsim`). Made by `summarise.py` from the records in this folder; "
            "every cell is mean ± std over the seeds listed in `flights` unless it says min, max or a count.\n\n"
            + "\n".join(notes) + "\n")
    (ROOT / "table_s10.md").write_text("# Template §10 table (twin)\n\n" + head + "\n".join(s10_out) + "\n")
    (ROOT / "table_s7.md").write_text("# Template §7 table: disturbances (twin)\n\n" + head + "\n".join(s7_out) + "\n")
    rows = robustness(all_cells)
    if rows:
        with open(ROOT / "robustness.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
        plot(rows, ROOT / "robustness.png")
    print("\n".join(notes))


if __name__ == "__main__":
    main()
