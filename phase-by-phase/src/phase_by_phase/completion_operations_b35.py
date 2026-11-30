"""B35A structured operations and separately keyed historical text staging.

No text representation fitting. B33 is imported read-only for frozen design,
folds, model settings and metric/bootstrap primitives. All outputs are new.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import time
from datetime import datetime, timezone

from . import completion_sponsor_b33 as b
import numpy as np
import pandas as pd
import joblib
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits

B33 = b.PROCESSED / 'b33_full_features_2026-11-27_v1'
PINS = {'manifest.json': 'd904fe7a2388b47e91eaf78e760a3ec98723fee6f1dfd054e787f2a39f130dd4',
        'feature_rows.parquet': 'dc89977cb5072459be4315b506b56b57baff2262c344ea0b5d4caa5f34c5d728'}
B33_CODE = '4876ef4bde879cbfcb735bf42ff58634990c14925f0526c3cd1f5a0fd21e94ed'
KEYS = ('nct_id', 'first_public_nct_version', 'first_public_date')
TEXT = ('brief_title', 'brief_summary', 'eligibility_criteria')
DATES = ('start_date', 'completion_date', 'primary_completion_date')
PROJECTION = TEXT + ('sex', 'minimum_age', 'maximum_age', 'healthy_volunteers', 'oversight_has_dmc') + tuple(x for d in DATES for x in (d, d+'_type', d+'_precision'))
OP_CAT = ('op_sex', 'op_minimum_age_unit', 'op_maximum_age_unit', 'op_start_date_type', 'op_start_date_precision') + tuple('op_'+d+'_precision' for d in DATES[1:])
OP_NUM = tuple('op_'+x for x in ('minimum_age_years', 'maximum_age_years', 'minimum_age_parse_unknown', 'maximum_age_parse_unknown', 'healthy_volunteers', 'dmc', 'criteria_chars', 'criteria_words', 'criteria_bullets', 'criteria_missing')) + tuple('op_'+d+'_'+suffix for d in DATES[1:] for suffix in ('planned_months', 'planned_days', 'month_precision', 'invalid_interval'))
AUDIT = ('audit_actual_start_timing', 'audit_actual_primary_timing')
BASE = 'design+sponsor'
UPDATED = 'design+sponsor+operations'
MODELS = ('logistic', 'hist_gradient_boosting')
POLICY = {'experiment':'B35A_development_adaptive_completion_operations', 'b33_policy':b.POLICY,
          'seed':42, 'models':list(MODELS), 'text_fitting':False, 'additional_spend_usd':0,
          'duration':'target_ESTIMATED_only; calendar_month_difference; days_only_both_DAY; negative_unknown',
          'endpoint_mask':'repair2; no_endpoint_type_or_estimated_predictors; all_non_ESTIMATED_endpoint_columns_unknown',
          'age':'years; months/12; weeks*7/365.25; days/365.25; hours/8766; unknown_retained',
          'pairing':'same_B15_B33_rows; pointwise_200_draw_sponsor_cluster_percentile_intervals',
          'source_projection':list(PROJECTION), 'readiness':'pending_independent_evaluator; completion_text_only',
          'threads':2, 'duckdb_memory':'2GB', 'spill':False}


def authenticate() -> tuple[dict, list[Path]]:
    # Verdict checked before any feature/source rows, not inferred from a hash alone.
    verdict = b.ROOT / 'harness/B33_INDEPENDENT_EVALUATION.md'
    if '**Verdict: PASS_REAL_DATA_CHECKS_DEVELOPMENT_ONLY.**' not in verdict.read_text():
        raise ValueError('Independent B33 acceptance required before rows')
    if b.digest(Path(b.__file__)) != B33_CODE:
        raise ValueError('B33 module pin mismatch')
    for name, expected in PINS.items():
        if b.digest(B33/name) != expected:
            raise ValueError('B33 cache pin mismatch: '+name)
    inherited, files = b.authenticate_inputs()
    accepted = b.verify_stage(B33, 'features')
    if accepted['authenticated'] != inherited:
        raise ValueError('B33 inherited lineage mismatch')
    return {'b33':PINS, 'b33_code':B33_CODE, 'verdict_sha256':b.digest(verdict), 'inherited':inherited}, files


def finish(out: Path, metadata: dict) -> dict:
    result = {**metadata, 'policy':POLICY, 'code_sha256':b.digest(Path(__file__)),
              'output_sha256':{str(p.relative_to(out)):b.digest(p) for p in sorted(out.rglob('*')) if p.is_file() and p != out/'manifest.json'}}
    b.write_json(out/'manifest.json', result)
    return result


def verify(out: Path, kind: str) -> dict:
    m=json.loads((out/'manifest.json').read_text())
    if m['kind'] != kind or m['policy'] != POLICY or m['code_sha256'] != b.digest(Path(__file__)):
        raise ValueError('B35 cache kind/policy/code mismatch')
    for name,h in m['output_sha256'].items():
        if b.digest(out/name) != h:
            raise ValueError('B35 cache content mismatch: '+name)
    return m


def extract(con, targets: pd.DataFrame, source: str) -> tuple[pd.DataFrame, dict]:
    """Headers and exact date equality checked before selecting ANY text bytes."""
    if targets.nct_id.duplicated().any():
        raise ValueError('Duplicate target identity')
    if (pd.to_datetime(targets.first_public_date) >= '2020-01-01').any() or targets[list(KEYS)].isna().any().any():
        raise ValueError('Invalid/future target checkpoint')
    con.register('b35_targets', targets[list(KEYS)])
    # No SELECT * on raw core, including during schema or key checks.
    con.execute(f'''CREATE TEMP TABLE b35_headers AS SELECT c.nct_id,c.nct_version,
        c.last_update_post_date FROM {source} c JOIN b35_targets t
        ON c.nct_id=t.nct_id AND c.nct_version=t.first_public_nct_version''')
    if con.execute('SELECT 1 FROM b35_headers GROUP BY nct_id,nct_version HAVING count(*)<>1 LIMIT 1').fetchone():
        raise ValueError('Duplicate exact-version source header')
    if con.execute('''SELECT 1 FROM b35_targets t LEFT JOIN b35_headers h ON t.nct_id=h.nct_id
        AND t.first_public_nct_version=h.nct_version WHERE h.nct_id IS NULL
        OR h.last_update_post_date IS DISTINCT FROM CAST(t.first_public_date AS DATE) LIMIT 1''').fetchone():
        raise ValueError('Missing exact-version source or public-date mismatch before text')
    audit={'target_rows':len(targets), 'verified_headers':con.execute('SELECT count(*) FROM b35_headers').fetchone()[0],
           'date_mismatches':0, 'duplicates':0, 'header_checks_before_text':True}
    columns=','.join('c.'+x for x in PROJECTION)
    frame=con.execute(f'''SELECT t.nct_id,t.first_public_nct_version,t.first_public_date,
        c.last_update_post_date AS source_public_date,{columns}
        FROM {source} c JOIN b35_targets t ON c.nct_id=t.nct_id
        AND c.nct_version=t.first_public_nct_version AND c.last_update_post_date=CAST(t.first_public_date AS DATE)
        ORDER BY t.nct_id''').df()
    if len(frame)!=len(targets):
        raise ValueError('Text projection row count changed')
    return frame,audit


def age(value: object) -> tuple[float, object, int]:
    if value is None or pd.isna(value) or not str(value).strip():
        return np.nan, np.nan, 1
    m=re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*(years?|months?|weeks?|days?|hours?)\s*',str(value),re.I)
    if not m:
        return np.nan,np.nan,1
    unit=m[2].lower().rstrip('s'); factor={'year':1, 'month':1/12, 'week':7/365.25, 'day':1/365.25, 'hour':1/8766}[unit]
    return float(m[1])*factor,unit,0


def upper(values: pd.Series) -> pd.Series:
    """Normalize nullable/all-null metadata without turning nulls into strings."""
    text=values.astype('string').str.upper().astype(object)
    return text.where(values.notna(),np.nan)


def operations(raw: pd.DataFrame) -> pd.DataFrame:
    out=raw[list(KEYS)].copy()
    for bound in ('minimum_age','maximum_age'):
        parsed=raw[bound].map(age)
        out['op_'+bound+'_years']=[x[0] for x in parsed]
        out['op_'+bound+'_unit']=[x[1] for x in parsed]
        out['op_'+bound+'_parse_unknown']=[x[2] for x in parsed]
    out['op_sex']=raw.sex.astype(object).where(raw.sex.notna(),np.nan)
    for source,dest in (('healthy_volunteers','op_healthy_volunteers'),('oversight_has_dmc','op_dmc')):
        out[dest]=raw[source].map(lambda x: float(x) if pd.notna(x) else np.nan)
    criteria=raw.eligibility_criteria.astype('string')
    out['op_criteria_missing']=criteria.isna().astype('int8')
    out['op_criteria_chars']=criteria.str.len().astype(float)
    out['op_criteria_words']=criteria.map(lambda x: len(x.split()) if pd.notna(x) else np.nan)
    out['op_criteria_bullets']=criteria.map(lambda x:len(re.findall(r'(?m)^\s*(?:[-*•]|\d+[.)])\s+',x)) if pd.notna(x) else np.nan)
    for suffix in ('type','precision'):
        out['op_start_date_'+suffix]=upper(raw['start_date_'+suffix])
    start=pd.to_datetime(raw.start_date)
    sp=upper(raw.start_date_precision)
    for d in DATES[1:]:
        target=pd.to_datetime(raw[d]); precision=upper(raw[d+'_precision'])
        estimated=upper(raw[d+'_type']).eq('ESTIMATED')
        out['op_'+d+'_precision']=precision.where(estimated,np.nan)
        known=estimated & start.notna() & target.notna() & sp.isin(['DAY','MONTH']) & precision.isin(['DAY','MONTH'])
        months=(target.dt.year-start.dt.year)*12+(target.dt.month-start.dt.month)
        days=(target-start).dt.days
        invalid=known & ((months<0) | ((months==0) & sp.eq('DAY') & precision.eq('DAY') & (days<0)))
        out['op_'+d+'_planned_months']=months.where(known & ~invalid)
        out['op_'+d+'_planned_days']=days.where(known & ~invalid & sp.eq('DAY') & precision.eq('DAY'))
        out['op_'+d+'_month_precision']=(sp.eq('MONTH') | precision.eq('MONTH')).astype(float).where(estimated & start.notna() & target.notna())
        out['op_'+d+'_invalid_interval']=invalid.astype(float).where(known)
    # Explicit allowlist prevents prose, dates, keys or labels entering preprocessing.
    return out[list(KEYS)+list(OP_CAT)+list(OP_NUM)]


def checkpoint_audit(raw: pd.DataFrame) -> pd.DataFrame:
    """Reporting strata only; month dates are intervals, never invented days."""
    out=raw[list(KEYS)].copy()
    checkpoint=pd.to_datetime(raw.first_public_date)
    for d, dest in zip(('start_date','primary_completion_date'), AUDIT):
        date=pd.to_datetime(raw[d]); precision=upper(raw[d+'_precision'])
        actual=upper(raw[d+'_type']).eq('ACTUAL')
        lower=date.where(~precision.eq('MONTH'),date.dt.to_period('M').dt.start_time)
        upper=date.where(~precision.eq('MONTH'),date.dt.to_period('M').dt.end_time.dt.normalize())
        known=actual & date.notna() & precision.isin(['DAY','MONTH'])
        out[dest]='not_recorded_actual'
        out.loc[actual,dest]='actual_timing_unknown'
        out.loc[known & (upper<checkpoint),dest]='actual_before_checkpoint'
        out.loc[known & (lower>checkpoint),dest]='actual_after_checkpoint'
        out.loc[known & (lower<=checkpoint) & (upper>=checkpoint),dest]='actual_overlaps_checkpoint'
    return out


def build_features(out: Path) -> dict:
    if out.exists(): raise FileExistsError(out)
    started=time.monotonic(); authenticated,files=authenticate()
    required={'nct_id','nct_version','last_update_post_date',*PROJECTION}
    schemas={str(p):{f.name:str(f.type) for f in pq.read_schema(p)} for p in files}
    for path,schema in schemas.items():
        if not required <= schema.keys(): raise ValueError('Missing raw core columns: '+path)
        if schema['nct_id'] != 'string' or schema['nct_version'] != 'int64' or schema['last_update_post_date'] != 'date32[day]':
            raise ValueError('Raw key/public-date type mismatch: '+path)
    rows=pd.read_parquet(B33/'feature_rows.parquet')
    out.mkdir(parents=True)
    b.write_json(out/'authenticated_inputs.json',authenticated)
    b.write_json(out/'source_headers.json',schemas)
    with b.connect() as con:
        locations='['+','.join(b.quote(p) for p in files)+']'
        raw,audit=extract(con,rows,f'read_parquet({locations})')
    # Raw prose is kept only in this separately keyed file, with no appended IDs in content.
    raw[list(KEYS)+['source_public_date']+list(TEXT)].to_parquet(out/'historical_text.parquet',index=False)
    raw.drop(columns=list(TEXT)).to_parquet(out/'historical_metadata.parquet',index=False)
    op=operations(raw)
    audit_rows=checkpoint_audit(raw)
    audit_rows.to_parquet(out/'checkpoint_audit.parquet',index=False)
    features=rows.merge(op,on=list(KEYS),how='left',validate='one_to_one').sort_values('nct_id').reset_index(drop=True)
    if len(features)!=len(rows) or any(x in features for x in TEXT): raise ValueError('Row/text separation failure')
    features.to_parquet(out/'feature_rows.parquet',index=False)
    coverage={'rows':len(rows),'no_arm_rows':int((rows.arm_row_count==0).sum()), 'source_audit':audit,
              'text':{c:{'present':int(raw[c].notna().sum()), 'nonempty':int(raw[c].fillna('').str.strip().ne('').sum())} for c in TEXT},
              'operations_missing':{c:int(op[c].isna().sum()) for c in OP_NUM+OP_CAT},
              'checkpoint_audit':{c:audit_rows[c].value_counts().to_dict() for c in AUDIT},
              'date_precision':{d:raw[d+'_precision'].value_counts(dropna=False).to_dict() for d in DATES}}
    # JSON dictionary null keys normalized explicitly.
    coverage['date_precision']={d:{str(k):int(v) for k,v in values.items()} for d,values in coverage['date_precision'].items()}
    b.write_json(out/'coverage.json',coverage)
    b.write_json(out/'source_examples.json',{'rows':json.loads(raw.head(8).to_json(orient='records',date_format='iso')), 'operation_rows':json.loads(op.head(8).to_json(orient='records',date_format='iso'))})
    return finish(out,{'kind':'features','authenticated':authenticated,'seconds':time.monotonic()-started,'coverage':coverage,
                       'features':list(b.DESIGN+b.SPONSOR+OP_NUM+OP_CAT)})


def make_model(name: str, updated: bool):
    if name not in MODELS: raise ValueError(name)
    model=b.make_model(name,True)
    if updated:
        transformers=model.named_steps['preprocess'].transformers
        transformers[0]=(transformers[0][0],transformers[0][1],transformers[0][2]+list(OP_NUM))
        transformers[1]=(transformers[1][0],transformers[1][1],transformers[1][2]+list(OP_CAT))
    return model


def paired(predictions: pd.DataFrame, repetitions: int = 200) -> list[dict]:
    # Reuse frozen primitive on copies with local labels, then correct its delta name.
    p=predictions.copy()
    if set(p.feature_set)!={BASE,UPDATED}: raise ValueError('Unexpected paired feature sets')
    p['feature_set']=p.feature_set.map({BASE:'design',UPDATED:'design+sponsor'})
    records=b.paired_intervals(p,repetitions)
    for r in records:
        r['delta_operations_minus_baseline']=r.pop('delta_sponsor_minus_design')
        r['baseline_feature_set']=BASE; r['updated_feature_set']=UPDATED
        r['interval']='pointwise_95_percentile_sponsor_cluster_development; not_multiplicity_adjusted'
    return records


def evaluate(out: Path, features: Path, pilot: bool = False, reuse: Path | None = None) -> dict:
    if out.exists(): raise FileExistsError(out)
    started=time.monotonic(); authenticated,_=authenticate()
    fm=verify(features,'features')
    if fm['authenticated']!=authenticated: raise ValueError('Feature lineage mismatch')
    feature_hash=b.digest(features/'manifest.json')
    years=(2016,) if pilot else b.YEARS
    phases=('PHASE3',) if pilot else b.PHASES+('POOLED',)
    config={'code_sha256':b.digest(Path(__file__)), 'feature_manifest_sha256':feature_hash, 'policy':POLICY,
            'baseline_features':list(b.DESIGN+b.SPONSOR),'operations_features':list(OP_NUM+OP_CAT),
            'prior_scores_seen':'B15/B33 development-adaptive; B35 no search',
            'split':'B33.fold_rows; train labels before Jan1, validation labels/reversals before2024; sealed holdout',
            'models':list(MODELS)}
    if reuse:
        prior=json.loads((reuse/'freeze.json').read_text())
        if any(prior.get(k)!=v for k,v in config.items()): raise ValueError('Reuse configuration mismatch')
        if (reuse/'manifest.json').exists(): verify(reuse,'models')
    rows=pd.read_parquet(features/'feature_rows.parquet')
    # Audit metadata never enters either fitted pipeline or feature table.
    audit_rows=pd.read_parquet(features/'checkpoint_audit.parquet')
    out.mkdir(parents=True)
    b.write_json(out/'freeze.json',{**config,'years':list(years),'phases':list(phases),'pilot':pilot,
                                  'frozen_utc':datetime.now(timezone.utc).isoformat()})
    reports=[]; predictions=[]; intervals=[]; funnel=[]
    for year in years:
        t_all,v_all=b.fold_rows(rows,year)
        for phase in phases:
            t=t_all if phase=='POOLED' else t_all[t_all.pure_phase==phase]
            v=v_all if phase=='POOLED' else v_all[v_all.pure_phase==phase]
            tr=t[t.label.notna()].copy(); va=v[v.label.notna()].copy()
            counts={f'{part}_{k}':int((frame.label==k).sum()) for part,frame in (('train',tr),('validation',va)) for k in (0,1)}
            supported=len(tr)>=100 and len(va)>=50 and all(n>=10 for n in counts.values())
            base={'year':year,'phase':phase,'train_rows':len(tr),'validation_rows':len(va),**counts,'estimable':bool(supported)}
            funnel.append({**base,'train_checkpoint_rows':len(t),'validation_checkpoint_rows':len(v),
                           'train_unknown':len(t)-len(tr),'validation_unknown':len(v)-len(va),
                           'validation_label_coverage':len(va)/len(v) if len(v) else None,
                           'validation_no_arm_rows':int((va.arm_row_count==0).sum())})
            if not supported:
                reports.append({**base,'reason':'minimum_100_train_50_validation_10_per_class_not_met'});continue
            ytr=tr.label.astype(int).to_numpy(); yva=va.label.astype(int).to_numpy()
            for name in MODELS:
                cell=out/f'{year}_{phase}_{name}'
                old=reuse/cell.name if reuse else None
                if old and (old/'manifest.json').exists():
                    cm=verify(old,'cell')
                    if cm['freeze_sha256']!=b.digest(reuse/'freeze.json'): raise ValueError('Cached cell freeze mismatch')
                    shutil.copytree(old,cell)
                    pp=pd.read_parquet(cell/'predictions.parquet')
                    for fs in (BASE,UPDATED):
                        part=pp[pp.feature_set==fs].sort_values('nct_id'); expected=va.sort_values('nct_id')
                        if list(part.nct_id)!=list(expected.nct_id) or not np.array_equal(part.label,expected.label):
                            raise ValueError('Cached validation identity/label mismatch')
                    info=json.loads((cell/'report.json').read_text())
                    finish(cell,{'kind':'cell','freeze_sha256':b.digest(out/'freeze.json'),'reused_manifest_sha256':b.digest(old/'manifest.json'),'reused_from':str(old)})
                else:
                    cell.mkdir(); start=time.monotonic(); pieces=[]; mm=[]
                    for fs in (BASE,UPDATED):
                        model=make_model(name,fs==UPDATED)
                        with threadpool_limits(limits=2):
                            model.fit(tr,ytr); p=model.predict_proba(va)[:,1]
                        joblib.dump(model,cell/(fs.replace('+','_')+'.joblib'),compress=3)
                        mm.append({**base,'model':name,'feature_set':fs,**b.score(yva,p),'calibration':b.calibration(yva,p)})
                        pieces.append(pd.DataFrame({'nct_id':va.nct_id.to_numpy(),'first_public_date':va.first_public_date.to_numpy(),
                            'year':year,'phase':phase,'trial_phase':va.pure_phase.to_numpy(),'sponsor_key':va.sponsor_key.to_numpy(),
                            'sponsor_missing':va.sponsor_missing.to_numpy(),'arm_rows_missing':va.arm_rows_missing.to_numpy(),
                            'criteria_missing':va.op_criteria_missing.to_numpy(),'label':yva,'probability':p,'model':name,'feature_set':fs}))
                    pp=pd.concat(pieces,ignore_index=True)
                    pp.to_parquet(cell/'predictions.parquet',index=False)
                    info={'metrics':mm,'seconds':time.monotonic()-start}
                    b.write_json(cell/'report.json',info)
                    finish(cell,{'kind':'cell','freeze_sha256':b.digest(out/'freeze.json')})
                reports.extend(info['metrics']);predictions.append(pp)
                intervals.extend({'year':year,'phase':phase,'model':name,**r} for r in paired(pp))
                print(json.dumps({'completed_cell':cell.name,'original_fit_seconds':info['seconds'],'reused':bool(old and old.exists())}),flush=True)
                b.write_json(out/'progress.json',{'completed_cells':[p.name for p in sorted(out.iterdir()) if p.is_dir()], 'elapsed_seconds':time.monotonic()-started})
    predictions=pd.concat(predictions,ignore_index=True) if predictions else pd.DataFrame()
    if len(predictions):
        predictions=predictions.merge(audit_rows[['nct_id',*AUDIT]],on='nct_id',how='left',validate='many_to_one')
    predictions.to_parquet(out/'validation_predictions.parquet',index=False)
    b.write_json(out/'metrics.json',reports);b.write_json(out/'paired_intervals.json',intervals);b.write_json(out/'coverage.json',funnel)
    pd.DataFrame([{k:v for k,v in item.items() if k!='calibration'} for item in reports]).to_csv(out/'experiment_table.csv',index=False)
    subgroups=[];aggregate=[];aggregate_intervals=[]
    if len(predictions):
        for cols in (('year','phase','trial_phase','model','feature_set'),('year','phase','sponsor_missing','model','feature_set'),('year','phase','arm_rows_missing','model','feature_set'),('year','phase','criteria_missing','model','feature_set'),*(('year','phase',c,'model','feature_set') for c in AUDIT)):
            for keys,group in predictions.groupby(list(cols),dropna=False):
                rec=dict(zip(cols,keys));rec.update(n=len(group),completed=int(group.label.sum()),stopped=int((group.label==0).sum()))
                rec.update(b.score(group.label.to_numpy(),group.probability.to_numpy()) if group.label.nunique()==2 else {'reason':'single_class'})
                subgroups.append(rec)
        for (phase,name),group in predictions.groupby(['phase','model']):
            for fs,part in group.groupby('feature_set'):
                if part.nct_id.duplicated().any(): raise ValueError('Duplicate validation trial across years')
                y=part.label.to_numpy();p=part.probability.to_numpy()
                aggregate.append({'phase':phase,'model':name,'feature_set':fs,'n':len(part),'completed':int(y.sum()),'stopped':int((y==0).sum()),**b.score(y,p),'calibration':b.calibration(y,p)})
            aggregate_intervals.extend({'phase':phase,'model':name,**r} for r in paired(group))
    b.write_json(out/'subgroups.json',subgroups);b.write_json(out/'aggregate_metrics.json',aggregate)
    b.write_json(out/'aggregate_paired_intervals.json',aggregate_intervals)
    return finish(out,{'kind':'models','authenticated':authenticated,'feature_manifest_sha256':feature_hash,
                       'seconds':time.monotonic()-started,'additional_spend_usd':0,'years':list(years),'phases':list(phases),
                       'status':'development_only_pending_independent_evaluation','metrics_rows':len(reports)})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='stage',required=True)
    f=sub.add_parser('features');f.add_argument('--out',type=Path,required=True)
    m=sub.add_parser('models');m.add_argument('--features',type=Path,required=True);m.add_argument('--out',type=Path,required=True)
    m.add_argument('--pilot',action='store_true');m.add_argument('--reuse',type=Path)
    args=parser.parse_args()
    result=build_features(args.out) if args.stage=='features' else evaluate(args.out,args.features,args.pilot,args.reuse)
    print(json.dumps({k:v for k,v in result.items() if k not in ('output_sha256','authenticated','policy','coverage')},default=str),flush=True)


if __name__=='__main__': main()
