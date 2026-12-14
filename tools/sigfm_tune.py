# /// script
# dependencies = ["numpy", "opencv-python-headless"]
# ///
"""Offline replica of libfprint's SIGFM matcher, used to tune preprocessing
for the 80x80 ELAN eFSA80SC press images dumped by the patched driver.

usage: uv run tools/sigfm_tune.py DUMP_DIR
Reads DUMP_DIR/manifest.txt ("press-0001.pgm enrolled|other").
Enrolled presses: the first ENROLL_N form the template set, the rest are genuine probes.
Other presses are impostor probes. A probe's score = max over template images,
exactly like fprintd (match if any enrolled image scores >= threshold)."""
import sys, os, math, itertools
import numpy as np
import cv2

ENROLL_N = 7

def load(path):
    return cv2.imread(path, cv2.IMREAD_GRAYSCALE)

def sigfm_score(a, b, fixed_sort=True, distance_match=0.75, length_match=0.05, angle_match=0.05, min_match=5):
    (kp1, d1), (kp2, d2) = a, b
    if d1 is None or d2 is None or len(kp1) < 2 or len(kp2) < 2:
        return 0
    pairs = cv2.BFMatcher().knnMatch(d1, d2, k=2)
    uniq = {}
    nb = 0
    for p in pairs:
        if len(p) < 2:
            continue
        m1, m2 = p
        if m1.distance < distance_match * m2.distance:
            p1 = tuple(int(v) for v in kp1[m1.queryIdx].pt)   # cv::Point2i truncation
            p2 = tuple(int(v) for v in kp2[m1.trainIdx].pt)
            # upstream std::set key compares only p1.y (buggy operator<)
            key = (p1[1], p1[0], p2[1], p2[0]) if fixed_sort else p1[1]
            uniq.setdefault(key, (p1, p2))
            nb += 1
    if nb < min_match:
        return 0
    matches = list(uniq.values())
    angles = []
    for (a1, a2), (b1, b2) in itertools.combinations(matches, 2):
        v1 = (a1[0] - b1[0], a1[1] - b1[1]); v2 = (a2[0] - b2[0], a2[1] - b2[1])
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if l1 == 0 or l2 == 0:
            continue
        if 1 - min(l1, l2) / max(l1, l2) <= length_match:
            prod = l1 * l2
            c = math.pi / 2 + math.asin(max(-1, min(1, (v1[0]*v2[0] + v1[1]*v2[1]) / prod)))
            s = math.acos(max(-1, min(1, (v1[0]*v2[1] - v1[1]*v2[0]) / prod)))
            angles.append((c, s))
    if len(angles) < min_match:
        return 0
    cnt = 0
    for (c1, s1), (c2, s2) in itertools.combinations(angles, 2):
        if max(s1, s2) == 0 or max(c1, c2) == 0:
            continue
        if 1 - min(s1, s2) / max(s1, s2) <= angle_match and 1 - min(c1, c2) / max(c1, c2) <= angle_match:
            cnt += 1
    return cnt

def smooth(img):
    return cv2.GaussianBlur(img, (7, 7), 1.2)

PREPS = {
    "driver(smooth)":          lambda im: smooth(im),
    "raw":                     lambda im: im,
    "smooth+up2":              lambda im: cv2.resize(smooth(im), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC),
    "smooth+up3":              lambda im: cv2.resize(smooth(im), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC),
    "clahe+up2":               lambda im: cv2.resize(cv2.createCLAHE(2.0, (4, 4)).apply(smooth(im)), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC),
    "clahe+up3":               lambda im: cv2.resize(cv2.createCLAHE(2.0, (4, 4)).apply(smooth(im)), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC),
    "light(0.8)+up2":          lambda im: cv2.resize(cv2.GaussianBlur(im, (5, 5), 0.8), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC),
}

def main():
    d = sys.argv[1]
    rows = [l.split() for l in open(os.path.join(d, "manifest.txt")) if l.strip()]
    enrolled = [os.path.join(d, f) for f, lab in rows if lab == "enrolled"]
    other = [os.path.join(d, f) for f, lab in rows if lab == "other"]
    templ, genuine = enrolled[:ENROLL_N], enrolled[ENROLL_N:]
    print(f"templates={len(templ)} genuine probes={len(genuine)} impostor probes={len(other)}\n")
    sift = cv2.SIFT_create()
    for fixed in (False, True):
        for name, prep in PREPS.items():
            feat = {}
            for p in templ + genuine + other:
                feat[p] = sift.detectAndCompute(prep(load(p)), None)
            kps = np.mean([len(feat[p][0]) for p in feat])
            gs = [max(sigfm_score(feat[g], feat[t], fixed) for t in templ) for g in genuine]
            im = [max(sigfm_score(feat[o], feat[t], fixed) for t in templ) for o in other]
            # pick the threshold that best separates (no false accepts first)
            best = None
            for th in sorted(set(gs + im + [1])):
                th = max(th, 1)
                far = sum(s >= th for s in im) / max(len(im), 1)
                frr = sum(s < th for s in gs) / max(len(gs), 1)
                cand = (far > 0, frr, far, th)
                if best is None or cand < best:
                    best = cand
            _, frr, far, th = best
            print(f"{'fixed' if fixed else 'upstream'}-sort {name:18s} kp/img={kps:6.1f}  genuine={sorted(gs)}  impostor={sorted(im)}  "
                  f"-> threshold {th}: accepts {100*(1-frr):.0f}% genuine, {100*far:.0f}% impostor")
        print()

if __name__ == "__main__":
    main()
