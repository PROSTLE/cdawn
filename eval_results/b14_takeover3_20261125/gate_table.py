"""B14-6 gate table (twin only): `../b14_takeover2_20261125/gate_table.py` with named columns (`--labels A,B`: the
`--ref` side, then the `--new` side, e.g. `off,on` or `5439ba7,v3`) and the closest pair on both sides. One side's flights
against the other's of the same (R_COMM, profile, seed), paired. Standard library only. Sites found and reports inside 10 s come from the raw logs by
`../b14_reports_20261124/faults_table.py`'s `raw` (first GCS report per marker within 15 m, image inside 10 s); the
reconnect time by `../b14_reports_20261124/reconnect.py`'s `flight` (every drone on the line `connected` for one
period). A "link loss" is a drone switched off while WORKING on the line (its `switched_off` event).

    python3 gate_table.py --ref DIR [DIR ...] --new DIR --roots ROOT [ROOT ...] [--seeds 1-10] [--profiles a,b] [--labels A,B]
"""
import json, statistics, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ns = {}
for name in ("faults_table.py", "reconnect.py"):
    src = (HERE.parent / "b14_reports_20261124" / name).read_text()
    exec(compile(src.rsplit("\nmain()", 1)[0], name, "exec"), ns)
raw, flight = ns["raw"], ns["flight"]


def opt(key, default=None):
    a = sys.argv
    if key not in a:
        return default
    i = a.index(key) + 1
    out = []
    while i < len(a) and not a[i].startswith("--"):
        out.append(a[i]); i += 1
    return out


def rng(s):
    a, b = s.split("-") if "-" in s else (s, s)
    return set(range(int(a), int(b) + 1))


def load(dirs, roots, seeds, profiles):
    out = {}
    for d in dirs:
        for f in sorted(Path(d).glob("*.json")):
            r = json.loads(f.read_text())
            if "metrics" not in r or r["seed"] not in seeds or r["profile"] not in profiles:
                continue
            key = (r["R_COMM"], r["profile"], r["seed"])
            if key in out:
                continue
            m = r["metrics"]
            rd = next((Path(x) / r["run_dir"] for x in roots if (Path(x) / r["run_dir"] / "judge.jsonl").exists()), None)
            found, inside = m["sites_found"], m["in_deadline"]
            rec, link = None, []
            if rd is not None:
                found, inside = raw(rd)
                rec = flight(rd / "events.jsonl")
                offs = [json.loads(l) for l in open(rd / "events.jsonl") if '"switched_off"' in l]
                link = [x for x, o in zip(rec, offs) if o.get("state") == "WORKING"]
            hard = sum(m[k] for k in ("collisions", "separation_violations", "geofence_exits", "out_of_charge",
                                       "sortie_overtime"))
            tk = r.get("takeovers") or {}
            out[key] = dict(found=found, inside=inside, conn=m["connectivity"], sep=m["min_sep_m"],
                            sortie=m["longest_sortie_s"], hard=hard, raw=rd is not None, rec=rec, link=link,
                            code=r["provenance"]["code_version"], takes=tk, src=f.name)
    return out


def span(xs):
    vals = sorted(x for x in xs if x is not None)
    never = sum(1 for x in xs if x is None)
    if not xs:
        return "—"
    s = f"{vals[0]:.0f}–{vals[-1]:.0f} s (median {statistics.median(vals):.0f})" if vals else ""
    return (s + (f", {never} never" if never else "")) or f"{never} never"


