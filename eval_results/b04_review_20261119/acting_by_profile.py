"""B04 review finding 2: the safety layer's acting interventions per flight, final batch and bit-error curve (worker's json).

    python eval_results/b04_review_20261119/acting_by_profile.py
"""
import collections, glob, json
for label, pat in (("final batch w4_20261119", "eval_results/w4_20261119/flight_results/*.json"),
                   ("bit-error curve w4_ber_20261119/after", "eval_results/w4_ber_20261119/after/*.json"),
                   ("step 1 w4_first_20261118 (baseline)", None)):
    print(label)
    g = collections.defaultdict(list)
    if pat:
        for f in glob.glob(pat):
            d = json.load(open(f)); g[(d["profile"], d["r_comm"])].append((d["safety_interventions_acting"], d["acting_by_state"]))
    else:
        for l in open("eval_results/w4_first_20261118/flights.jsonl"):
            d = json.loads(l)
            if d["profile"] == "baseline":
                g[(d["profile"], d["r_comm"])].append((d["safety_interventions_acting"], d["acting_by_state"]))
    for k in sorted(g):
        v = sorted(g[k], key=lambda x: x[0])
        print(f"  {k[0]} R_COMM {k[1]:g}: {[x[0] for x in v]}" + (f"  by state (largest): {v[-1][1]}" if v[-1][0] else ""))
