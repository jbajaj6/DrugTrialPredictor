"""Frozen B34 registry-name continuation baseline, exclusively pre-2020 inputs.

Names are unverified recorded strings. A negative is non-observation within this
cohort and horizon, never discontinuation. Source authentication precedes rows.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import time

for _key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
             'VECLIB_MAXIMUM_THREADS'):
    os.environ[_key] = '2'

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[2]
B26 = ROOT / 'data/processed/b26_full_2026-11-27_v2'
B12 = ROOT / 'data/processed/anamnesis_first_public_design_full_b12_guidefix_2026-11-25'
B26_SHA = '981a3820c29c0af99ee70437ab256c89e0898dc18c1c421773dd1f485956ff97'
B12_SHA = 'd5372be530387be471b5a70704ee68c0b7926b987ac12b28ec6bcb662ee17b68'
DESIGN_SHA = '8e5e716d9d8dbe0386ef541feb93af6a25a4e53bb14aad62ebd9adc80d3b0a7a'
USED_B26 = ('name_trials', 'trials', 'conditions')
FLAGS = ('has_unlinked', 'has_one_sided', 'has_control_role',
         'shared_experimental_control', 'possible_combination_or_conflict')
COUNTS = ('arm_row_count', 'experimental_arm_count', 'placebo_arm_count',
          'arm_missing_type_count', 'intervention_row_count', 'drug_intervention_count',
          'resolved_link_count', 'unresolved_link_count', 'intervention_alias_row_count')
INDICATORS = ('randomized', 'parallel', 'treatment', 'masked', 'industry', 'archive_left_truncated')
DESIGN = ('current_phase', 'index_year', 'index_trial_count', 'design_missing_fraction',
          *[f'design_{c}_{stat}' for c in COUNTS + INDICATORS for stat in ('mean', 'missing')],
          *[f'index_{c}' for c in FLAGS])
HISTORY = ('prior_trials', 'prior_phase1', 'prior_phase2', 'prior_phase3',
           'prior_sponsors', 'prior_conditions', 'elapsed_observed_days',
           'prior_sponsor_missing', 'prior_condition_missing')
SETTINGS = dict(seed=42, cutoff='2020-01-01', horizon_calendar_years=3,
                train_before='2012-01-01', train_maturity_before='2015-01-01',
                validation_start='2015-01-01', validation_end='2016-12-31',
                support_train=100, support_validation=50, support_each_class=10,
                bootstrap_draws=200, threads=2, memory='2GiB', spill=False,
                compute_seconds=3600, pilot_train=1000, pilot_validation=500)
BOUNDARY = ('Development-adaptive registry-name continuation surrogate; unverified names, '
            'incomplete observation and identity. Non-observation is not discontinuation. '
            'No clinical success, efficacy, verified drug generalization or scientific readiness claim.')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, sort_keys=True, default=str, allow_nan=False) + '\n')


def authenticate(b26=B26, b12=B12):
    """Only these frozen manifests/children are opened; never follow upstream/raw paths."""
    paths = {b26 / 'manifest.json': B26_SHA, b12 / 'manifest.json': B12_SHA}
    for p, h in paths.items():
        if sha(p) != h:
            raise ValueError(f'SHA-256 mismatch: {p}')
    manifest = json.loads((b26 / 'manifest.json').read_text())
    pins = {'name_trials': 'a2d4dcfa3ea1a4b7a754510cf8fc7ba740ee8284c7f3b8fee4268e67c22d8aa7',
            'trials': '4ebf9ed3fe5c497080ab6e510a584f20b55ed095d82c1e379b5fa7dbe1158be7'}
    for name in USED_B26:
        h = manifest['output_sha256'][name + '.parquet']
        if name in pins and h != pins[name]:
            raise ValueError('Frozen B26 child pin mismatch')
        paths[b26 / (name + '.parquet')] = h
    paths[b12 / 'first_public_design_summary.parquet'] = DESIGN_SHA
    for p, h in paths.items():
        if sha(p) != h:
            raise ValueError(f'SHA-256 mismatch: {p}')
    return {str(p.relative_to(ROOT)): h for p, h in paths.items()}


def connect():
    db = duckdb.connect()
    db.execute("SET memory_limit='2GiB'")
    db.execute('SET threads=2')
    db.execute("SET temp_directory=''")
    db.execute('SET preserve_insertion_order=false')
    return db


def load(db, b26=B26, b12=B12):
    inputs = authenticate(b26, b12)  # before even schema/row queries
    for name in USED_B26:
        db.execute(f'CREATE TABLE {name} AS SELECT * FROM read_parquet(?)', [str(b26 / (name + '.parquet'))])
    # Explicit projection: no enrollment, statuses, results, p or later versions.
    cols = ','.join(COUNTS)
    db.execute(f'''CREATE TABLE design_source AS SELECT nct_id, first_public_nct_version,
        first_public_date,lead_sponsor_name,{cols},archive_left_truncated,
        CASE WHEN allocation IS NOT NULL THEN CAST(allocation='RANDOMIZED' AS INT) END AS randomized,
        CASE WHEN intervention_model IS NOT NULL THEN CAST(intervention_model='PARALLEL' AS INT) END AS parallel,
        CASE WHEN primary_purpose IS NOT NULL THEN CAST(primary_purpose='TREATMENT' AS INT) END AS treatment,
        CASE WHEN masking IS NOT NULL THEN CAST(masking NOT IN ('NONE','OPEN_LABEL') AS INT) END AS masked,
        CASE WHEN lead_sponsor_class IS NOT NULL THEN CAST(lead_sponsor_class='INDUSTRY' AS INT) END AS industry
        FROM read_parquet(?) d SEMI JOIN trials t ON d.nct_id=t.nct_id
        AND d.first_public_nct_version=t.nct_version AND d.first_public_date=t.checkpoint_date''',
        [str(b12 / 'first_public_design_summary.parquet')])
    return inputs


def validate_sources(db):
    for table, keys in [('trials', 'nct_id'), ('name_trials', 'candidate_key,nct_id'),
                        ('design_source', 'nct_id')]:
        if db.execute(f'SELECT count(*) FROM (SELECT {keys} FROM {table} GROUP BY ALL HAVING count(*)>1)').fetchone()[0]:
            raise ValueError(f'Duplicate source key: {table}')
    if db.execute("""SELECT count(*) FROM trials WHERE checkpoint_date>=DATE '2020-01-01'
        OR pure_phase NOT IN ('PHASE1','PHASE2','PHASE3') OR pure_phase IS NULL""").fetchone()[0]:
        raise ValueError('Source outside eligible phase/date window')
    if db.execute('''SELECT count(*) FROM name_trials n LEFT JOIN trials t USING(nct_id,nct_version)
        WHERE t.nct_id IS NULL OR n.pure_phase IS DISTINCT FROM t.pure_phase
        OR n.checkpoint_date IS DISTINCT FROM t.checkpoint_date OR n.candidate_key IS NULL''').fetchone()[0]:
        raise ValueError('Name/trial source key or availability mismatch')
    if db.execute('''SELECT count(*) FROM conditions c LEFT JOIN trials t USING(nct_id,nct_version)
        WHERE t.nct_id IS NULL OR c.b26_exact_version_checkpoint IS DISTINCT FROM t.checkpoint_date''').fetchone()[0]:
        raise ValueError('Condition source availability mismatch')


def build(db):
    """Create separate connected history, index support, label/event and feature tables."""
    validate_sources(db)
    db.execute('''CREATE TABLE connected_history AS SELECT n.*,
        CAST(right(n.pure_phase,1) AS INT) AS phase, d.lead_sponsor_name,
        d.first_public_date AS exact_design_date,d.first_public_nct_version AS exact_design_version,
        d.nct_id IS NULL AS exact_design_missing
        FROM name_trials n LEFT JOIN design_source d ON n.nct_id=d.nct_id
        AND n.nct_version=d.first_public_nct_version AND n.checkpoint_date=d.first_public_date''')
    db.execute('''CREATE TABLE indices AS SELECT candidate_key,phase AS current_phase,
        candidate_key||'::P'||phase AS row_id,min(checkpoint_date) AS checkpoint_date
        FROM connected_history WHERE phase IN (1,2) GROUP BY 1,2''')
    db.execute('''CREATE TABLE index_support AS SELECT i.row_id,h.* FROM indices i JOIN connected_history h
        ON i.candidate_key=h.candidate_key AND i.current_phase=h.phase AND i.checkpoint_date=h.checkpoint_date''')
    # No arbitrary representative among tied index/event registrations.
    db.execute('''CREATE TABLE label_events AS SELECT i.row_id,h.nct_id,h.nct_version,h.phase,h.checkpoint_date AS event_date
        FROM indices i JOIN connected_history h ON i.candidate_key=h.candidate_key
        AND h.phase=i.current_phase+1 AND h.checkpoint_date>i.checkpoint_date
        AND h.checkpoint_date<=i.checkpoint_date+INTERVAL 3 YEAR''')
    db.execute('''CREATE TABLE already_higher AS SELECT i.row_id,h.nct_id,h.nct_version,h.phase,h.checkpoint_date
        FROM indices i JOIN connected_history h ON i.candidate_key=h.candidate_key
        AND h.phase>i.current_phase AND h.checkpoint_date<=i.checkpoint_date''')
    db.execute('''CREATE TABLE labels AS WITH base AS (
        SELECT i.*,CAST(checkpoint_date+INTERVAL 3 YEAR AS DATE) AS horizon_end,
        EXISTS(SELECT 1 FROM already_higher a WHERE a.row_id=i.row_id) AS already_higher_phase,
        (SELECT min(event_date) FROM label_events e WHERE e.row_id=i.row_id) AS first_event_date
        FROM indices i), eligible AS (SELECT *,
        checkpoint_date IS NULL AS missing_checkpoint,
        checkpoint_date<DATE '2005-01-01' AS before_window,
        horizon_end>=DATE '2020-01-01' AS censored FROM base)
        SELECT *,CASE WHEN missing_checkpoint THEN 'missing_checkpoint'
        WHEN before_window THEN 'before_window' WHEN already_higher_phase THEN 'already_higher_phase'
        WHEN censored THEN 'censored' ELSE 'eligible' END AS eligibility,
        CASE WHEN NOT missing_checkpoint AND NOT before_window AND NOT already_higher_phase AND NOT censored
             THEN CAST(first_event_date IS NOT NULL AS INT) END AS y FROM eligible''')
    db.execute('''CREATE TABLE history_lineage AS SELECT i.row_id,h.* FROM indices i JOIN connected_history h
        ON i.candidate_key=h.candidate_key AND h.checkpoint_date<i.checkpoint_date''')
    db.execute('''CREATE TABLE history_features AS SELECT i.row_id,
        count(h.nct_id) AS prior_trials,count(h.nct_id) FILTER(WHERE h.phase=1) AS prior_phase1,
        count(h.nct_id) FILTER(WHERE h.phase=2) AS prior_phase2,count(h.nct_id) FILTER(WHERE h.phase=3) AS prior_phase3,
        count(DISTINCT lower(trim(h.lead_sponsor_name))) AS prior_sponsors,
        coalesce(date_diff('day',min(h.checkpoint_date),i.checkpoint_date),0) AS elapsed_observed_days,
        count(h.nct_id) FILTER(WHERE h.lead_sponsor_name IS NULL) AS prior_sponsor_missing,
        max(h.checkpoint_date) AS latest_history_date
        FROM indices i LEFT JOIN history_lineage h USING(row_id) GROUP BY i.row_id,i.checkpoint_date''')
    db.execute('''CREATE TABLE history_conditions AS SELECT i.row_id,count(DISTINCT lower(trim(c.condition))) AS prior_conditions,
        count(DISTINCT h.nct_id) FILTER(WHERE c.condition IS NULL) AS prior_condition_missing
        FROM indices i LEFT JOIN history_lineage h USING(row_id)
        LEFT JOIN conditions c ON h.nct_id=c.nct_id AND h.nct_version=c.nct_version GROUP BY i.row_id''')
    agg = ','.join(f'avg(CAST(d.{c} AS DOUBLE)) AS design_{c}_mean,avg(CAST(d.{c} IS NULL AS DOUBLE)) AS design_{c}_missing'
                   for c in COUNTS + INDICATORS)
    flags = ','.join(f'avg(CAST(s.{c} AS DOUBLE)) AS index_{c}' for c in FLAGS)
    db.execute(f'''CREATE TABLE design_features AS SELECT s.row_id,count(*) AS index_trial_count,
        avg(CAST(d.nct_id IS NULL AS DOUBLE)) AS design_missing_fraction,{agg},{flags}
        FROM index_support s LEFT JOIN design_source d ON s.nct_id=d.nct_id
        AND s.nct_version=d.first_public_nct_version AND s.checkpoint_date=d.first_public_date GROUP BY s.row_id''')
    db.execute('''CREATE TABLE features AS SELECT i.row_id,i.current_phase,year(i.checkpoint_date) AS index_year,
        d.* EXCLUDE(row_id),h.* EXCLUDE(row_id,latest_history_date),c.* EXCLUDE(row_id)
        FROM indices i JOIN design_features d USING(row_id) JOIN history_features h USING(row_id)
        JOIN history_conditions c USING(row_id)''')
    if db.execute('''SELECT count(*) FROM history_features h JOIN indices i USING(row_id)
        WHERE latest_history_date>=checkpoint_date''').fetchone()[0]:
        raise ValueError('History timing violation')
    return db.execute('SELECT * FROM labels ORDER BY row_id').df(), db.execute('SELECT * FROM features ORDER BY row_id').df()


def components(history):
    """All-era bipartite grouping used ONLY for pessimistic exclusion sensitivity."""
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for key, nct in history[['candidate_key', 'nct_id']].itertuples(index=False, name=None):
        a, b = find('name:' + key), find('nct:' + nct)
        if a != b:
            parent[max(a, b)] = min(a, b)
    return {key[5:]: find(key) for key in list(parent) if key.startswith('name:')}


def split_rows(labels, support, component_map):
    frame = labels.copy()
    eligible = frame.eligibility.eq('eligible')
    dates = pd.to_datetime(frame.checkpoint_date)
    train = eligible & dates.lt('2012-01-01') & pd.to_datetime(frame.horizon_end).lt('2015-01-01')
    valid = eligible & dates.between('2015-01-01', '2016-12-31')
    frame['split'] = np.where(valid, 'validation', np.where(train, 'train',
        np.where(eligible & dates.between('2012-01-01', '2014-12-31'), 'embargo', 'excluded')))
    names = set(frame.loc[valid, 'candidate_key'])
    valid_ncts = set(support.loc[support.row_id.isin(frame.loc[valid, 'row_id']), 'nct_id'])
    shared_rows = set(support.loc[support.nct_id.isin(valid_ncts), 'row_id'])
    frame['purged_name'] = train & frame.candidate_key.isin(names)
    frame['purged_index_nct'] = train & frame.row_id.isin(shared_rows)
    bad_components = {component_map[k] for k in names}
    frame['purged_component'] = train & frame.candidate_key.map(component_map).isin(bad_components)
    frame['main_train'] = train & ~frame.purged_name & ~frame.purged_index_nct
    frame['component_train'] = frame.main_train & ~frame.purged_component
    return frame


def support_counts(train, valid):
    def summary(x):
        return dict(n=len(x), positive=int(x.y.sum()), negative=int(len(x) - x.y.sum()))
    a, b = summary(train), summary(valid)
    ok = a['n'] >= 100 and b['n'] >= 50 and min(a['positive'], a['negative'], b['positive'], b['negative']) >= 10
    return dict(train=a, validation=b, estimable=ok)


def metric_values(y, p):
    y, p = np.asarray(y, dtype=int), np.asarray(p, dtype=float)
    if not len(y):
        return dict(n=0, positive=0, auc=None, ap=None, brier=None, logloss=None)
    two = len(np.unique(y)) == 2
    return dict(n=len(y), positive=int(y.sum()), auc=float(roc_auc_score(y, p)) if two else None,
                ap=float(average_precision_score(y, p)) if two else None,
                brier=float(brier_score_loss(y, p)), logloss=float(log_loss(y, p, labels=[0, 1])))


def calibration(y, p):
    y, p = np.asarray(y, int), np.asarray(p, float)
    bins = np.minimum((p * 10).astype(int), 9)
    return [dict(bin=b, n=int((bins == b).sum()),
                 mean_prediction=float(p[bins == b].mean()) if (bins == b).any() else None,
                 observed_rate=float(y[bins == b].mean()) if (bins == b).any() else None) for b in range(10)]


def models():
    return {'logistic': make_pipeline(SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True),
                                     StandardScaler(), LogisticRegression(max_iter=2000, random_state=42)),
            'rf1000': make_pipeline(SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True),
                                    RandomForestClassifier(n_estimators=1000, min_samples_leaf=5, n_jobs=2, random_state=42)),
            'hgb200': make_pipeline(SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True),
                                    HistGradientBoostingClassifier(max_iter=200, learning_rate=.05, max_leaf_nodes=15,
                                        min_samples_leaf=20, l2_regularization=1, early_stopping=False, random_state=42))}


def fit_predictions(train, valid, model_factory=models):
    """Train-only fitting; explicit feature allowlists exclude identifiers and labels."""
    predictions = []
    base = valid[['row_id', 'candidate_key', 'current_phase', 'checkpoint_date', 'y']].copy()
    for name, p in [('prevalence', np.repeat(train.y.mean(), len(valid))),
                    ('phase_rate', valid.current_phase.map(train.groupby('current_phase').y.mean()).fillna(train.y.mean()).to_numpy())]:
        out = base.copy(); out['model'] = name; out['feature_group'] = 'baseline'; out['probability'] = p
        predictions.append(out)
    for group, columns in [('design', DESIGN), ('design_history', DESIGN + HISTORY)]:
        for name, model in model_factory().items():
            with threadpool_limits(limits=2):
                model.fit(train[list(columns)].astype(float), train.y.astype(int))
                p = model.predict_proba(valid[list(columns)].astype(float))[:, 1]
            out = base.copy(); out['model'] = name; out['feature_group'] = group; out['probability'] = p
            predictions.append(out)
    return pd.concat(predictions, ignore_index=True)


def score_supported(support, cohort, phase):
    if support is None:
        return True
    counts = next(s for s in support if s['cohort'] == cohort)
    return counts['estimable'] if not phase else counts['per_transition'][str(phase)]['estimable']


def paired_comparisons(predictions, support=None):
    output = []
    for (cohort, model), frame in predictions.groupby(['cohort', 'model']):
        if model in ('prevalence', 'phase_rate'):
            continue
        for phase in (0, 1, 2):
            if not score_supported(support, cohort, phase):
                continue
            f = frame if phase == 0 else frame[frame.current_phase.eq(phase)]
            left = f[f.feature_group.eq('design')]
            right = f[f.feature_group.eq('design_history')]
            if left.empty:
                continue
            pair = left.merge(right, on=['row_id', 'candidate_key', 'y'], suffixes=('_design', '_history'), validate='one_to_one')
            if len(pair) != len(left) or len(pair) != len(right):
                raise ValueError('Unmatched paired predictions')
            y = pair.y.to_numpy(int); a = pair.probability_design.to_numpy(); b = pair.probability_history.to_numpy()
            names = sorted(pair.candidate_key.unique()); blocks = [np.flatnonzero(pair.candidate_key.eq(n)) for n in names]
            rng = np.random.default_rng(42); draws = {k: [] for k in ('auc', 'ap', 'brier', 'logloss')}
            ma, mb = metric_values(y, a), metric_values(y, b)
            for _ in range(200):
                idx = np.concatenate([blocks[j] for j in rng.integers(0, len(blocks), len(blocks))])
                da, db = metric_values(y[idx], a[idx]), metric_values(y[idx], b[idx])
                for k in draws:
                    if da[k] is not None and db[k] is not None:
                        draws[k].append(db[k] - da[k])
            for k in draws:
                output.append(dict(cohort=cohort, model=model, phase=phase or 'pooled', metric=k,
                    n=len(pair), name_clusters=len(names), delta=mb[k]-ma[k] if ma[k] is not None else None,
                    bootstrap_valid_draws=len(draws[k]), lower=float(np.quantile(draws[k], .025)) if draws[k] else None,
                    upper=float(np.quantile(draws[k], .975)) if draws[k] else None))
    return output


def evaluate(predictions, support=None):
    metrics, bins = [], []
    for keys, frame in predictions.groupby(['cohort', 'model', 'feature_group']):
        for phase in (0, 1, 2):
            f = frame if not phase else frame[frame.current_phase.eq(phase)]
            meta = dict(zip(('cohort', 'model', 'feature_group'), keys), phase=phase or 'pooled')
            estimable = score_supported(support, keys[0], phase)
            values = metric_values(f.y, f.probability) if estimable else dict(n=len(f), positive=int(f.y.sum()), auc=None, ap=None, brier=None, logloss=None)
            metrics.append(dict(meta, estimable=estimable, **values))
            if len(f) and estimable:
                bins.extend(dict(meta, **b) for b in calibration(f.y, f.probability))
    return metrics, bins


def run(out, *, pilot=False):
    started = time.monotonic()
    out = Path(out).resolve()
    out.relative_to(ROOT / 'data/processed')
    if not out.name.startswith('b34_'):
        raise ValueError('Only fresh ignored B34 output directories permitted')
    out.mkdir(exist_ok=False)
    db = connect()
    inputs = load(db)
    dump(out / 'source_authentication.json', inputs)
    labels, features = build(db)
    support = db.execute('SELECT * FROM index_support ORDER BY row_id,nct_id').df()
    cmap = components(db.execute('SELECT candidate_key,nct_id FROM connected_history ORDER BY candidate_key,nct_id').df())
    splits = split_rows(labels, support, cmap)
    # Features contain phase already. Never join event or horizon columns as predictors.
    frame = splits.merge(features.drop(columns='current_phase'), on='row_id', validate='one_to_one')
    flag_columns = ['index_' + c for c in FLAGS]
    frame['cleaner'] = frame[flag_columns].eq(0).all(axis=1)
    splits['cleaner'] = frame.cleaner.to_numpy()
    splits.to_parquet(out / 'split_membership.parquet', index=False)
    for table in ('connected_history', 'index_support', 'labels', 'label_events', 'already_higher',
                  'history_lineage', 'history_features', 'features'):
        db.execute(f"COPY (SELECT * FROM {table} ORDER BY 1,2) TO ? (FORMAT PARQUET)", [str(out / (table + '.parquet'))])
    coverage = dict(source_name_trials=int(db.execute('SELECT count(*) FROM connected_history').fetchone()[0]),
                    source_names=len(cmap), exact_design_missing=int(db.execute('SELECT count(*) FROM connected_history WHERE exact_design_missing').fetchone()[0]),
                    indices=len(splits), eligibility=splits.eligibility.value_counts().to_dict(),
                    split=splits.split.value_counts().to_dict(),
                    purged_name=int(splits.purged_name.sum()), purged_index_nct=int(splits.purged_index_nct.sum()),
                    purged_component=int(splits.purged_component.sum()),
                    censor_flag_including_excluded=int(splits.censored.sum()),
                    per_transition=[dict(phase=int(p), eligibility=e, n=int(n)) for (p,e),n in splits.groupby(['current_phase','eligibility']).size().items()])
    dump(out / 'coverage.json', coverage)
    runs, predictions, memberships = [], [], []
    for cohort in ('broad', 'cleaner', 'component'):
        train = frame[frame.component_train if cohort == 'component' else frame.main_train]
        valid = frame[frame.split.eq('validation')]
        if cohort == 'cleaner':
            train, valid = train[train.cleaner], valid[valid.cleaner]
        # Fixed deterministic pilot, no label-based sampling; no scores choose full run settings.
        if pilot:
            train = train.sort_values('row_id').sample(n=min(1000, len(train)), random_state=42).sort_values('row_id')
            valid = valid.sort_values('row_id').sample(n=min(500, len(valid)), random_state=42).sort_values('row_id')
        counts = support_counts(train, valid)
        counts.update(cohort=cohort, pilot=pilot, per_transition={str(p): support_counts(train[train.current_phase.eq(p)], valid[valid.current_phase.eq(p)]) for p in (1,2)})
        runs.append(counts)
        for role, members in [('train', train), ('validation', valid)]:
            m = members[['row_id', 'candidate_key', 'current_phase', 'y']].copy()
            m['cohort'] = cohort; m['role'] = role
            memberships.append(m)
        pd.concat(memberships, ignore_index=True).to_parquet(out / 'model_membership.parquet', index=False)
        if set(train.candidate_key) & set(valid.candidate_key):
            raise ValueError('Training/validation name overlap')
        train_ncts = set(support.loc[support.row_id.isin(train.row_id), 'nct_id'])
        valid_ncts = set(support.loc[support.row_id.isin(valid.row_id), 'nct_id'])
        if train_ncts & valid_ncts:
            raise ValueError('Training/validation index NCT overlap')
        if counts['estimable']:
            if time.monotonic() - started > 3300:
                raise TimeoutError('B34 compute cap approaching; preserve saved stages')
            pred = fit_predictions(train, valid); pred['cohort'] = cohort
            predictions.append(pred)
            pred.to_parquet(out / (cohort + '_predictions.parquet'), index=False)
        dump(out / 'support.json', runs)
    if predictions:
        pred = pd.concat(predictions, ignore_index=True)
        pred.to_parquet(out / 'predictions.parquet', index=False)
        metrics, bins = evaluate(pred, runs)
        dump(out / 'metrics.json', metrics); dump(out / 'calibration.json', bins)
        dump(out / 'paired_comparisons.json', paired_comparisons(pred, runs))
    dump(out / 'report.json', dict(boundary=BOUNDARY, pilot=pilot, coverage=coverage, support=runs,
        source_lineage='Frozen B26 manifest and exact B12 first-public NCT/version/date; no upstream/raw reads.',
        condition_caveat='Exact-version conditions lack independent child public dates; no alias promotion.',
        models={k: str(v) for k,v in models().items()}, settings=SETTINGS, features=dict(design=DESIGN, history=HISTORY),
        seconds=time.monotonic()-started, status='predictions_saved' if predictions else 'not_estimable'))
    dump(out / 'manifest.json', dict(input_sha256=inputs, code_sha256=sha(__file__),
        focused_tests_sha256=sha(ROOT / 'tests/test_registry_progression_b34.py'), settings=SETTINGS,
        output_sha256={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()}))
    db.close()
    print(json.dumps(dict(out=str(out), support=runs, seconds=time.monotonic()-started), default=str))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--pilot', action='store_true')
    args = parser.parse_args()
    run(args.out, pilot=args.pilot)


if __name__ == '__main__':
    main()