def main():
    roots = opt("--roots", [])
    seeds = rng((opt("--seeds") or ["1-10"])[0])
    profiles = set((opt("--profiles") or ["fail1,fail3,relay_loss"])[0].split(","))
    A, B = (opt("--labels") or ["ref,new"])[0].split(",")
    ref = load(opt("--ref"), roots, seeds, profiles)
    new = load(opt("--new"), roots, seeds, profiles)
    cells = defaultdict(list)
    for key in sorted(new):
        if key in ref:
            cells[key[:2]].append(key[2])
    missing = sorted(k for k in set(ref) | set(new) if k not in ref or k not in new)
    print(f"| R_COMM | profile | seeds | sites found {A} → {B} (worse / better on) | inside 10 s {A} → {B} (worse / "
          f"better) | route to the mast {A} → {B} | link losses: reconnect {A} | reconnect {B} | takeovers {B} | "
          f"closest pair {A} / {B} (m) | longest sortie {B} (s) | hard-constraint events {A} / {B} |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    tot = defaultdict(float)
    for (rc, p), ss in sorted(cells.items()):
        R = [ref[(rc, p, s)] for s in ss]
        N = [new[(rc, p, s)] for s in ss]
        mean = lambda xs, k: statistics.mean(x[k] for x in xs)
        wf = sum(n["found"] < r["found"] for r, n in zip(R, N)); bf = sum(n["found"] > r["found"] for r, n in zip(R, N))
        wi = sum(n["inside"] < r["inside"] for r, n in zip(R, N)); bi = sum(n["inside"] > r["inside"] for r, n in zip(R, N))
        nt = sum(len(n["takes"]) for n in N)
        print(f"| {rc:g} | {p} | {min(ss)}–{max(ss)} ({len(ss)}) | {mean(R, 'found'):.2f} → **{mean(N, 'found'):.2f}** "
              f"({wf} / {bf}) | {mean(R, 'inside'):.2f} → **{mean(N, 'inside'):.2f}** ({wi} / {bi}) | "
              f"{mean(R, 'conn'):.3f} → {mean(N, 'conn'):.3f} | {sum(len(r['link']) for r in R)}: "
              f"{span([x for r in R for x in r['link']])} | {span([x for n in N for x in n['link']])} | {nt} | "
              f"{min(r['sep'] for r in R):.2f} / {min(n['sep'] for n in N):.2f} | {max(n['sortie'] for n in N):.1f} | "
              f"{sum(r['hard'] for r in R)} / {sum(n['hard'] for n in N)} |")
    print()
    print(f"Per seed, found/inside {A} → {B}, link-loss reconnect s {A} → {B}:")
    for (rc, p), ss in sorted(cells.items()):
        print(f"- R_COMM {rc:g} {p}: " + "; ".join(
            f"s{s} {ref[(rc, p, s)]['found']}/{ref[(rc, p, s)]['inside']} → {new[(rc, p, s)]['found']}/"
            f"{new[(rc, p, s)]['inside']}"
            + (f" [{'/'.join('never' if x is None else f'{x:.0f}' for x in ref[(rc, p, s)]['link'])} → "
               f"{'/'.join('never' if x is None else f'{x:.0f}' for x in new[(rc, p, s)]['link'])}]"
               if ref[(rc, p, s)]['link'] or new[(rc, p, s)]['link'] else "")
            for s in ss))
    print()
    print(f"Takeovers ({B}): drone, entry, ordered → launch, closest airborne neighbour per phase (m, drone, s):")
    for key in sorted(new):
        for d, tk in sorted(new[key]["takes"].items()):
            c = tk["closest"]
            print(f"- R_COMM {key[0]:g} {key[1]} s{key[2]}: {d} over {tk['lost']}'s entry {tk['entry']}, ordered "
                  f"{tk['t_order']:.0f} s, launch {tk['t0']:.0f} s, join {tk['t_join']:.0f} s; "
                  + ", ".join(f"{ph} {c[ph][0]:.2f} ({c[ph][1]}, {c[ph][2]:.0f})" for ph in
                              ("takeoff_to_join", "on_entry", "home_landing") if ph in c))
    allsep = [tk["closest"][ph][0] for n in new.values() for tk in n["takes"].values() for ph in tk["closest"]]
    print(f"\nclosest any takeover drone came to another airborne drone: {min(allsep):.2f} m" if allsep else
          "\nno takeover flew")
    print(f"raw logs: {A} {sum(v['raw'] for v in ref.values())}/{len(ref)}, {B} {sum(v['raw'] for v in new.values())}/"
          f"{len(new)}; {A} codes {sorted({v['code'] for v in ref.values()})}, {B} codes "
          f"{sorted({v['code'] for v in new.values()})}")
    if missing:
        print("unpaired:", missing)


main()
