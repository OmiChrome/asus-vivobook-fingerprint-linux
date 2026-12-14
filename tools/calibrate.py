# /// script
# dependencies = ["numpy"]
# ///
"""Calibrate threshold / presses per finger from work/fingers (see collect-fingers.sh).
usage: uv run tools/calibrate.py work/fingers"""
import sys, os, re, itertools
import numpy as np

D = sys.argv[1]
paths = [l.strip() for l in open(os.path.join(D, "list.txt")) if l.strip()]
raw = np.fromfile(os.path.join(D, "matrix.bin"), dtype=np.int32)
n = raw[0]; kp = raw[1:1 + n]; S = raw[1 + n:].reshape(n, n)       # S[ref, probe]
meta = []
for p in paths:
    person = os.path.basename(os.path.dirname(p))
    rnd, finger, idx = re.match(r"(careful|natural)-(.+)-(\d+)\.pgm", os.path.basename(p)).groups()
    meta.append((person, rnd, finger, int(idx)))
people = sorted({m[0] for m in meta})
FINGERS = [f"{h}-{x}" for h in ("right", "left") for x in ("index", "middle", "ring", "little")]
idx = lambda **kw: [i for i, m in enumerate(meta) if all(m[("person", "round", "finger", "n").index(k)] == v for k, v in kw.items())]

print("keypoints per image: min %d, median %d" % (kp.min(), np.median(kp)))
low = [(meta[i], kp[i]) for i in np.argsort(kp)[:5]]
print("  fewest:", ", ".join(f"{m[0]}/{m[1]}-{m[2]}-{m[3]}={k}" for m, k in low))

def templates(person, K, offset=0):
    t = {}
    for f in FINGERS:
        c = sorted(idx(person=person, round="careful", finger=f), key=lambda i: meta[i][3])
        t[f] = [c[(offset + j) % len(c)] for j in range(K)]
    return t

def best(refs, probe): return S[refs, probe].max() if refs else 0

TH = [20, 30, 40, 50, 60, 80, 100, 150]
for K in (8, 10, 12, 16):
    print(f"\n=== {K} presses per finger, 8 fingers enrolled ===")
    gen, own_thumb, impostor, cross = [], [], [], []
    perfinger = {f: [] for f in FINGERS}
    for person in people:
        other = [p for p in people if p != person][0]
        for off in ((0,) if K == 16 else (0, 4, 8)):
            t = templates(person, K, off)
            allref = sum(t.values(), [])
            for f in FINGERS:
                for pr in idx(person=person, round="natural", finger=f):
                    s = best(allref, pr); gen.append(s); perfinger[f].append(s)
                    cross.append(best(sum((v for g, v in t.items() if g != f), []), pr))
            for th in ("right-thumb", "left-thumb"):
                own_thumb += [best(allref, pr) for pr in idx(person=person, round="natural", finger=th)]
            impostor += [best(allref, pr) for pr in idx(person=other)]
    gen, impostor, cross = map(np.array, (gen, impostor, cross))
    print(f"  other person's touches: {len(impostor)}, highest score {impostor.max()}, "
          f"99.9th pct {np.percentile(impostor, 99.9):.0f}; own other-finger best {cross.max()}")
    for th in TH:
        p1 = (gen >= th).mean()
        print(f"  threshold {th:4d}: 1st touch {100*p1:5.1f}%  within 2 {100*(1-(1-p1)**2):5.1f}%  "
              f"within 3 {100*(1-(1-p1)**3):5.1f}% | other person accepted {int((impostor >= th).sum())}/{len(impostor)}")
    print("  per finger, 1st touch at 50: " + "  ".join(f"{f.replace('-', ' ')} {100*(np.array(v) >= 50).mean():.0f}%" for f, v in perfinger.items()))
