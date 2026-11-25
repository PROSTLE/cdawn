"""Brief B14 variant 1 (estimate, not sized): a fixed-length ray (no shortening) sweeping only the angles where its tip
stays a lane inside the area, with the slot count and spacing of the line the designer chose. Coverage only."""
import math, numpy as np
lane, half = 62.2963 * 0.85, 62.2963 / 2
for name, gx, sp, n in (("R_COMM 50 (0.95)", -567.5, 47.5, 13), ("R_COMM 100 (0.95)", -520.0, lane, 16)):
    L = n * sp
    th = math.asin(min(1.0, (500 - lane / 2) / L))
    xs = np.arange(-497.5, 500, 5.0); X, Y = np.meshgrid(xs, xs)
    a, r = np.arctan2(Y, X - gx), np.hypot(X - gx, Y)
    cov = np.zeros_like(r, bool)
    for k in range(1, n + 1):
        cov |= np.abs(r - k * sp) <= half
    cov &= np.abs(a) <= th
    print(f"{name}: ray {L:.0f} m, half-angle {math.degrees(th):.1f} deg, covers {cov.mean():.3f} of the area (estimate)")
