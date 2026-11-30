"""Gate 3 (twin): emergency and combined at R_COMM 50/100, seeds 1-10, new code against 91f002d."""
import json, os, sys, statistics as st
new, old = sys.argv[1], sys.argv[2]
HARD = ("collisions", "separation_violations", "out_of_charge", "geofence_exits")
ok = True
rows = []
for prof in ("emergency", "combined"):
    for r in (50, 100):
        N, O, miss = [], [], []
        for s in range(1, 11):
            f = f"conveyor_{prof}_r{r}_s{s}.json"
            pn, po = os.path.join(new, f), os.path.join(old, f)
            if not os.path.exists(pn):
                miss.append(f"new s{s}"); continue
            m = json.load(open(pn))["metrics"]
            fen = json.load(open(os.path.join(new, "fence_" + f)))
            disp = [json.loads(l) for l in open(os.path.join(new, "ev_" + f[:-5] + ".jsonl")) if "emergency_dispatch" in l]
            d = next((e for e in disp if e.get("dispatched")), None)
            bad = [k for k in HARD if m[k]] + (["fence"] if fen["drones_outside"] else [])
            if m["emergencies_covered"] != 1 or bad:
                ok = False
                print(f"FAIL {f}: covered {m['emergencies_covered']} bad {bad}")
            N.append(m)
            o = json.load(open(po))["metrics"] if os.path.exists(po) else None
            if o is None:
                miss.append(f"91f s{s}")
            else:
                O.append(o)
            print(f"{prof:9s} r{r:<3d} s{s:<2d} resp {m['emergency_response_s']!s:>7} (91f {o['emergency_response_s'] if o else '-'!s:>7})"
                  f" sites {m['sites_found']} ({o['sites_found'] if o else '-'}) in10 {m['in_deadline']} ({o['in_deadline'] if o else '-'})"
                  f" minsep {m['min_sep_m']} disp {('%s t0 %.0f eta %.0f' % (d['drone'], d['t0'], d['eta_s'])) if d else [e.get('why') for e in disp][:1]}")
        mean = lambda L, k: st.mean(x[k] for x in L if x[k] is not None) if L else float("nan")
        rows.append((prof, r, len(N), len(O), mean(N, "emergency_response_s"), mean(O, "emergency_response_s"),
                     mean(N, "sites_found"), mean(O, "sites_found"), mean(N, "in_deadline"), mean(O, "in_deadline"),
                     min((x["min_sep_m"] for x in N), default=float("nan")), miss))
print("\nprofile    R_COMM  n(new/91f)  response new / 91f     sites new / 91f   in10s new / 91f   min sep  missing")
for p, r, nn, no, rn, ro, sn, so, dn, do, ms, miss in rows:
    print(f"{p:9s} {r:>6d}  {nn:>3d}/{no:<3d}    {rn:7.1f} / {ro:7.1f}    {sn:5.2f} / {so:5.2f}     {dn:5.2f} / {do:5.2f}     {ms:6.2f}  {miss}")
    if sn < so or dn < do:
        print(f"  NOTE {p} r{r}: mean sites or in_deadline lower than 91f002d (over the seeds both have)")
print("hard/covered/fence:", "PASS" if ok else "FAIL")
