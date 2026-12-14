# /// script
# dependencies = ["numpy", "opencv-python-headless"]
# ///
"""Leave-one-out evaluation of matchers on labelled press images.
Genuine: each 'enrolled' image vs all OTHER enrolled images (best score).
Impostor: each 'other' image vs all enrolled images (best score).
usage: uv run tools/match_eval.py IMAGES_DIR [IMAGES_DIR ...]"""
import sys, os, math, itertools
import numpy as np, cv2

def sigfm(a, b, ratio=0.75, lm=0.05, am=0.05, min_match=5, floatpts=False):
    (k1, d1), (k2, d2) = a, b
    if d1 is None or d2 is None or len(k1) < 2 or len(k2) < 2: return 0
    uniq = {}
    for p in cv2.BFMatcher().knnMatch(d1, d2, k=2):
        if len(p) == 2 and p[0].distance < ratio * p[1].distance:
            q, t = k1[p[0].queryIdx].pt, k2[p[0].trainIdx].pt
            if not floatpts: q, t = tuple(map(int, q)), tuple(map(int, t))
            uniq.setdefault((q, t), (q, t))
    m = list(uniq.values())
    if len(m) < min_match: return 0
    ang = []
    for (a1, a2), (b1, b2) in itertools.combinations(m, 2):
        v1 = (a1[0]-b1[0], a1[1]-b1[1]); v2 = (a2[0]-b2[0], a2[1]-b2[1])
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if l1 == 0 or l2 == 0: continue
        if 1 - min(l1, l2)/max(l1, l2) <= lm:
            pr = l1*l2
            ang.append((math.pi/2 + math.asin(max(-1, min(1, (v1[0]*v2[0]+v1[1]*v2[1])/pr))),
                        math.acos(max(-1, min(1, (v1[0]*v2[1]-v1[1]*v2[0])/pr)))))
    if len(ang) < min_match: return 0
    c = 0
    for (c1, s1), (c2, s2) in itertools.combinations(ang, 2):
        if max(s1, s2) and max(c1, c2) and 1-min(s1, s2)/max(s1, s2) <= am and 1-min(c1, c2)/max(c1, c2) <= am:
            c += 1
    return c

def ransac(a, b, ratio=0.8):
    """inliers of a rotation+translation(+scale) model between ratio-test matches"""
    (k1, d1), (k2, d2) = a, b
    if d1 is None or d2 is None or len(k1) < 3 or len(k2) < 3: return 0
    good = [p[0] for p in cv2.BFMatcher().knnMatch(d1, d2, k=2) if len(p) == 2 and p[0].distance < ratio * p[1].distance]
    if len(good) < 4: return 0
    src = np.float32([k1[g.queryIdx].pt for g in good]); dst = np.float32([k2[g.trainIdx].pt for g in good])
    M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=3.0, maxIters=2000, confidence=0.99)
    if M is None: return 0
    s = math.hypot(M[0, 0], M[1, 0])
    if not 0.85 < s < 1.15: return 0          # same sensor: no real scale change
    return int(inl.sum())

PREP = {
    "smooth":  lambda im: cv2.GaussianBlur(im, (7, 7), 1.2),
    "raw":     lambda im: im,
    "up2":     lambda im: cv2.resize(cv2.GaussianBlur(im, (5, 5), 0.8), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC),
}
MATCH = {
    "sigfm(stock)":       lambda a, b: sigfm(a, b),
    "sigfm(float,0.10)":  lambda a, b: sigfm(a, b, lm=0.10, am=0.10, floatpts=True),
    "ransac-inliers":     ransac,
}

def load_sets(dirs):
    enr, oth = [], []
    for d in dirs:
        for line in open(os.path.join(d, "manifest.txt")):
            if line.strip():
                f, lab = line.split()
                (enr if lab == "enrolled" else oth).append(cv2.imread(os.path.join(d, f), 0))
    return enr, oth

def main():
    enr, oth = load_sets(sys.argv[1:])
    print(f"enrolled-finger images={len(enr)}  other-finger images={len(oth)}  (leave-one-out, {len(enr)-1} references)\n")
    sift = cv2.SIFT_create()
    for pn, prep in PREP.items():
        fe = [sift.detectAndCompute(prep(i), None) for i in enr]
        fo = [sift.detectAndCompute(prep(i), None) for i in oth]
        for mn, fn in MATCH.items():
            gen = [max(fn(fe[i], fe[j]) for j in range(len(fe)) if j != i) for i in range(len(fe))]
            imp = [max(fn(o, e) for e in fe) for o in fo]
            th = max(imp) + 1                            # smallest threshold with zero false accepts
            acc = sum(g >= th for g in gen)
            print(f"{pn:7s} {mn:18s} genuine={sorted(gen)}\n{'':26s} impostor={sorted(imp)}\n"
                  f"{'':26s} -> threshold {th}: {acc}/{len(gen)} genuine accepted, 0 impostors\n")

if __name__ == "__main__":
    main()
