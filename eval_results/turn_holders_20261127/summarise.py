"""07 D247, twin only: table of the before / after dry runs in this folder (`fly_pair.sh`, `cases.txt`).

Per run: the metrics of `<tree>/twin_<tag>.json`; for a new-region run, the GCS's `sweep_turn` lines (turned or not,
when, waiting for whom, its own prediction `over_s` / `over_turned_s`), and the measured time from the mark until a
drone at the search layer is over the point, from the 1 s `state` snapshots of the raw `events.jsonl`: horizontal
distance within half the camera footprint's shorter side (23.36 m on `uavsim_forest_1000`: 46.72 m along track at
20 m AGL, `formation.inputs_from_scenario`), height within 5 m of the search layer (the forest is flat). Also
`conveyor_turn_heard` with `late_s` > 0, split by the hearing drone's state then: on a piece (`EXCURSION`,
`LANDING_OUT`, `LANDED_OUT`), flying home (`RETURNING`, `HOLDING`, `LANDING`), or any other (on the line: must be 0;
07 D247 lets the first two hear late). `flew_unheard`: a drone that started a line entry after `t_c` before hearing. Usage: python summarise.py > table.md"""
from __future__ import annotations

import glob
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
R_OVER = 46.72223173964706 / 2.0
AGL = 20.0


def inj(tag: str) -> dict | None:
    for line in (HERE / "cases.txt").read_text().splitlines():
        p = line.split()
        if p and p[0] == tag and "--inject" in p:
            f = HERE / p[p.index("--inject") + 1]
            for x in f.read_text().splitlines():
                if not x.strip() or x.lstrip().startswith("#"):
                    continue
                c = json.loads(x)
                if c.get("cmd") == "emergency":
                    return c
    return None


def events(tree: str, tag: str):
    fs = glob.glob(str(HERE / tree / f"twin_logs_{tag}" / "*" / "events.jsonl"))
    if not fs:
        return None
    return [json.loads(x) for x in open(fs[0], encoding="utf-8")]


def measured_over(evs, x, y, t0) -> float | None:
    for e in evs:                                   # the 1 km forest is flat: pads at height 0
        if e.get("ev") == "state" and "drones" in e:
            if e["t"] < t0:
                continue
            for n, d in e["drones"].items():
                px, py, pz = d["pos"]
                if math.hypot(px - x, py - y) <= R_OVER and abs(pz - AGL) <= 5.0:
                    return round(e["t"] - t0, 1)
    return None


def row(tree: str, tag: str) -> dict | None:
    p = HERE / tree / f"twin_{tag}.json"
    if not p.exists():
        return None
    m = json.loads(p.read_text())
    out = {k: m.get(k) for k in ("sites_found", "in_deadline", "connectivity", "min_sep_m", "longest_sortie_s",
                                 "hard_constraint_events")}
    c = inj(tag)
    evs = events(tree, tag)
    if c is not None and evs is not None:
        turns = [e for e in evs if e.get("ev") == "sweep_turn"]
        out["turn_lines"] = turns
        went = next((e for e in turns if e["turn"]), None)
        out["turned_at"] = None if went is None else went["t"]
        out["measured_over_s"] = measured_over(evs, c["x"], c["y"], float(c["t"]))
        st = {}
        late = {"piece": 0, "home": 0, "other": 0}
        heard, flew = {}, {}
        t_c = None if went is None else went["t_c"]
        for e in evs:
            if e.get("ev") == "state" and "drones" not in e:
                st[e["drone"]] = e["to"]
            if e.get("ev") == "conveyor_turn_heard":
                heard.setdefault(e["drone"], e["t"])
                if e.get("late_s", 0) > 0:
                    sd = st.get(e["drone"])
                    late["piece" if sd in ("EXCURSION", "LANDING_OUT", "LANDED_OUT")
                         else "home" if sd in ("RETURNING", "HOLDING", "LANDING") else "other"] += 1
            if t_c is not None and e.get("ev") == "conveyor_entry" and e["t"] > t_c:
                flew.setdefault(e["drone"], e["t"])
        out["late"] = late
        # a drone that started a line entry after the turn took effect before it had heard the turn (or never did)
        out["flew_unheard"] = sorted(d for d, tf in flew.items() if heard.get(d, float("inf")) > tf)
    return out


def main() -> None:
    tags = [x.split()[0] for x in (HERE / "cases.txt").read_text().splitlines() if x.strip()]
    print("| run | region (x, y) at s | R_COMM | tree | turn | GCS: over without / with the turn (s) | measured over (s) "
          "| late hearings (on the line / flying home / on a piece) | sites | inside 10 s | route to the mast | closest pair (m) "
          "| longest sortie (s) | hard-constraint events |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for tag in tags:
        c = inj(tag)
        rc = next(x.split()[x.split().index("--rcomm") + 1] for x in (HERE / "cases.txt").read_text().splitlines()
                  if x.split() and x.split()[0] == tag)
        for tree in ("before", "after"):
            r = row(tree, tag)
            if r is None:
                print(f"| {tag} | | {rc} | {tree} | (not run) |")
                continue
            reg = "none" if c is None else f"({c['x']}, {c['y']}) at {c['t']}"
            if c is not None and "turn_lines" in r:
                tl = r["turn_lines"]
                if r["turned_at"] is not None:
                    w = next(e for e in tl if e["turn"])
                    turn = f"**yes, {w['t']:.1f} s**" + (f" (waited {w['waited_s']:.1f} s)" if w.get("waited_s") else "")
                else:
                    why = [e.get("waiting_for") for e in tl if e.get("waiting_for")]
                    turn = "no" + (f" (waiting for {', '.join(why[-1])})" if why else "")
                first = tl[0] if tl else {}
                pred = f"{first.get('over_s')} / {first.get('over_turned_s')}" if tl else "—"
                meas = r["measured_over_s"]
                late = f"{r['late']['other']} / {r['late']['home']} / {r['late']['piece']}" + \
                    (f"; **flew the line unheard: {', '.join(r['flew_unheard'])}**" if r["flew_unheard"] else "")
            else:
                turn, pred, meas, late = "—", "—", "—", "—"
            print(f"| {tag} | {reg} | {rc} | {tree} | {turn} | {pred} | {meas} | {late} | {r['sites_found']} | "
                  f"{r['in_deadline']} | {r['connectivity']} | {r['min_sep_m']} | {r['longest_sortie_s']} | "
                  f"{r['hard_constraint_events']} |")


if __name__ == "__main__":
    main()
