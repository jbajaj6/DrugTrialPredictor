"""B55: one first-public regimen-text addition to the accepted B53 resource HGB."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import re
import time
for _key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_key] = "2"
import duckdb
import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import HashingVectorizer
from . import all_trials_b48 as base
from . import prior_phase_models_b53 as b53

ROOT, PROCESSED = base.ROOT, base.PROCESSED
DATA = PROCESSED / "b48_data_full_2026-11-30_v3"
RESOURCES = PROCESSED / "b49_resources_full_2026-11-30_v1"
BASELINE = PROCESSED / "b53_reference_all_resource_baseline_models_2026-11-30_v1"
BASELINE_REVIEW = PROCESSED / "b50_b53_numerical_review_2026-11-30_v1/reference_all_resource_baseline_reuse.json"
BASE_GROUP = "design+sponsor+exact_probable"
GROUP = "resource_regimen_text"
REGIMEN = ("b55_drug_description_count", "b55_dose_cue", "b55_oral_cue", "b55_iv_cue", "b55_daily_cue", "b55_combination_cue", "b55_arm_description_count", "b55_arm_missing")
TEXT = tuple(f"b55_regimen_text_{i:02d}" for i in range(32))
FEATURES = REGIMEN + TEXT
POLICY = {"task":"B55_resource_regimen_text", "outcome":"reference", "cohort":"all", "years":list(base.YEARS), "model":"hist_gradient_boosting", "baseline":"B53_design+sponsor+exact_probable", "encoder":"fixed_HashingVectorizer_32_unigram_bigram_l2_non_neural_no_fit", "text_fields":["first_public_DRUG_intervention_description", "first_public_arm_description"], "source":"exact_first_public_NCT_version_and_parent_date", "final_holdout":"sealed"}

def sha(path): return base.sha(Path(path))
def fresh(out):
    if out.resolve().parent != PROCESSED.resolve() or not out.name.startswith("b55_"): raise ValueError("B55 output must be a new data/processed/b55_* directory")
    out.mkdir(exist_ok=False)
def cue(text,pattern): return int(bool(re.search(pattern,text or "",flags=re.I)))
def regimen_features(interventions,arms):
    drugs=[str(x or "") for x in interventions]
    arm_text=[str(x or "") for x in (arms if arms is not None else [])]
    s=" | ".join(drugs)
    # Wording cues in DRUG intervention descriptions, not observed administration.
    return (sum(bool(x.strip()) for x in drugs), cue(s,r"\b\d+(?:\.\d+)?\s*(?:mg|mcg|µg|g|ml|iu|unit)s?\b"), cue(s,r"\boral(?:ly)?\b|\bby mouth\b|\bp\.o\.\b"), cue(s,r"intravenous|\biv\b|\bi\.v\.\b|infusion"), cue(s,r"\bdaily\b|\bonce a day\b|\btwice a day\b|\bqd\b|\bbid\b"), cue(s,r"\bcombination\b|\bplus\b|\bco.administered\b|\bconcomitant\b"), sum(bool(x.strip()) for x in arm_text), int(arms is None))
def regimen_text(interventions,arms):
    # Field markers keep the two source types separate. Arm prose may mention comparators.
    return " DRUG_END ".join(str(x or "")[:10000] for x in interventions)+" ARM_START "+" ARM_END ".join(str(x or "")[:10000] for x in (arms or []))
def vectorizer(): return HashingVectorizer(n_features=len(TEXT),ngram_range=(1,2),alternate_sign=True,norm="l2",stop_words="english",dtype=np.float32)
def exact_join(left,right):
    if left.nct_id.duplicated().any() or right.nct_id.duplicated().any(): raise ValueError("Duplicate trial keys")
    joined=left.merge(right,on=base.KEYS,how="left",validate="one_to_one",indicator=True)
    if len(joined)!=len(left) or not joined._merge.eq("both").all(): raise ValueError("Exact first-public key alignment failed")
    return joined.drop(columns="_merge")
def build_features(out):
    dm=base.verify(DATA)
    if dm["kind"]!="B48_data": raise ValueError("Accepted full B48 data required")
    b11=base.B11; bm=json.loads((b11/"manifest.json").read_text())
    for name in ("interventions_clean.parquet","arms_clean.parquet"):
        if sha(b11/name)!=bm["output_files_sha256"][name]: raise ValueError("B11 source hash mismatch")
    fresh(out)
    con=duckdb.connect(); con.execute("SET memory_limit='2GiB'"); con.execute("SET threads=2")
    con.execute(f"CREATE TEMP TABLE keys AS SELECT * FROM read_parquet({base.q(DATA/'input_keys.parquet')})")
    if con.execute("SELECT count(*) FROM keys").fetchone()[0]!=112938: raise ValueError("Full cohort key count changed")
    # Child date is inherited from the exact first-public parent version in B11.
    for alias,filename,where in (("drugs","interventions_clean.parquet","AND upper(c.intervention_type)='DRUG'"),("arms","arms_clean.parquet","")):
        con.execute(f"CREATE TEMP TABLE {alias} AS SELECT k.nct_id,k.first_public_nct_version,k.first_public_date,c.description FROM keys k JOIN read_parquet({base.q(b11/filename)}) c ON k.nct_id=c.nct_id AND k.first_public_nct_version=c.nct_version WHERE c.adapter_version_public_date=cast(k.first_public_date AS DATE) {where}")
        mismatch=con.execute(f"SELECT count(*) FROM keys k JOIN read_parquet({base.q(b11/filename)}) c ON k.nct_id=c.nct_id AND k.first_public_nct_version=c.nct_version WHERE c.adapter_version_public_date IS DISTINCT FROM cast(k.first_public_date AS DATE)").fetchone()[0]
        if mismatch: raise ValueError(f"{alias}: first-public parent date mismatch")
    drugs=con.execute("SELECT nct_id,first_public_nct_version,first_public_date,list(description ORDER BY description) descriptions FROM drugs GROUP BY ALL").df()
    arms=con.execute("SELECT nct_id,first_public_nct_version,first_public_date,list(description ORDER BY description) arm_descriptions FROM arms GROUP BY ALL").df()
    keys=pd.read_parquet(DATA/"input_keys.parquet")
    child=keys.merge(drugs,on=base.KEYS,how="left",validate="one_to_one").merge(arms,on=base.KEYS,how="left",validate="one_to_one")
    def as_list(x): return list(x) if isinstance(x,(list,np.ndarray)) else []
    values=[]; texts=[]
    for interventions,arm in zip(child.descriptions,child.arm_descriptions):
        i=as_list(interventions); a=as_list(arm) if isinstance(arm,(list,np.ndarray)) else None
        values.append(regimen_features(i,a)); texts.append(regimen_text(i,a))
    child[list(REGIMEN)]=pd.DataFrame(values,index=child.index)
    child[list(TEXT)]=vectorizer().transform(texts).toarray()
    child=child[base.KEYS+list(FEATURES)]
    if len(child)!=112938 or child.nct_id.duplicated().any() or child[list(FEATURES)].isna().any().any() or not np.isfinite(child[list(FEATURES)].to_numpy(dtype=float)).all(): raise ValueError("Feature coverage/alignment failure")
    child.to_parquet(out/"feature_rows.parquet",index=False)
    m={"kind":"B55_regimen_features","policy":POLICY,"code_sha256":sha(__file__),"base_data_manifest_sha256":sha(DATA/'manifest.json'),"b11_manifest_sha256":sha(b11/'manifest.json'),"source_hashes":{name:sha(b11/name) for name in ("interventions_clean.parquet","arms_clean.parquet")},"row_count":len(child),"coverage":{"drug_description_rows":len(drugs),"arm_description_rows":len(arms),"arm_missing_rows":int(child.b55_arm_missing.sum())},"features":list(FEATURES),"output_sha256":{"feature_rows.parquet":sha(out/'feature_rows.parquet')}}
    base.dump(out/"manifest.json",m); return m

def verify_features(directory):
    m=json.loads((directory/"manifest.json").read_text())
    if m.get("kind")!="B55_regimen_features" or m.get("policy")!=POLICY or m.get("code_sha256")!=sha(__file__) or m.get("base_data_manifest_sha256")!=sha(DATA/'manifest.json') or m.get("b11_manifest_sha256")!=sha(base.B11/'manifest.json') or m.get("output_sha256",{}).get("feature_rows.parquet")!=sha(directory/'feature_rows.parquet'): raise ValueError("B55 feature cache not authenticated")
    return m

def baseline_binding(years,columns,metadata):
    """Bounded B53 numerical reuse check; verify used predictions and every fold."""
    b53.pin_base()
    m=json.loads((BASELINE/"manifest.json").read_text())
    f=json.loads((BASELINE/"freeze.json").read_text())
    review=json.loads(BASELINE_REVIEW.read_text())
    approval=f.get("approval",{})
    if m.get("kind")!="B53_resource_baseline" or m.get("code_sha256")!=sha(b53.__file__) or m.get("freeze_sha256")!=sha(BASELINE/"freeze.json") or f.get("code_sha256")!=sha(b53.__file__) or f.get("test_code_sha256")!=sha(ROOT/'tests/test_prior_phase_models_b53.py'):
        raise ValueError("B53 baseline frozen code/test/manifest mismatch")
    if m.get("actual_fits")!=24 or f.get("data_manifest_sha256")!=sha(DATA/'manifest.json') or f.get("model_cohort")!="all" or f.get("outcomes")!=["reference"] or f.get("years")!=list(base.YEARS) or f.get("model_settings")!=base.MODEL_SETTINGS or BASE_GROUP not in f.get("selected_groups",[]) or f.get("feature_groups",{}).get(BASE_GROUP)!=list(columns):
        raise ValueError("B53 baseline data/cohort/folds/model columns mismatch")
    if f.get("resources",{}).get("manifest_sha256")!=metadata["manifest_sha256"] or approval.get("resource_manifest_sha256")!=metadata["manifest_sha256"] or not base.named_independent(approval) or approval.get("task")!="B53_PREFIT" or approval.get("decision")!="PASS_REAL_DATA_CHECKS" or approval.get("allow_model_fits") is not True or BASE_GROUP not in approval.get("approved_feature_groups",[]) or approval.get("model_code_sha256")!=sha(b53.__file__) or approval.get("test_code_sha256")!=sha(ROOT/'tests/test_prior_phase_models_b53.py'):
        raise ValueError("B53 baseline resource/independent prefit mismatch")
    if not base.named_independent(review) or review.get("task")!="BASELINE_NUMERICAL_REVIEW" or review.get("decision")!="PASS_NUMERICAL_REPLAY" or review.get("allow_baseline_reuse") is not True or review.get("baseline_manifest_sha256")!=sha(BASELINE/'manifest.json') or review.get("baseline_data_manifest_sha256")!=sha(DATA/'manifest.json') or review.get("baseline_runner_code_sha256")!=sha(b53.__file__) or review.get("baseline_test_code_sha256")!=sha(ROOT/'tests/test_prior_phase_models_b53.py') or BASE_GROUP not in review.get("approved_feature_groups",[]) or not set(years).issubset(review.get("years",[])):
        raise ValueError("B53 independent numerical reuse review mismatch")
    listed=m.get("output_sha256",{})
    if listed.get("validation_predictions.parquet")!=sha(BASELINE/"validation_predictions.parquet"):
        raise ValueError("B53 saved prediction hash mismatch")
    allpred=pd.read_parquet(BASELINE/"validation_predictions.parquet")
    selected=allpred[(allpred.model=="hist_gradient_boosting")&(allpred.feature_group==BASE_GROUP)&(allpred.outcome=="reference")&(allpred.year.isin(years))]
    if selected[base.KEYS].duplicated().any() or len(selected)!=sum({2016:5588,2017:5410,2018:4884,2019:4244}[y] for y in years) or not np.isfinite(selected.probability).all() or not selected.probability.between(0,1).all():
        raise ValueError("B53 HGB baseline support/probability mismatch")
    for year in years:
        cell=f"{year}_reference_hist_gradient_boosting_design_sponsor_exact_probable/predictions.parquet"
        if listed.get(cell)!=sha(BASELINE/cell): raise ValueError("B53 HGB cell prediction hash mismatch")
        folds=base.model_fold_keys(DATA,year,"reference","all")
        if f.get("cohort_folds",{}).get(str(year))!=base.cohort_fold_binding(folds): raise ValueError("B53 frozen fold binding mismatch")
        expected=folds["validation"].loc[lambda d:d.label.notna(),base.KEYS+["label"]]
        actual=selected.loc[selected.year.eq(year),base.KEYS+["label"]]
        b53.same_keys_labels(actual,expected)
    return selected[base.KEYS+["year","label","probability"]].rename(columns={"probability":"baseline_probability"})

def evaluate(features,out,approval,pilot=False):
    fm=verify_features(features); years=[2016] if pilot else list(base.YEARS)
    rows=pd.read_parquet(DATA/"feature_rows.parquet")
    rows,groups,metadata=base.resource_join(rows,RESOURCES)
    basecols=groups[BASE_GROUP]
    old=baseline_binding(years,basecols,metadata)
    rows=exact_join(rows,pd.read_parquet(features/"feature_rows.parquet"))
    cols=basecols+FEATURES
    gate=json.loads(Path(approval).read_text())
    expected={"task":"B55_PREFIT","decision":"PASS_REAL_DATA_CHECKS","allow_model_fits":True,"code_sha256":sha(__file__),"test_sha256":sha(ROOT/'tests/test_extension_b55.py'),"feature_manifest_sha256":sha(features/'manifest.json'),"data_manifest_sha256":sha(DATA/'manifest.json'),"baseline_manifest_sha256":sha(BASELINE/'manifest.json'),"resource_manifest_sha256":sha(RESOURCES/'manifest.json'),"outcome":"reference","cohort":"all","model":"hist_gradient_boosting","approved_group":GROUP,"approved_mode":"pilot" if pilot else "full","approved_years":years}
    if not base.named_independent(gate) or any(gate.get(k)!=v for k,v in expected.items()): raise ValueError("Named independent exact B55 prefit approval required")
    freeze={"policy":POLICY,"code_sha256":sha(__file__),"approval_sha256":sha(approval),"feature_manifest_sha256":sha(features/'manifest.json'),"base_data_manifest_sha256":sha(DATA/'manifest.json'),"baseline_manifest_sha256":sha(BASELINE/'manifest.json'),"baseline_review_sha256":sha(BASELINE_REVIEW),"resource_manifest_sha256":sha(RESOURCES/'manifest.json'),"group":GROUP,"columns":list(cols),"years":years,"pilot":pilot,"model_settings":base.MODEL_SETTINGS["hist_gradient_boosting"],"baseline_key_sha256":base.key_signature(old)}
    if out.exists():
        if json.loads((out/"freeze.json").read_text())!=freeze: raise ValueError("Existing output has different frozen scope")
    else:
        fresh(out);base.dump(out/"freeze.json",freeze)
    predictions=[];started=time.monotonic()
    for year in years:
        folds=base.model_fold_keys(DATA,year,"reference","all")
        tr=folds["train"].loc[lambda d:d.label.notna()].copy();va=folds["validation"].loc[lambda d:d.label.notna()].copy()
        if pilot: tr=tr.head(1000);va=va.head(200)
        train=tr.merge(rows,on=base.KEYS,validate="one_to_one",indicator=True);valid=va.merge(rows,on=base.KEYS,validate="one_to_one",indicator=True)
        if not train._merge.eq("both").all() or not valid._merge.eq("both").all() or tr.label.nunique()!=2 or va.label.nunique()!=2: raise ValueError("Fold join/class support failure")
        cell=out/f"{year}_{GROUP}"
        if (cell/"manifest.json").exists():
            cm=json.loads((cell/"manifest.json").read_text());saved=cm.get("output_sha256",{})
            if saved and all(sha(cell/name)==value for name,value in saved.items()):
                pred=pd.read_parquet(cell/"predictions.parquet")
                if len(pred)==len(valid) and base.key_signature(pred)==base.key_signature(valid): predictions.append(pred);print(f"{year} verified cached cell",flush=True);continue
        if cell.exists(): raise ValueError("Interrupted cell exists; inspect before retry")
        base.resource_guard(out,started)
        cell.mkdir()
        clf=base.make_model("hist_gradient_boosting",cols);clf.fit(train[list(cols)],train.label)
        prob=clf.predict_proba(valid[list(cols)])[:,1]
        joblib.dump(clf,cell/"model.joblib",compress=("xz",3))
        pred=valid[base.KEYS+["label"]].assign(year=year,group=GROUP,probability=prob)
        pred=pred.merge(old,on=base.KEYS+["year","label"],validate="one_to_one")
        if len(pred)!=len(valid): raise ValueError("B53 baseline key/label alignment failed")
        pred.to_parquet(cell/"predictions.parquet",index=False)
        base.dump(cell/"metrics.json",{"new":base.metrics(pred.label,pred.probability,"reference"),"baseline":base.metrics(pred.label,pred.baseline_probability,"reference"),"n":len(pred),"pilot_operational_only":pilot})
        base.dump(cell/"manifest.json",{"output_sha256":{p.name:sha(p) for p in cell.iterdir() if p.name!="manifest.json"}})
        predictions.append(pred);print(f"{year} {GROUP} n={len(pred)}",flush=True)
    allpred=pd.concat(predictions,ignore_index=True);allpred.to_parquet(out/"validation_predictions.parquet",index=False)
    aggregate={"group":GROUP,"n":len(allpred),"new":base.metrics(allpred.label,allpred.probability,"reference"),"baseline":base.metrics(allpred.label,allpred.baseline_probability,"reference")}
    base.dump(out/"aggregate_metrics.json",aggregate)
    m={"kind":"B55_pilot" if pilot else "B55_models","freeze_sha256":sha(out/"freeze.json"),"output_sha256":{str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!="manifest.json"},"aggregate":aggregate,"feature_coverage":fm["coverage"]}
    base.dump(out/"manifest.json",m);return m

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="command",required=True)
    f=s.add_parser("features");f.add_argument("--out",type=Path,required=True)
    e=s.add_parser("evaluate");e.add_argument("--features",type=Path,required=True);e.add_argument("--out",type=Path,required=True);e.add_argument("--approval",type=Path,required=True);e.add_argument("--pilot",action="store_true")
    a=p.parse_args();result=build_features(a.out) if a.command=="features" else evaluate(a.features,a.out,a.approval,a.pilot)
    print(json.dumps({"kind":result["kind"],"output":str(a.out)},sort_keys=True))
if __name__=="__main__": main()
