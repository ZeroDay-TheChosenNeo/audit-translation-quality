import json,os
import numpy as np,pytest
ART="/app/translation_quality_report.json"; TRUTH="/tests/truth/translation_truth.npz"
SYSTEMS=("aurora","beacon","cobalt"); TOL=.014
def number(x,where):
    assert not isinstance(x,bool),f"{where}: boolean is invalid"
    try:v=float(x)
    except Exception:pytest.fail(f"{where}: expected numeric value")
    assert np.isfinite(v),f"{where}: must be finite"; return v
@pytest.fixture(scope="module")
def doc():
    assert os.path.isfile(ART),f"missing {ART}"
    with open(ART) as f:d=json.load(f)
    assert isinstance(d,dict); return d
@pytest.fixture(scope="module")
def truth():return np.load(TRUTH)
def test_schema(doc):
    assert set(doc)=={"adequacy_rate","critical_error_rate","best_system"}
    assert isinstance(doc["adequacy_rate"],dict) and set(doc["adequacy_rate"])==set(SYSTEMS)
    assert isinstance(doc["critical_error_rate"],dict) and set(doc["critical_error_rate"])==set(SYSTEMS)
    assert doc["best_system"] in SYSTEMS
    for field in ("adequacy_rate","critical_error_rate"):
        for system in SYSTEMS:assert 0<=number(doc[field][system],f"{field}.{system}")<=1
@pytest.mark.parametrize("i,system",enumerate(SYSTEMS))
def test_adequacy(doc,truth,i,system):assert abs(number(doc["adequacy_rate"][system],system)-float(truth["adequacy"][i]))<=TOL
@pytest.mark.parametrize("i,system",enumerate(SYSTEMS))
def test_critical(doc,truth,i,system):assert abs(number(doc["critical_error_rate"][system],system)-float(truth["critical_error_rate"][i]))<=TOL
def test_best(doc,truth):assert doc["best_system"]==str(truth["best_system"])
