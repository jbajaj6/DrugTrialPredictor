"""Frozen B38 broad-cohort completion/dated-finance development experiment.

Reuses authenticated accepted history; never creates history or reads source
outcomes. B38 caches have their own identity, distinct from every B33 stage.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

for _key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[_key] = '2'

from . import completion_sponsor_b33 as b
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

ROOT = b.ROOT
PROCESSED = b.PROCESSED
HISTORY = PROCESSED / 'b33_full_features_2026-11-27_v1'
OLD_MODELS = PROCESSED / 'b33_full_models_2026-11-27_v1'
FINANCE = PROCESSED / 'b36_finance_four_issuers_2026-11-27_v1'
KEYS = ['nct_id','first_public_nct_version','first_public_date']
CONCEPTS = ('CashAndCashEquivalentsAtCarryingValue','Assets','Liabilities','ResearchAndDevelopmentExpense','NetCashProvidedByUsedInOperatingActivities','Revenues','RevenueFromContractWithCustomerExcludingAssessedTax')
COVERAGE = ('finance_mapped',) + tuple('finance_observed_'+c for c in CONCEPTS)
VALUES = tuple('finance_signedlog1p_'+c for c in CONCEPTS) + ('finance_cash_assets','finance_rd_assets')
GROUPS = {'design': b.DESIGN, 'design+sponsor': b.DESIGN+b.SPONSOR,
          'design+sponsor+financecoverage': b.DESIGN+b.SPONSOR+COVERAGE,
          'design+sponsor+financevalues': b.DESIGN+b.SPONSOR+COVERAGE+VALUES}
CELLS = [('prevalence','design'),('phase_rate','design'),('random_forest','design+sponsor')] + [('hist_gradient_boosting',g) for g in GROUPS]
PINS = {
    ROOT/'src/phase_by_phase/completion_sponsor_b33.py':'4876ef4bde879cbfcb735bf42ff58634990c14925f0526c3cd1f5a0fd21e94ed',
    ROOT/'src/phase_by_phase/sec_finance_b36.py':'fa4740438b5ffbc94f247851fae2c51ad0c29b12770f71a3857502ccdb99a98c',
    HISTORY/'manifest.json':'d904fe7a2388b47e91eaf78e760a3ec98723fee6f1dfd054e787f2a39f130dd4',
    OLD_MODELS/'manifest.json':'d187100c14530d0c0135aa223ccf4f0d12d170853ef22d648bd64e8b88c42624',
    FINANCE/'manifest.json':'7cf45e9ec86e18dd94cd5cfc3d73e20a1d4f3c6bc314e39d4e902b8d646b2fb7',
    ROOT/'harness/B33_INDEPENDENT_EVALUATION.md':'3bf753e1b2f34edaea737295d4c8f64841e1c45983e23a1c3715d8f4253eb90d',
    ROOT/'harness/B36_INDEPENDENT_EVALUATION.md':'493f680817c3cffc1ca4298c9bffbe6e6dd348b9f4ccb6fcee38c9cbf0a73cad',
}
POLICY = {**b.POLICY, 'experiment':'B38_broad_completion_dated_finance_development_adaptive',
          'cohort':'all_112938_B15_first_public_drug_targets_no_phase_or_arm_filter',
          'finance':'accepted_B36_exact_keys_filing_strict_before_checkpoint; four_direct_name_candidates',
          'finance_values':'signedlog1p_seven_USD_concepts; observed_cash_or_annual_RD_over_positive_assets',
          'comparison':'financevalues_minus_financecoverage; broad_vs_B33_only_exact_pure_validation',
          'uncertainty':'200_sponsor_cluster_pointwise_paired_development_not_multiplicity_adjusted',
          'max_seconds':3600, 'reserve_percent':7, 'additional_spend':0}


def checked(path: Path, expected: str) -> str:
    actual = b.digest(path)
    if actual != expected:
        raise ValueError(f'Pinned hash mismatch: {path}')
    return actual


def authenticate() -> dict:
    hashes = {str(p):checked(p,h) for p,h in PINS.items()}
    inherited,_ = b.authenticate_inputs()  # hashes original core; no core row query
    for directory, selected in ((HISTORY,None),(FINANCE,None),(OLD_MODELS,['validation_predictions.parquet','freeze.json'])):
        manifest = json.loads((directory/'manifest.json').read_text())
        for name in selected or manifest['output_sha256']:
            hashes[str(directory/name)] = checked(directory/name,manifest['output_sha256'][name])
    fm = json.loads((HISTORY/'manifest.json').read_text())
    om = json.loads((OLD_MODELS/'manifest.json').read_text())
    if fm['authenticated'] != inherited or fm['code_sha256'] != PINS[ROOT/'src/phase_by_phase/completion_sponsor_b33.py'] or om['feature_manifest_sha256'] != PINS[HISTORY/'manifest.json']:
        raise ValueError('Accepted history/model lineage mismatch')
    for name in ('B33','B36'):
        if 'PASS_REAL_DATA_CHECKS' not in (ROOT/f'harness/{name}_INDEPENDENT_EVALUATION.md').read_text():
            raise ValueError('Independent PASS evidence absent')
    return {'inherited':inherited,'sha256':hashes}


def exact_join(left: pd.DataFrame, right: pd.DataFrame) -> pd.DataFrame:
    left,right = left.copy(),right.copy()
    for frame in (left,right):
        if frame.nct_id.duplicated().any() or frame[KEYS].isna().any().any():
            raise ValueError('Duplicate/missing exact target key')
        frame['first_public_date'] = pd.to_datetime(frame.first_public_date,errors='raise')
    joined = left.merge(right,on=KEYS,how='left',validate='one_to_one',indicator=True)
    if not joined._merge.eq('both').all():
        raise ValueError('Missing/mismatched exact target key')
    return joined.drop(columns='_merge')


def phase_category(rows: pd.DataFrame) -> pd.Series:
    """Support/rate grouping only; original phase_membership remains a feature."""
    missing = rows.phase_membership.isna() | rows.phase_membership.astype(str).str.strip().isin(['','[]']) | rows.phase_rows_missing.astype(bool)
    return rows.pure_phase.where(rows.pure_phase.isin(b.PHASES),'MIXED_OTHER').mask(missing,'MISSING_PHASE')


def attach_finance(rows: pd.DataFrame, wide: pd.DataFrame, long: pd.DataFrame) -> pd.DataFrame:
    if len(wide)!=len(rows) or set(wide.nct_id)!=set(rows.nct_id):
        raise ValueError('Finance target population mismatch')
    rows = exact_join(rows,wide.rename(columns={'sponsor_key':'finance_sponsor_key'}))
    if not rows.sponsor_key.fillna('').eq(rows.finance_sponsor_key.fillna('')).all():
        raise ValueError('Finance sponsor identity mismatch')
    rows['finance_mapped'] = rows.mapping_state.eq('direct_name_candidate').astype('int8')
    if long.duplicated(['nct_id','concept']).any() or not set(long.concept).issubset(CONCEPTS):
        raise ValueError('Duplicate/unknown finance long key')
    mapped = rows[rows.finance_mapped.eq(1)]
    if len(long)!=len(mapped)*len(CONCEPTS) or set(long.nct_id)!=set(mapped.nct_id):
        raise ValueError('Finance long coverage mismatch')
    for concept in CONCEPTS:
        observed = rows[concept+'_state'].eq('observed')
        if not observed.eq(rows[concept].notna()).all():
            raise ValueError('Financial missing state/value disagreement')
        rows['finance_observed_'+concept] = observed.astype('int8')
        vals = rows[concept].astype(float)
        rows['finance_signedlog1p_'+concept] = np.sign(vals)*np.log1p(np.abs(vals))
        part = long[long.concept.eq(concept)]
        check = mapped[['nct_id','first_public_date',concept,concept+'_state']].merge(part,on='nct_id',validate='one_to_one')
        if not check[concept+'_state'].eq(check.state).all() or not np.allclose(check[concept].astype(float),check.value.astype(float),equal_nan=True):
            raise ValueError('Wide/long finance disagreement')
        if not pd.to_datetime(check.checkpoint).eq(pd.to_datetime(check.first_public_date)).all():
            raise ValueError('Finance long checkpoint mismatch')
        obs = check[check.state.eq('observed')]
        if len(obs) and not ((pd.to_datetime(obs.filed)<pd.to_datetime(obs.first_public_date)) & (pd.to_datetime(obs['end'])<=pd.to_datetime(obs.filed)) & obs.unit.eq('USD') & obs.form.isin(['10-K','10-K/A','10-Q','10-Q/A']) & obs.accn.notna()).all():
            raise ValueError('Financial availability/unit/form violation')
        if concept in CONCEPTS[3:]:
            if len(obs) and not (obs.form.isin(['10-K','10-K/A']) & obs.duration_days.between(300,400)).all():
                raise ValueError('Annual finance period violation')
        elif len(obs) and obs['start'].notna().any():
            raise ValueError('Instant finance has duration')
    assets = rows.Assets.where(rows.Assets>0)
    rows['finance_cash_assets'] = rows.CashAndCashEquivalentsAtCarryingValue/assets
    rows['finance_rd_assets'] = rows.ResearchAndDevelopmentExpense/assets
    return rows


def fresh(path: Path) -> None:
    if path.resolve().parent != PROCESSED.resolve() or not path.name.startswith('b38'):
        raise ValueError('Require fresh local ignored b38* output')
    path.mkdir(exist_ok=False)


def finish(path: Path, kind: str, **metadata) -> dict:
    value = {'kind':kind,'policy':POLICY,'code_sha256':b.digest(Path(__file__)),**metadata,
             'output_sha256':{str(p.relative_to(path)):b.digest(p) for p in sorted(path.rglob('*')) if p.is_file() and p!=path/'manifest.json'}}
    b.write_json(path/'manifest.json',value)
    return value


def verify(path: Path, kind: str) -> dict:
    m = json.loads((path/'manifest.json').read_text())
    if m['kind']!=kind or m['policy']!=POLICY or m['code_sha256']!=b.digest(Path(__file__)):
        raise ValueError('B38 cache experiment/code mismatch')
    for n,h in m['output_sha256'].items(): checked(path/n,h)
    return m


def build_features(out: Path) -> dict:
    started=time.monotonic(); auth=authenticate()
    rows=pd.read_parquet(b.B15/'development_rows.parquet',columns=list(b.LABEL_COLUMNS+b.DESIGN))
    if len(rows)!=112938 or rows.nct_id.duplicated().any() or not pd.to_datetime(rows.first_public_date).between('2005-01-01','2019-12-31').all():
        raise ValueError('B15 broad population/date mismatch')
    identities=pd.read_parquet(b.B12/'first_public_design_summary.parquet',columns=list(b.IDENTITY_COLUMNS))
    identities=identities[pd.to_datetime(identities.first_public_date)<'2020-01-01'].copy()
    identities['sponsor_key']=identities.lead_sponsor_name.map(b.sponsor_key)
    # Authenticate inherited events and prove no own event precedes first public.
    with b.connect() as con:
        con.register('identity_input',identities)
        con.execute('CREATE TABLE identities AS SELECT * FROM identity_input')
        con.execute(f'CREATE VIEW sponsor_cumulative AS SELECT * FROM read_parquet({b.quote(HISTORY/"sponsor_cumulative.parquet")})')
        bad=con.execute(f'''SELECT count(*) FROM read_parquet({b.quote(HISTORY/'events.parquet')}) e JOIN identities i USING(nct_id)
            WHERE e.post_date<i.first_public_date OR e.first_public_date IS DISTINCT FROM i.first_public_date OR e.post_date>=DATE '2020-01-01' ''').fetchone()[0]
        if bad: raise ValueError('Inherited history violates self-exclusion/window')
        rows=b.attach_sponsors(con,rows)
    rows['phase_category']=phase_category(rows)
    for flag in b.FLAGS: rows[flag]=rows[flag].astype('int8')
    wide=pd.read_parquet(FINANCE/'financial_features.parquet')
    long=pd.read_parquet(FINANCE/'financial_facts.parquet')
    rows=attach_finance(rows,wide,long)
    # Prove unchanged accepted pure-phase history on all previously accepted IDs.
    old=pd.read_parquet(HISTORY/'feature_rows.parquet',columns=KEYS+list(b.SPONSOR))
    overlap=rows[rows.nct_id.isin(old.nct_id)][KEYS+list(b.SPONSOR)]
    pd.testing.assert_frame_equal(overlap.sort_values('nct_id').reset_index(drop=True),old.sort_values('nct_id').reset_index(drop=True),check_dtype=False)
    counts={'inherited_targets':len(rows),'excluded':0,'no_arm_rows':int(rows.arm_rows_missing.sum()),'missing_sponsor':int(rows.sponsor_missing.sum()),'empty_sponsor_history':int(rows.sponsor_history_empty.sum()),'phase_support':rows.phase_category.value_counts().to_dict(),'finance_mapped':int(rows.finance_mapped.sum()),'finance_observed':{c:int(rows['finance_observed_'+c].sum()) for c in CONCEPTS},'unknown_validation_semantics':'preserved; fold availability calculated at model stage'}
    fresh(out); rows.to_parquet(out/'feature_rows.parquet',index=False)
    rows[KEYS].to_parquet(out/'input_keys.parquet',index=False)
    b.write_json(out/'counts.json',counts);b.write_json(out/'authenticated_inputs.json',auth)
    return finish(out,'B38_features',authenticated=auth,counts=counts,feature_groups=GROUPS,seconds=time.monotonic()-started)


def make_model(name: str, group: str) -> Pipeline:
    if group not in GROUPS: raise ValueError(group)
    if name=='random_forest' and group!='design+sponsor': raise ValueError('RF financial ladder out of scope')
    model=b.make_model(name,group!='design')
    numeric=[c for c in GROUPS[group] if c not in b.CAT]
    model.set_params(preprocess=ColumnTransformer([
        ('numeric',Pipeline([('impute',SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True)),('scale',StandardScaler())]),numeric),
        ('categorical',Pipeline([('impute',SimpleImputer(strategy='constant',fill_value='__MISSING__',keep_empty_features=True)),('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))]),list(b.CAT))],remainder='drop',sparse_threshold=0))
    return model


def support(tr: pd.DataFrame, va: pd.DataFrame) -> bool:
    return len(tr)>=100 and len(va)>=50 and all(int((f.label==c).sum())>=10 for f in (tr,va) for c in (0,1))


def metrics(frame: pd.DataFrame) -> dict:
    y,p=frame.label.to_numpy(),frame.probability.to_numpy()
    base={'n':len(frame),'completed':int((y==1).sum()),'stopped':int((y==0).sum())}
    return {**base,**b.score(y,p),'calibration':b.calibration(y,p)} if len(np.unique(y))==2 else {**base,'reason':'not_estimable_missing_actual_classes'}


def paired(a: pd.DataFrame, c: pd.DataFrame) -> list[dict]:
    a=a.sort_values('nct_id');c=c.sort_values('nct_id')
    if a.nct_id.duplicated().any() or c.nct_id.duplicated().any() or list(a.nct_id)!=list(c.nct_id) or not np.array_equal(a.label,c.label):
        raise ValueError('Unmatched paired NCT/labels')
    if a.label.nunique()!=2: return [{'reason':'not_estimable_missing_actual_classes'}]
    frame=pd.concat([a.assign(feature_set='design'),c.assign(feature_set='design+sponsor')])
    return [{('delta_comparison_minus_reference' if k=='delta_sponsor_minus_design' else k):v for k,v in item.items()} for item in b.paired_intervals(frame,200)]


def monitor_usage(out: Path) -> dict:
    """Use existing read-only quota helper, fail closed; no paid API access."""
    sys.path.insert(0,str(ROOT/'harness'))
    import supervisor
    usage=supervisor.read_weekly_usage()
    supervisor.check_reserve(usage,reserve_percent=7,projected_percent=1,margin_percent=1)
    if usage['used_percent']>=90:
        raise RuntimeError('Conservative mode at <=10% remaining: fixed real-data fits paused')
    with (out/'usage.jsonl').open('a') as f: f.write(json.dumps(usage)+'\n')
    return usage


def run_fit_worker(tr: pd.DataFrame,va: pd.DataFrame,name: str,group: str,cell: Path,out: Path,started: float) -> None:
    """Parent enforces wall limit and live quota; worker is cancellable."""
    tr[list(GROUPS[group])+['label']].to_parquet(cell/'training_features.parquet',index=False)
    va[list(GROUPS[group])].to_parquet(cell/'validation_features.parquet',index=False)
    command=[sys.executable,'-m','phase_by_phase.broad_completion_finance_b38','fit-worker','--cell',str(cell),'--model',name,'--group',group]
    with (cell/'fit.log').open('w') as log:
        proc=subprocess.Popen(command,stdout=log,stderr=log)
        try:
            while True:
                remaining=3600-(time.monotonic()-started)
                if remaining<=0: raise TimeoutError('B38 3600sec cap during fit')
                try:
                    status=proc.wait(timeout=min(30,remaining))
                except subprocess.TimeoutExpired:
                    monitor_usage(out)
                    continue
                if status: raise RuntimeError(f'Fit worker exit {status}: {cell / "fit.log"}')
                monitor_usage(out)
                break
        except BaseException:
            proc.terminate()
            try: proc.wait(timeout=5)
            except subprocess.TimeoutExpired: proc.kill();proc.wait()
            raise


def fit_worker(cell: Path,name: str,group: str) -> None:
    train=pd.read_parquet(cell/'training_features.parquet')
    valid=pd.read_parquet(cell/'validation_features.parquet')
    model=make_model(name,group)
    with threadpool_limits(limits=2):
        model.fit(train,train.label.astype(int))
        probability=model.predict_proba(valid)[:,1]
    joblib.dump(model,cell/'model.joblib',compress=3)
    np.save(cell/'probabilities.npy',probability)


def evaluate(features: Path,out: Path,years: tuple[int,...],reuse: Path|None=None) -> dict:
    started=time.monotonic();auth=authenticate();fm=verify(features,'B38_features')
    if fm['authenticated']!=auth: raise ValueError('Feature lineage mismatch')
    if years not in ((2016,),b.YEARS): raise ValueError('Fixed 2016 pilot or all four years only')
    feature_hash=b.digest(features/'manifest.json')
    if reuse:
        oldfreeze=json.loads((reuse/'freeze.json').read_text())
        if oldfreeze['code_sha256']!=b.digest(Path(__file__)) or oldfreeze['feature_manifest_sha256']!=feature_hash or oldfreeze['policy']!=POLICY:
            raise ValueError('Resume freeze mismatch')
    rows=pd.read_parquet(features/'feature_rows.parquet');fresh(out)
    freeze={'code_sha256':b.digest(Path(__file__)),'policy':POLICY,'feature_manifest_sha256':feature_hash,'feature_groups':GROUPS,'cells':CELLS,'years':years,'authenticated':auth,'prior_scores_seen':'B15/B33/B34; development-adaptive; broad training population changed','split':'B33 fold_rows, strict Jan1 training availability; pre2024 validation labels/reversals','versions':{'numpy':np.__version__,'pandas':pd.__version__}}
    b.write_json(out/'freeze.json',freeze)
    reports=[];predictions=[];funnel=[]
    for year in years:
        train,valid=b.fold_rows(rows,year)
        for part,frame in (('train',train),('validation',valid)):
            frame[KEYS+['label','completion_label_date','reversal_date','phase_category','sponsor_key']].to_parquet(out/f'{year}_{part}_keys.parquet',index=False)
        tr=train[train.label.notna()].copy();va=valid[valid.label.notna()].copy()
        funnel.append({'year':year,'train_checkpoints':len(train),'validation_checkpoints':len(valid),'train_known':len(tr),'train_unknown':int(train.label.isna().sum()),'validation_known':len(va),'validation_unknown':int(valid.label.isna().sum()),'train_completed':int((tr.label==1).sum()),'train_stopped':int((tr.label==0).sum()),'validation_completed':int((va.label==1).sum()),'validation_stopped':int((va.label==0).sum()),'validation_no_arm':int(valid.arm_rows_missing.sum()),'validation_finance_mapped':int(valid.finance_mapped.sum()),'estimable':support(tr,va)})
        b.write_json(out/'coverage.json',funnel)
        if not support(tr,va): continue
        for name,group in CELLS:
            if time.monotonic()-started>=3600: raise TimeoutError('B38 3600sec cap')
            cell=out/f'{year}_{name}_{group.replace("+","_")}'
            old=reuse/cell.name if reuse else None
            if old and (old/'manifest.json').exists():
                m=verify(old,'B38_cell')
                if m['freeze_sha256']!=b.digest(reuse/'freeze.json'): raise ValueError('Resume cell freeze mismatch')
                cached=pd.read_parquet(old/'predictions.parquet')
                expected=va.sort_values('nct_id');actual=cached.sort_values('nct_id')
                pd.testing.assert_frame_equal(expected[KEYS+['label']].reset_index(drop=True),actual[KEYS+['label']].reset_index(drop=True),check_dtype=False)
                if b.digest(old/'training_keys.parquet')!=m['training_keys_sha256']: raise ValueError('Resume training keys mismatch')
                pd.testing.assert_frame_equal(pd.read_parquet(old/'training_keys.parquet'),tr[KEYS+['label']].reset_index(drop=True))
                shutil.copytree(old,cell)
                info=json.loads((cell/'report.json').read_text());p=cached
                finish(cell,'B38_cell',freeze_sha256=b.digest(out/'freeze.json'),training_keys_sha256=b.digest(cell/'training_keys.parquet'),reused_from=str(old))
            else:
                monitor_usage(out)
                cell.mkdir();t=time.monotonic()
                tr[KEYS+['label']].reset_index(drop=True).to_parquet(cell/'training_keys.parquet',index=False)
                if name=='prevalence':
                    model={'rate':float(tr.label.mean())};probs=np.full(len(va),model['rate'])
                elif name=='phase_rate':
                    model={'rates':tr.groupby('phase_category').label.mean().to_dict(),'fallback':float(tr.label.mean())}
                    probs=va.phase_category.map(model['rates']).fillna(model['fallback']).to_numpy()
                else:
                    model=make_model(name,group)
                    run_fit_worker(tr,va,name,group,cell,out,started)
                    model=joblib.load(cell/'model.joblib')
                    probs=np.load(cell/'probabilities.npy')
                joblib.dump(model,cell/'model.joblib',compress=3)
                p=va[KEYS+['phase_category','sponsor_key','sponsor_missing','arm_rows_missing','finance_mapped','cik','label']].copy()
                p['year']=year;p['model']=name;p['feature_set']=group;p['probability']=probs
                p.to_parquet(cell/'predictions.parquet',index=False)
                info={'year':year,'model':name,'feature_set':group,'train_n':len(tr),'seconds':time.monotonic()-t,**metrics(p)}
                b.write_json(cell/'report.json',info)
                finish(cell,'B38_cell',freeze_sha256=b.digest(out/'freeze.json'),training_keys_sha256=b.digest(cell/'training_keys.parquet'))
            reports.append(info);predictions.append(p)
            b.write_json(out/'progress.json',{'completed':[str(p.name) for p in out.iterdir() if p.is_dir() and (p/'manifest.json').exists()],'seconds':time.monotonic()-started})
            print(json.dumps({'completed_cell':cell.name,'seconds':info['seconds']}),flush=True)
    p=pd.concat(predictions,ignore_index=True) if predictions else pd.DataFrame()
    p.to_parquet(out/'validation_predictions.parquet',index=False)
    b.write_json(out/'metrics.json',reports);b.write_json(out/'coverage.json',funnel)
    summarize(p,out,years)
    return finish(out,'B38_models',feature_manifest_sha256=feature_hash,authenticated=auth,seconds=time.monotonic()-started,status='completed_requested_cells_pending_independent_evaluation',years=years)


def summarize(p: pd.DataFrame,out: Path,years: tuple[int,...]) -> None:
    aggregate=[];subgroups=[];intervals=[];comparisons=[]
    if p.empty: return
    for (name,group),f in p.groupby(['model','feature_set']):
        if f.nct_id.duplicated().any(): raise ValueError('Duplicate validation NCT')
        aggregate.append({'model':name,'feature_set':group,**metrics(f)})
    for scope,frame in [('aggregate',p)]+[(str(y),p[p.year.eq(y)]) for y in years]:
        for column in ('phase_category','sponsor_missing','arm_rows_missing','finance_mapped','cik'):
            for (name,group,value),f in frame.groupby(['model','feature_set',column],dropna=False):
                subgroups.append({'scope':scope,'model':name,'feature_set':group,'subgroup':column,'value':str(value),**metrics(f),'uncertainty':'point_estimates_only_no_four_issuer_cluster_inference' if column in ('cik','finance_mapped') else 'descriptive'})
        h=frame[frame.model.eq('hist_gradient_boosting')]
        for ref,cmp in (('design','design+sponsor'),('design+sponsor','design+sponsor+financecoverage'),('design+sponsor+financecoverage','design+sponsor+financevalues')):
            intervals.extend({'scope':scope,'model':'hist_gradient_boosting','reference':ref,'comparison':cmp,**i} for i in paired(h[h.feature_set.eq(ref)],h[h.feature_set.eq(cmp)]))
    old=pd.read_parquet(OLD_MODELS/'validation_predictions.parquet')
    old=old[old.phase.eq('POOLED') & old.feature_set.eq('design+sponsor') & old.model.isin(['random_forest','hist_gradient_boosting']) & old.year.isin(years)]
    for name in ('random_forest','hist_gradient_boosting'):
        a=old[old.model.eq(name)];c=p[p.model.eq(name)&p.feature_set.eq('design+sponsor')&p.phase_category.isin(b.PHASES)]
        if set(a.nct_id)!=set(c.nct_id): raise ValueError('B33 pure validation set mismatch')
        comparisons.append({'model':name,'training_cohort_changed':True,'reference':'accepted_B33_pure_trained','comparison':'B38_broad_trained','reference_metrics':metrics(a),'comparison_metrics':metrics(c),'pointwise_intervals':paired(a,c)})
    b.write_json(out/'aggregate_metrics.json',aggregate);b.write_json(out/'subgroups.json',subgroups)
    b.write_json(out/'paired_intervals.json',intervals);b.write_json(out/'matched_B33_comparison.json',comparisons)


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='stage',required=True)
    f=sub.add_parser('features');f.add_argument('--out',type=Path,required=True)
    m=sub.add_parser('models');m.add_argument('--features',type=Path,required=True);m.add_argument('--out',type=Path,required=True);m.add_argument('--years',default='2016');m.add_argument('--reuse',type=Path)
    w=sub.add_parser('fit-worker',help=argparse.SUPPRESS);w.add_argument('--cell',type=Path,required=True);w.add_argument('--model',required=True);w.add_argument('--group',required=True)
    args=parser.parse_args()
    if args.stage=='fit-worker':
        fit_worker(args.cell,args.model,args.group);return
    result=build_features(args.out) if args.stage=='features' else evaluate(args.features,args.out,tuple(map(int,args.years.split(','))),args.reuse)
    print(json.dumps({k:v for k,v in result.items() if k not in ('output_sha256','authenticated','policy')},default=str),flush=True)

if __name__=='__main__': main()
