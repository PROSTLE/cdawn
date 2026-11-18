"""B02 seventh session, F6 option O2 (the split between arm relays and search slots follows the sweep), by
arithmetic at R_COMM 50 (hop 40 m, footprint 62.3 m across, gate (-325, 0), forest x from -250): one chain of n
slots spaced one hop apart along gate -> J(w) -> east, the arm as long as the reach to J or at least A_min. Share of
the area under the line slots' footprints, its worst row, and the fastest a line slot moves with the sweep at 6 m/s.
Estimate, not flown."""
import math, numpy as np
h, fp = 40.0, 62.3; gate=(-325.0,0.0); x_edge=-250.0; width=500.0
w_lo, w_hi = -250+46.7/2, 250-46.7/2
def run(n, uJ, u_end_max=width-26.5, v=6.0):
    L=(n-1)*h; A_min = L-(u_end_max-uJ)
    ws=np.linspace(w_lo,w_hi,401); grid=np.linspace(0,width,1001); cov=[]; lam=[]
    for w in ws:
        reach=math.hypot(x_edge+uJ-gate[0], w); l=max(A_min, reach); lam.append(l)
        c=np.zeros_like(grid,bool)
        for q in range(1,n+1):
            s=(q-1)*h
            if s>=l-1e-9: c|=np.abs(grid-(uJ+s-l))<=fp/2
        cov.append(c.mean())
    lam=np.array(lam); spd=np.sqrt(v**2+(np.abs(np.gradient(lam,ws))*v)**2)
    return np.mean(cov), min(cov), A_min, max(lam), spd.max()
for uJ in (26.5, 0.0, fp/2-h):
    for n in (15,16,17):
        m,lo,a,lmax,s=run(n,uJ)
        print(f"u_J {uJ:6.2f} n={n}: area {m:.3f} worst row {lo:.3f} A_min {a:.0f} reach max {lmax:.0f} speed@6 {s:.2f}")
