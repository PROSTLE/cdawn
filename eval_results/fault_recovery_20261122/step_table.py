"""Fault recovery tables (twin) from the per-flight .json files of `fly_switchoff.py` and their raw `events.jsonl`
(no `cdawn` import). Per role x time x R_COMM: the three seeds, and against the paired undisturbed flight (same seed,
same R_COMM, `none_t0_*`):
  recovery    07 D121's `conveyor_recovery_s` for the loss: seconds until every slot is held again, or "never"
  extra down  drone-seconds airborne with no route to the mast after the switch-off, minus the undisturbed flight's
              over the same window (the switched-off drone excluded)
  longest     the longest single outage that began after the switch-off (s)
  realloc     relay reallocations (conveyor steps flown, the batch's `relay_reallocations`) and turn hand-overs
  bridge      the bridge flown for the lost drone, if any: launch and relaying window
  sites       sites found of 10 (undisturbed in brackets)
  hard        collisions + separation violations + fence exits + flat batteries + overtime sorties

    python eval_results/fault_recovery_20261122/step_table.py <dir of .json> [--md out.md]
"""
import json
import statistics as st
import sys
from pathlib import Path

HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")


def events(run_dir):
    p = Path(run_dir) / "events.jsonl"
    if not p.exists():
        return None
    return [json.loads(x) for x in open(p, encoding="utf-8")]


def downtime_after(ev, t0, exclude):
    last, tot = None, 0.0
    for e in ev:
        if e.get("ev") != "topology":
            continue
        t = e["t"]
        air, conn = set(e["airborne"]) - exclude, set(e["connected"])
        if last is not None and t > t0:
            tot += (t - max(last, t0)) * len(air - conn)
        last = t
    return tot


def load(d):
    out = {}
    for p in sorted(Path(d).glob("*.json")):
        j = json.loads(p.read_text())
        out[p.stem] = j
    return out


def main():
    d = Path(sys.argv[1])
    md = sys.argv[sys.argv.index("--md") + 1] if "--md" in sys.argv else None
    J = load(d)
    base_ev = {}
    rows, agg = [], {}
    lines = ["| role | t (s) | R_COMM | seed | drone (slot) | recovery D121 (s) | extra down (drone-s) | longest outage after (s) "
             "| steps flown / hand-overs | bridge for it | connectivity (undisturbed) | sites (undisturbed) | hard | skipped (07 D202) |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, j in sorted(J.items(), key=lambda kv: (kv[1]["role"], kv[1]["t_req"], kv[1]["r_comm"], kv[1]["seed"])):
        if j["role"] == "none":
            continue
        b = J.get(f"none_t0_s{j['seed']}_r{j['r_comm']:g}")
        p = [x for x in j["picked"] if x.get("drone")]
        if not p:
            lines.append(f"| {j['role']} | {j['t_req']:g} | {j['r_comm']:g} | {j['seed']} | none: {j['picked']} | | | | | | | | |")
            continue
        tf = p[0]["t"]
        off = {x["drone"] for x in p} | set(j.get("ground_spare") or [])
        if b is not None and b["run_dir"] not in base_ev:
            base_ev[b["run_dir"]] = events(b["run_dir"])
        bev = base_ev.get(b["run_dir"]) if b else None
        extra = None
        if bev is not None:                      # the flight's own figure is computed in memory by the driver (its
            # events.jsonl may be shared: the recorder names a folder by the second, and two flights of one seed
            # started in the same second shared one before the driver gave each its own)
            extra = round(j["downtime_after_s"] - downtime_after(bev, tf, set()), 1)
        def _rec(loss):
            return "never" if loss.get("never") else ("after end" if loss.get("after_line_end") else loss.get("recovery_s"))
        losses = [x for x in (j.get("conveyor_losses") or []) if x.get("drone") in {y["drone"] for y in p}] or [{}]
        rec = " / ".join(str(_rec(x)) for x in losses) if len(losses) > 1 else _rec(losses[0])
        br = [x for x in j["bridges"] if x.get("lost") in off]
        brs = "; ".join(f"{x['drone']} e{x['entry']} launch {x['t0']}, relays {x['t_join']}-{x['t_leave']}" for x in br) or "none"
        where = " + ".join(f"{x['drone']} {x.get('slot_kind', 'pad')} {x.get('slot', x.get('entry'))} @{x['t']:g}" for x in p)
        sk = ", ".join(f"step {x['step']} ({x['owner']})" for x in j.get("skips") or []) or "-"
        if j.get("skip_heard_late"):
            sk += f"; {len(j['skip_heard_late'])} late"
        role = j["role"] + (" (spare grounded)" if j.get("ground_spare") else "")
        hard = sum(int(j.get(h) or 0) for h in HARD)
        lines.append(
            f"| {role} | {j['t_req']:g} | {j['r_comm']:g} | {j['seed']} | {where} | {rec} | {extra} | {j['longest_outage_after_s']} | {j['relay_reallocations']} / {len(j['handovers'])} "
            f"| {brs} | {j['connectivity']} ({b['connectivity'] if b else '?'}) | {j['sites_found']} ({b['sites_found'] if b else '?'}) "
            f"| {hard} | {sk} |")
        a = agg.setdefault((role, j["t_req"], j["r_comm"]), [])
        a.append({"rec": rec, "extra": extra, "conn": j["connectivity"], "bconn": b["connectivity"] if b else None,
                  "sites": j["sites_found"], "bsites": b["sites_found"] if b else None, "bridge": bool(br), "hard": hard,
                  "steps": j["relay_reallocations"], "bsteps": b["relay_reallocations"] if b else None,
                  "skips": len(j.get("skips") or [])})
    summ = ["| role | t (s) | R_COMM | recovery D121 per seed (s) | extra down, mean (drone-s) | connectivity, mean (undisturbed) "
            "| sites, mean (undisturbed) | steps flown (undisturbed) | bridged | hard | skips |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (role, t, r), a in sorted(agg.items()):
        f = lambda xs: round(st.mean(xs), 4) if xs and None not in xs else None  # noqa: E731
        summ.append(f"| {role} | {t:g} | {r:g} | {', '.join(str(x['rec']) for x in a)} | {f([x['extra'] for x in a])} "
                    f"| {f([x['conn'] for x in a])} ({f([x['bconn'] for x in a])}) | {f([x['sites'] for x in a])} "
                    f"({f([x['bsites'] for x in a])}) | {f([x['steps'] for x in a])} ({f([x['bsteps'] for x in a])}) "
                    f"| {sum(x['bridge'] for x in a)} of {len(a)} | {sum(x['hard'] for x in a)} | {sum(x['skips'] for x in a)} |")
    base = ["| R_COMM | seed | connectivity | sites | inside 10 s | steps flown | hard |", "|---|---|---|---|---|---|---|"]
    for k, j in sorted(J.items()):
        if j["role"] == "none":
            base.append(f"| {j['r_comm']:g} | {j['seed']} | {j['connectivity']} | {j['sites_found']} | {j['in_deadline']} "
                        f"| {j['relay_reallocations']} | {sum(int(j.get(h) or 0) for h in HARD)} |")
    txt = "\n".join(["## Summary (twin)", "", *summ, "", "## Undisturbed flights (twin)", "", *base, "",
                     "## Every flight (twin)", "", *lines, ""])
    print(txt)
    if md:
        Path(md).write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
