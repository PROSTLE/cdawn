"""Twin only. Per site, for paired flights of two trees: the drone that reported it, its state when it detected it (a line
drone or an outer-search drone, EXCURSION), the detection time and the image's latency to the GCS (what `in_deadline`
counts, `cdawn.eval.metrics`, 10 s).
    python latency_by_site.py <records dir A> <repo A> <records dir B> <repo B> <profile> <R_COMM> <seeds, comma-separated>"""
import json, sys
from pathlib import Path


def sites(rec_dir: Path, repo: Path, name: str):
    rec = json.loads((rec_dir / name).read_text())
    run = repo / rec["run_dir"]
    det, rep, img = {}, {}, {}
    last = None
    for l in (run / "events.jsonl").open():
        e = json.loads(l)
        if e["ev"] == "state" and "drones" in e:
            last = e
        elif e["ev"] == "detection":
            det[e["key"]] = (e["t"], e["drone"], (last or {}).get("drones", {}).get(e["drone"], {}).get("state"))
        elif e["ev"] == "gcs_report" and e.get("marker_id") is not None and e["marker_id"] not in rep:
            rep[e["marker_id"]] = e["key"]
        elif e["ev"] == "gcs_image_complete" and e["key"] not in img:
            img[e["key"]] = e.get("latency_s")
    return {m: (*det.get(k, (None, None, None)), img.get(k)) for m, k in rep.items()}, rec["metrics"]


a_dir, a_repo, b_dir, b_repo, prof, rc, seeds = sys.argv[1:8]
print("Twin only. Per site: detection time, drone and its state, image latency (s); A = " + a_dir + ", B = " + b_dir + "\n")
for sd in seeds.split(","):
    name = f"conveyor_{prof}_r{rc}_s{sd}.json"
    A, ma = sites(Path(a_dir), Path(a_repo), name)
    B, mb = sites(Path(b_dir), Path(b_repo), name)
    print(f"seed {sd}: inside 10 s A {ma['in_deadline']} / B {mb['in_deadline']}; sites A {ma['sites_found']} / B {mb['sites_found']}")
    print("| marker | A: t, drone, state, image latency | B: t, drone, state, image latency |")
    print("|---|---|---|")
    for m in sorted(set(A) | set(B)):
        f = lambda x: "-" if x is None else f"{x[0]}, {x[1]}, {x[2]}, {x[3]}"
        print(f"| {m} | {f(A.get(m))} | {f(B.get(m))} |")
    print()

# summary over every seed given: when the GCS has each site's image (detection + image latency), for the sites both trees
# found; and how many of each tree's sites inside 10 s came from line drones and from outer-search drones
known = {"A": [], "B": []}
late_outer = {"A": 0, "B": 0}
for sd in seeds.split(","):
    name = f"conveyor_{prof}_r{rc}_s{sd}.json"
    A, _ = sites(Path(a_dir), Path(a_repo), name)
    B, _ = sites(Path(b_dir), Path(b_repo), name)
    for m in set(A) & set(B):
        if A[m][3] is not None and B[m][3] is not None:
            known["A"].append(A[m][0] + A[m][3]); known["B"].append(B[m][0] + B[m][3])
    for tag, X in (("A", A), ("B", B)):
        late_outer[tag] += sum(1 for v in X.values() if v[2] == "EXCURSION" and (v[3] is None or v[3] > 10.0))
n = len(known["A"])
print(f"Sites both found with an image (n = {n}): mean time the GCS has the image A {sum(known["A"]) / n:.2f} s,"
      f" B {sum(known["B"]) / n:.2f} s; B earlier on {sum(b < a - 1e-9 for a, b in zip(known['A'], known['B']))},"
      f" later on {sum(b > a + 1e-9 for a, b in zip(known['A'], known['B']))}")
print(f"Sites first reported by an outer-search drone later than 10 s: A {late_outer['A']}, B {late_outer['B']}")
