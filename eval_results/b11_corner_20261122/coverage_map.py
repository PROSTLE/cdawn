import json,math,sys
run=sys.argv[1]; out=sys.argv[2]
R=15.0; C=10
cov=set()
for l in open(run+'/events.jsonl'):
    e=json.loads(l)
    if e['ev']!='state' or 'drones' not in e: continue
    for s in e['drones'].values():
        x,y,z=s['pos']
        if z<15: continue
        for i in range(int((x-R+250)//C),int((x+R+250)//C)+1):
            for j in range(int((y-R+250)//C),int((y+R+250)//C)+1):
                cx=-250+i*C+C/2; cy=-250+j*C+C/2
                if 0<=i<50 and 0<=j<50 and math.hypot(cx-x,cy-y)<=R: cov.add((i,j))
J=[json.loads(l) for l in open(run+'/judge.jsonl')]
sites=[e for e in J if e['ev']=='site_layout']
found=set()
for l in open(run+'/events.jsonl'):
    e=json.loads(l)
    if e['ev']=='gcs_report': found.add(e['marker_id'])
print('covered %.1f%% of cells (any drone within 15 m at any time)'%(100*len(cov)/2500))
for s in sites:
    i=int((s['xy'][0]+250)//C); j=int((s['xy'][1]+250)//C)
    print(s['marker_id'], s['xy'], 'found' if s['marker_id'] in found else 'MISSED', 'cell covered' if (i,j) in cov else 'cell NEVER covered')
S=2  # px per metre
def P(x,y): return ((x+250)*S+20, (250-y)*S+20)
o=['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="1100" font-family="sans-serif">','<rect width="1040" height="1100" fill="#fff"/>']
for i in range(50):
    for j in range(50):
        x,y=P(-250+i*C,-250+(j+1)*C)
        o.append('<rect x="%g" y="%g" width="%g" height="%g" fill="%s"/>'%(x,y,C*S,C*S,'#cfe3cf' if (i,j) in cov else '#f3d6d6'))
x0,y0=P(-250,250); o.append('<rect x="%g" y="%g" width="1000" height="1000" fill="none" stroke="#333"/>'%(x0,y0))
for s in sites:
    x,y=P(*s['xy']); f=s['marker_id'] in found
    o.append('<circle cx="%g" cy="%g" r="9" fill="%s" stroke="#000"/>'%(x,y,'#2a7' if f else '#d22'))
    o.append('<text x="%g" y="%g" font-size="20" font-weight="bold">%d %s (t=%.0fs)</text>'%(x+12,y+6,s['marker_id'],'found' if f else 'MISSED',s['appear_s']))
o.append('<text x="20" y="1050" font-size="20">green = some airborne drone came within 15 m during the run; pink = never. GCS is 115 m west of the map edge (x = -365).</text>')
o.append('<text x="20" y="1080" font-size="20">Run %s</text>'%run.split('/')[-1])
o.append('</svg>'); open(out,'w').write('\n'.join(o))
