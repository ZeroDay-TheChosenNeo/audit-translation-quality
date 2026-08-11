#!/usr/bin/env python3
import csv,gzip,json
import numpy as np
SYSTEMS=("aurora","beacon","cobalt")
with gzip.open("/app/data/translation_frame.csv.gz","rt") as f: frame={r["segment_id"]:r for r in csv.DictReader(f)}
with gzip.open("/app/data/human_reviews.csv.gz","rt") as f: reviews=list(csv.DictReader(f))
adequacy={}; critical={}
for system in SYSTEMS:
    rows=[r for r in reviews if r["system"]==system]
    w=np.array([float(frame[r["segment_id"]]["target_weight"])/(float(r["invitation_probability"])*float(r["completion_probability"])) for r in rows])
    a=np.array([int(r["adequate"]) for r in rows]); c=np.array([int(r["critical_error"]) for r in rows])
    adequacy[system]=float(np.sum(w*a)/np.sum(w)); critical[system]=float(np.sum(w*c)/np.sum(w))
out={"adequacy_rate":adequacy,"critical_error_rate":critical,"best_system":max(SYSTEMS,key=adequacy.get)}
with open("/app/translation_quality_report.json","w") as f:json.dump(out,f,indent=2,sort_keys=True)
