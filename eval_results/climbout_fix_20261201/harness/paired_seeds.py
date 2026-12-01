"""Per-seed paired differences (twin): new rec dir against 91f002d's final batch, per cell: wins / ties / losses."""
import json, sys, os
new, old = sys.argv[1], sys.argv[2]
P = ["baseline","fail1","fail2","fail3","gcs_outage","ber_1e-4","emergency","combined"]
print("| R_COMM | profile | sites +/=/- | inside 10 s +/=/- (sum of diffs) | route to mast +/=/- (mean diff) |")
print("|---|---|---|---|---|")
tot = {"s":[0,0,0],"d":[0,0,0],"c":[0,0,0]}
for r in (50,100):
    for p in P:
        c = {"s":[0,0,0],"d":[0,0,0],"c":[0,0,0]}; dsum=0; csum=[]
        for s in range(1,11):
            f=f"conveyor_{p}_r{r}_s{s}.json"
            a=json.load(open(os.path.join(new,f)))["metrics"]; b=json.load(open(os.path.join(old,f)))["metrics"]
            for k,key,eps in (("s","sites_found",0),("d","in_deadline",0),("c","connectivity",5e-4)):
                x=a[key]-b[key]; i=0 if x>eps else (1 if abs(x)<=eps else 2); c[k][i]+=1; tot[k][i]+=1
            dsum+=a["in_deadline"]-b["in_deadline"]; csum.append(a["connectivity"]-b["connectivity"])
        f3=lambda v:"/".join(map(str,v))
        print(f"| {r} | {p} | {f3(c['s'])} | {f3(c['d'])} ({dsum:+d}) | {f3(c['c'])} ({sum(csum)/10:+.4f}) |")
print("all 160:", {k:"/".join(map(str,v)) for k,v in tot.items()})
