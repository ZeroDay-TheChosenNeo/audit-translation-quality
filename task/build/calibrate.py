#!/usr/bin/env python3
"""Compare identified estimates with stable but inadmissible shortcuts."""
from pathlib import Path
import csv,gzip
import numpy as np

ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/"environment"/"data"
SYSTEMS=("aurora","beacon","cobalt")
def read(path):
    with gzip.open(path,"rt") as f:return list(csv.DictReader(f))
frame={r["segment_id"]:r for r in read(DATA/"translation_frame.csv.gz")}; reviews=read(DATA/"human_reviews.csv.gz")
truth=np.load(ROOT/"tests"/"truth"/"translation_truth.npz")

def estimate(rows, weight):
    a=[]; c=[]
    for system in SYSTEMS:
        rr=[r for r in rows if r["system"]==system]; w=np.array([weight(r,frame[r["segment_id"]]) for r in rr])
        ya=np.array([int(r["adequate"]) for r in rr]); yc=np.array([int(r["critical_error"]) for r in rr])
        a.append((w*ya).sum()/w.sum()); c.append((w*yc).sum()/w.sum())
    return np.array(a),np.array(c)

blind=[r for r in reviews if r["blind_audit"]=="1"]
routes={
 "correct_all_completed":estimate(reviews,lambda r,f:float(f["target_weight"])/(float(r["invitation_probability"])*float(r["completion_probability"]))),
 "correct_blind_only":estimate(blind,lambda r,f:float(f["target_weight"])/(float(r["invitation_probability"])*float(r["blind_audit_probability"]))),
 "wrong_review_average":estimate(reviews,lambda r,f:1.0),
 "wrong_target_only":estimate(reviews,lambda r,f:float(f["target_weight"])),
 "wrong_invitation_only":estimate(reviews,lambda r,f:1/float(r["invitation_probability"])),
 "wrong_ignore_completion":estimate(reviews,lambda r,f:float(f["target_weight"])/float(r["invitation_probability"])),
 "wrong_no_target_mix":estimate(reviews,lambda r,f:1/(float(r["invitation_probability"])*float(r["completion_probability"]))),
 "wrong_unweighted_blind":estimate(blind,lambda r,f:1.0),
}
ta=truth["adequacy"]; tc=truth["critical_error_rate"]
for name,(a,c) in routes.items():
    err=max(abs(a-ta).max(),abs(c-tc).max())
    print(f"{name:25s} maxerr={err:.5f} best={SYSTEMS[int(a.argmax())]} adequacy="+" ".join(f"{x:.4f}" for x in a)+" critical="+" ".join(f"{x:.4f}" for x in c))
