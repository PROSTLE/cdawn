"""Where the sites and the outer-search drones' time go in one twin flight of fly.py (brief B15).
    python analyse.py <run dir with events.jsonl and judge.jsonl> [...]
Analysis only (reads the truth log); nothing here is read by the autonomy."""
import json, math, sys
from pathlib import Path

for d in sys.argv[1:]:
    d = Path(d)
    ev, jd = d / "events.jsonl", d / "judge.jsonl"
    E = []
    with open(ev, encoding="utf-8") as fh:
        for l in fh:
            if '"ev": "topology"' in l:
                continue
            try:
                E.append(json.loads(l))
            except ValueError:
                pass
    J = [json.loads(l) for l in open(jd, encoding="utf-8")]
    sites = {r["index"]: r for r in J if r["ev"] == "site_layout"}
    spawn = {r["index"]: r["t"] for r in J if r["ev"] == "site_spawned"}
    det, img = {}, {}
    for e in E:
        if e.get("ev") == "detection" and e.get("marker_id") is not None:
            det.setdefault(e["marker_id"], []).append((e["t_detect"], e["drone"]))
        if e.get("ev") == "gcs_image_complete":
            img[e["key"]] = e
    print("=====", d.parent.name)
    for e in E:
        if e.get("ev") in ("residual_area", "residual_early", "residual_resized", "residual_pass"):
            print({k: v for k, v in e.items() if k != "tag"})
    st = [e for e in E if e.get("ev") == "state" and "drones" in e]
    exc = {}
    for e in E:
        x = e.get("ev", "")
        if x.startswith("excursion") and x not in ("excursion_none",):
            print(f"  {e['t']:7.1f} {x:24s} {e.get('drone','')} part={e.get('part')} " + " ".join(
                f"{k}={e[k]}" for k in ("t0", "t_home", "t_land", "search_s", "spot", "why", "report") if k in e))
    found = 0
    for i, s in sorted(sites.items()):
        m = s["marker_id"]
        ds = sorted(det.get(m, []))
        im = sorted((e["t"], e.get("latency_s"), k) for k, e in img.items() if f":{m}:" in k)
        near = []                                         # passes: low airborne drone within the footprint after spawn
        last = None
        for e in st:
            if e["t"] < spawn.get(i, 1e9):
                continue
            for n, q in e["drones"].items():
                p = q["pos"]
                if p[2] > 5 and p[2] < 25 and math.dist(p[:2], s["xy"]) < 25:
                    if last is None or e["t"] - last > 30:
                        near.append((e["t"], n))
                    last = e["t"]
        found += bool(im)
        print(f"  site {i} m{m} xy=({s['xy'][0]:.0f},{s['xy'][1]:.0f}) spawn={spawn.get(i)} "
              f"detect={ds[0] if ds else None} delivered={im[0][:2] if im else None} low passes after spawn={near[:6]}")
    print("  delivered", found)
