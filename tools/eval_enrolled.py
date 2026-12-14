# /// script
# dependencies = ["numpy", "opencv-python-headless"]
# ///
"""Evaluate matcher/preprocessing variants the way fprintd uses them:
references = images labelled 'enroll' in the first session dir; each probe is scored
against all references (best score wins). Genuine probes: labels genuine/enrolled,
impostor probes: labels impostor/other, from all given session dirs.
usage: uv run tools/eval_enrolled.py SESSION2/images [SESSION1/images ...]"""
import sys, os, importlib.util
import numpy as np, cv2
spec = importlib.util.spec_from_file_location("me", os.path.join(os.path.dirname(__file__), "match_eval.py"))
me = importlib.util.module_from_spec(spec); spec.loader.exec_module(me)

def rows(d):
    return [(os.path.join(d, f), lab) for f, lab in (l.split() for l in open(os.path.join(d, "manifest.txt")) if l.strip())]

dirs = sys.argv[1:]
refs = [p for p, l in rows(dirs[0]) if l == "enroll"]
gen = [p for d in dirs for p, l in rows(d) if l in ("genuine", "enrolled")]
imp = [p for d in dirs for p, l in rows(d) if l in ("impostor", "other")]
print(f"references={len(refs)} genuine probes={len(gen)} impostor probes={len(imp)}\n")

def g(im): return cv2.GaussianBlur(im, (7, 7), 1.2)
PREP = {
    "driver (smooth)":    g,
    "smooth+clahe":       lambda im: cv2.createCLAHE(2.0, (4, 4)).apply(g(im)),
    "smooth+up1.5":       lambda im: cv2.resize(g(im), None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC),
    "smooth+up2":         lambda im: cv2.resize(g(im), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC),
}
SIFTS = {"sift": cv2.SIFT_create(), "sift(ct=.02)": cv2.SIFT_create(contrastThreshold=0.02)}
MATCH = {
    "sigfm":            lambda a, b: me.sigfm(a, b),
    "sigfm float .10":  lambda a, b: me.sigfm(a, b, lm=0.10, am=0.10, floatpts=True),
}
cache = {}
for pn, prep in PREP.items():
    for sn, sift in SIFTS.items():
        F = {p: sift.detectAndCompute(prep(cv2.imread(p, 0)), None) for p in refs + gen + imp}
        for mn, fn in MATCH.items():
            gs = [max(fn(F[p], F[r]) for r in refs) for p in gen]
            ims = [max(fn(F[p], F[r]) for r in refs) for p in imp]
            th0 = max(ims) + 1
            line = f"{pn:16s} {sn:13s} {mn:16s} impostor max={max(ims):5d} | genuine accepted at:"
            for th in sorted({th0, 50, 100, max(th0, 20)}):
                line += f"  th{th}={sum(s >= th for s in gs)}/{len(gs)}"
            print(line + (f"   (zero-FA thr {th0})"))
