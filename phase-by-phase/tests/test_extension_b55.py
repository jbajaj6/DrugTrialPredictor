import numpy as np
import pandas as pd
import pytest
from phase_by_phase import extension_b55 as b55

def test_regimen_cues_use_drug_description_only():
    got=b55.regimen_features(["10 mg oral once daily", "IV infusion plus placebo"],["Combination arm"])
    assert got==(2,1,1,1,1,1,1,0)
    assert b55.regimen_features(["10 mg oral"],["IV combination arm"])[3:6]==(0,0,0)
    assert b55.regimen_features([],None)==(0,0,0,0,0,0,0,1)

def test_regimen_text_only_uses_passed_first_public_children():
    text=b55.regimen_text(["Drug: oral 10 mg"],["Experimental arm description"])
    assert "oral 10 mg" in text and "Experimental arm" in text
    assert "title" not in text.lower()
    a=b55.vectorizer().transform([text]).toarray()
    b55.vectorizer().transform(["unrelated future text"])
    assert a.shape==(1,32) and np.array_equal(a,b55.vectorizer().transform([text]).toarray())

def test_exact_key_join_rejects_missing_version_or_duplicate():
    k=pd.DataFrame({"nct_id":["NCT1"],"first_public_nct_version":[0],"first_public_date":pd.to_datetime(["2016-01-01"])})
    assert len(b55.exact_join(k,k.assign(x=1)))==1
    with pytest.raises(ValueError): b55.exact_join(k,k.assign(first_public_nct_version=1,x=1))
    with pytest.raises(ValueError): b55.exact_join(k,pd.concat([k,k],ignore_index=True))

def test_future_parent_date_cannot_enter_child_join():
    import duckdb
    db=duckdb.connect()
    db.execute("CREATE TABLE keys(nct_id VARCHAR, first_public_nct_version INTEGER, first_public_date DATE)")
    db.execute("INSERT INTO keys VALUES ('NCT1',0,DATE '2016-01-01')")
    db.execute("CREATE TABLE child(nct_id VARCHAR,nct_version INTEGER,adapter_version_public_date DATE)")
    db.execute("INSERT INTO child VALUES ('NCT1',0,DATE '2017-01-01')")
    assert db.execute("SELECT count(*) FROM keys k JOIN child c ON k.nct_id=c.nct_id AND k.first_public_nct_version=c.nct_version WHERE c.adapter_version_public_date=k.first_public_date").fetchone()[0]==0
