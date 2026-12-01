"""Closest airborne pairs near the apron with an outer-search (EXCURSION) drone, from events.jsonl state snapshots."""
import json, math, sys
def run(path, xmax=-585.0, top=12):
    best = {}
    for line in open(path):
        e = json.loads(line)
        if e.get('ev') != 'state' or 'drones' not in e:
            continue
        d = e['drones']; t = e['t']
        names = [n for n, v in d.items() if v['pos'][2] > 1.0]
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                A, B = d[a], d[b]
                if 'EXCURSION' not in (A['state'], B['state']):
                    continue
                if min(A['pos'][0], B['pos'][0]) > xmax:
                    continue
                r = math.dist(A['pos'], B['pos'])
                k = tuple(sorted((a, b)))
                if k not in best or r < best[k][0]:
                    best[k] = (r, t, A['state'], B['state'], A['pos'], B['pos'])
    for k, v in sorted(best.items(), key=lambda kv: kv[1][0])[:top]:
        print(f"{v[0]:7.2f} m t {v[1]:7.1f} {k} {v[2]}/{v[3]} {v[4]} {v[5]}")
for p in sys.argv[1:]:
    print(p); run(p)
