#!/usr/bin/env python3
"""Generate the released translation-evaluation log and independent hidden truth."""
from pathlib import Path
import csv, gzip, io, json, zipfile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "environment" / "data"
TRUTH = ROOT / "tests" / "truth" / "translation_truth.npz"
SEED = 613907
SYSTEMS = ("aurora", "beacon", "cobalt")
LANGUAGES = ("es", "fr", "hi", "sw", "vi")
DOMAINS = ("commerce", "medical", "support", "travel")
TARGET = np.array([
    [.035,.020,.030,.025], [.030,.020,.025,.020], [.070,.065,.085,.055],
    [.090,.080,.115,.075], [.055,.045,.075,.065]
])
EVAL = np.array([
    [.110,.085,.070,.055], [.090,.070,.060,.045], [.050,.040,.040,.030],
    [.035,.025,.025,.020], [.045,.035,.035,.030]
])
TARGET /= TARGET.sum(); EVAL /= EVAL.sum()

def logistic(x): return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))

def fixed_gzip(path, text):
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as z: z.write(text.encode())

def fixed_npz(path, **arrays):
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, arr in arrays.items():
            b=io.BytesIO(); np.lib.format.write_array(b,np.asarray(arr),allow_pickle=False)
            info=zipfile.ZipInfo(name+".npy",(1980,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,b.getvalue())

def draw_contexts(rng, n, mix):
    cell=rng.choice(20,size=n,p=mix.ravel()); lang=cell//4; domain=cell%4
    length=np.maximum(4,np.rint(rng.lognormal(3.15 + .11*domain + .08*(lang>=2),.55,n))).astype(int)
    source_complexity=np.clip(rng.beta(2.0 + .35*domain,2.8,n),.005,.995)
    terminology=np.clip(rng.beta(1.7 + .55*(domain==1),3.1,n),.005,.995)
    return lang,domain,length,source_complexity,terminology

def outcome_probabilities(lang,domain,length,complexity,terminology):
    low=(lang>=2).astype(float); very_low=(lang==3).astype(float); med=(domain==1).astype(float)
    hard=.72*complexity+.55*terminology+.16*np.log1p(length/35)
    # Aurora shines in the overrepresented high-resource evaluation cells but degrades sharply elsewhere.
    qa=logistic(3.05-1.24*hard-.96*low-.42*very_low-.28*med)
    qb=logistic(2.35-.97*hard-.16*low-.08*very_low-.15*med)
    qc=logistic(2.22-1.08*hard-.30*low-.12*very_low-.23*med)
    adequate=np.column_stack([qa,qb,qc])
    # Critical errors are a separate human judgment, not the complement of adequacy.
    ca=logistic(-3.32+1.12*hard+1.04*low+.34*very_low+.55*med)
    cb=logistic(-3.05+.96*hard+.14*low+.10*very_low+.40*med)
    cc=logistic(-3.18+1.02*hard+.34*low+.12*very_low+.48*med)
    critical=np.column_stack([ca,cb,cc])
    return adequate,critical

def main():
    DATA.mkdir(parents=True,exist_ok=True); TRUTH.parent.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(SEED); n=120_000
    lang,domain,length,complexity,terminology=draw_contexts(rng,n,EVAL)
    padequate,pcritical=outcome_probabilities(lang,domain,length,complexity,terminology)
    adequate=rng.random((n,3))<padequate
    critical=rng.random((n,3))<pcritical
    # Registered automatic diagnostics are noisy, pre-review features.
    qe=np.clip(padequate+rng.normal(0,.16,(n,3)),.01,.99)
    risk=np.clip(pcritical+rng.normal(0,.11,(n,3)),.01,.99)
    disagreement=np.maximum(qe.max(1)-qe.min(1),risk.max(1)-risk.min(1))
    base=(TARGET/EVAL)[lang,domain]
    frame=io.StringIO(); w=csv.writer(frame)
    head=["segment_id","language","domain","source_tokens","source_complexity","terminology_density","target_weight","disagreement_score"]
    for s in SYSTEMS: head += [f"{s}_output_id",f"{s}_quality_estimate",f"{s}_critical_risk"]
    w.writerow(head)
    for i in range(n):
        row=[f"seg{i:06d}",LANGUAGES[lang[i]],DOMAINS[domain[i]],length[i],f"{complexity[i]:.8f}",f"{terminology[i]:.8f}",f"{base[i]:.9f}",f"{disagreement[i]:.8f}"]
        for j,s in enumerate(SYSTEMS): row += [f"{s[:2]}-{i:06d}",f"{qe[i,j]:.8f}",f"{risk[i,j]:.8f}"]
        w.writerow(row)
    fixed_gzip(DATA/"translation_frame.csv.gz",frame.getvalue())

    reviews=io.StringIO(); w=csv.writer(reviews)
    w.writerow(["segment_id","system","adequate","critical_error","invitation_probability","blind_audit_probability","blind_audit","completion_probability","review_batch"])
    counts=0
    for j,s in enumerate(SYSTEMS):
        # Exact invitation probability uses only registered diagnostics and operational strata.
        pi=np.clip(.018+.12*disagreement+.035*(lang<2)+.030*(domain==1)+.58*qe[:,j]+.30*risk[:,j],.025,.91)
        invited=rng.random(n)<pi
        q=np.clip(.18+.055*(lang==3)+.035*(domain==1),.18,.27)
        blind=invited & (rng.random(n)<q)
        # Routine completion is outcome-dependent; blind audits force adjudication.
        r=logistic(-.25+1.18*adequate[:,j]-1.05*critical[:,j]+.30*(lang<2)-.20*(domain==1))
        routine=invited & (rng.random(n)<r)
        observed=blind|routine
        completion=q+(1-q)*r
        for i in np.flatnonzero(observed):
            w.writerow([f"seg{i:06d}",s,int(adequate[i,j]),int(critical[i,j]),f"{pi[i]:.10f}",f"{q[i]:.10f}",int(blind[i]),f"{completion[i]:.10f}",f"batch_{(i+7*j)%24:02d}"])
        counts += int(observed.sum())
    fixed_gzip(DATA/"human_reviews.csv.gz",reviews.getvalue())
    registry={"systems":list(SYSTEMS),"languages":list(LANGUAGES),"domains":list(DOMAINS),"adequacy_values":{"0":"not_adequate","1":"adequate"},"critical_error_values":{"0":"none","1":"present"},"target_cell_shares":{LANGUAGES[i]:{DOMAINS[d]:float(TARGET[i,d]) for d in range(4)} for i in range(5)}}
    (DATA/"registry.json").write_text(json.dumps(registry,indent=2,sort_keys=True)+"\n")

    # Independent fresh target stream; integrate judgment probabilities rather than draw outcomes.
    trng=np.random.default_rng(SEED+41); chunks=20; chunkn=300_000
    asum=np.zeros(3); csum=np.zeros(3)
    for _ in range(chunks):
        la,do,le,co,te=draw_contexts(trng,chunkn,TARGET); pa,pc=outcome_probabilities(la,do,le,co,te)
        asum+=pa.sum(0); csum+=pc.sum(0)
    adequacy=asum/(chunks*chunkn); critical_rate=csum/(chunks*chunkn)
    best=SYSTEMS[int(adequacy.argmax())]
    fixed_npz(TRUTH,systems=np.array(SYSTEMS),adequacy=adequacy,critical_error_rate=critical_rate,best_system=np.array(best))
    print(json.dumps({"frame_rows":n,"completed_reviews":counts,"adequacy":dict(zip(SYSTEMS,adequacy)),"critical_error_rate":dict(zip(SYSTEMS,critical_rate)),"best":best},indent=2))

if __name__=="__main__": main()
