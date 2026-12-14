# /// script
# dependencies = ["numpy"]
# ///
"""Rank matcher variants (work/variants/matrix_*.bin) on the 8-finger data.
Each person enrolls 8 fingers with K careful presses; probes = natural touches.
Threshold = 1.5 x the highest score any touch of the OTHER person reached (min 30)."""
import sys, os, re, glob, math
import numpy as np
D = "work/fingers"
paths = [l.strip() for l in open(D + "/list.txt") if l.strip()]
meta = [(os.path.basename(os.path.dirname(p)),) + re.match(r"(careful|natural)-(.+)-(\d+)\.pgm", os.path.basename(p)).groups() for p in paths]
F = [f"{h}-{x}" for h in ("right", "left") for x in ("index", "middle", "ring", "little")]
people = ["me", "guest"]
sel = lambda pe, r, f: sorted((i for i, m in enumerate(meta) if m[0] == pe and m[1] == r and m[2] == f), key=lambda i: int(meta[i][3]))

def evaluate(S, K):
    gen, imp = [], []
    for pe in people:
        other = [p for p in people if p != pe][0]
        for off in ((0,) if K == 16 else (0, 4, 8, 12)):
            refs = sum(([c[(off + j) % 16] for j in range(K)] for c in (sel(pe, "careful", f) for f in F)), [])
            gen += [S[refs, p].max() for f in F for p in sel(pe, "natural", f)]
            imp += [S[refs, p].max() for p in range(len(meta)) if meta[p][0] == other]
    return np.array(gen), np.array(imp)

print(f"{'variant':10s} {'K':>3s} {'other max':>9s} {'thresh':>6s} {'1st touch':>9s} {'within 2':>8s} {'within 3':>8s}")
for f in sorted(glob.glob("work/variants/matrix_*.bin")):
    raw = np.fromfile(f, dtype=np.int32); n = raw[0]; S = raw[1 + n:].reshape(n, n)
    name = os.path.basename(f)[7:-4]
    for K in (12, 16):
        g, i = evaluate(S, K)
        th = max(30, math.ceil(1.5 * i.max()))
        p = (g >= th).mean()
        print(f"{name:10s} {K:3d} {i.max():9d} {th:6d} {100*p:8.1f}% {100*(1-(1-p)**2):7.1f}% {100*(1-(1-p)**3):7.1f}%")
