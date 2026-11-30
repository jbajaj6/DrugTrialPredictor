"""B43 gated institutional-resource and SEC+institution development ablations.

No acquisition, identity inference, feature derivation, tuning or holdout reads.
Real fits require a named independent reviewer and exact artifact/code bindings.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

for _name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
              'VECLIB_MAXIMUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_name] = '2'

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

from . import broad_completion_finance_b38 as old

b = old.b
ROOT = old.ROOT
BASE = ROOT / 'data/processed/b38_features_2026-11-27_v1'
BASE_MODELS = ROOT / 'data/processed/b38_full_2026-11-27_v1'
INSTITUTION_CODE = ROOT / 'src/phase_by_phase/institution_collection_b43.py'
SEC_CODE = ROOT / 'src/phase_by_phase/sec_expansion_b40.py'
KEYS = old.KEYS
MODELS = ('random_forest', 'hist_gradient_boosting')
BASE_GROUP = 'design+sponsor'
SENSITIVITY = 'annual_release_policy_revised_vintage'
POLICY = {**old.POLICY, 'experiment': 'B43_institution_and_combined_resources',
          'years': list(b.YEARS), 'baseline': 'authenticated_frozen_B38_design+sponsor_probabilities',
          'cohort': 'all_112938_exact_keys; same_20128_known_validation_NCTs',
          'strict': 'separate_as_of_publication_and_historical_vintage',
          'sensitivity': SENSITIVITY,
          'preprocessing': 'train_only_median_indicators_scaling_onehot_unknown_ignore',
          'selection': 'none_fixed_RF1000_HGB200; development_adaptive_prior_B38_seen',
          'max_seconds': 3600, 'holdout': '2024+_sealed'}


def sha(path: Path) -> str:
    return b.digest(path)


def dump(path: Path, obj) -> None:
    b.write_json(path, obj)


def safe_member(directory: Path, member: str) -> Path:
    if not isinstance(member, str):
        raise ValueError('Artifact member must be a direct local file')
    path = directory / member
    if path.resolve().parent != directory.resolve():
        raise ValueError('Artifact member must be a direct local file')
    return path


def artifact(directory: Path, code: Path, kind: str | None = None) -> dict:
    """Authenticate complete artifact contents and live builder code, no imports."""
    manifest = json.loads((directory / 'manifest.json').read_text())
    if manifest.get('code_sha256') != sha(code) or (kind and manifest.get('kind') != kind):
        raise ValueError('Artifact code/kind mismatch')
    outputs = manifest.get('output_sha256')
    if not isinstance(outputs, dict) or not outputs:
        raise ValueError('Missing authenticated artifact outputs')
    for name, digest in outputs.items():
        old.checked(safe_member(directory, name), digest)
    return manifest


def authenticate() -> dict:
    pins_path = ROOT / 'harness/NIH_SEC_EXPANSION_2026-11-30.json'
    pins = json.loads(pins_path.read_text())
    hashes = {name: old.checked(ROOT / name, digest)
              for name, digest in pins['baseline']['sha256'].items()}
    original = old.authenticate()
    fm = old.verify(BASE, 'B38_features')
    mm = json.loads((BASE_MODELS / 'manifest.json').read_text())
    if fm['authenticated'] != original or mm['authenticated'] != original or mm['feature_manifest_sha256'] != sha(BASE / 'manifest.json'):
        raise ValueError('Frozen B38 lineage mismatch')
    old.checked(Path(old.__file__), fm['code_sha256'])
    files = ['freeze.json', 'validation_predictions.parquet'] + [
        f'{year}_{model}_design_sponsor/{name}' for year in b.YEARS for model in MODELS
        for name in ('training_keys.parquet', 'predictions.parquet', 'model.joblib')]
    for name in files:
        hashes[str(BASE_MODELS / name)] = old.checked(BASE_MODELS / name, mm['output_sha256'][name])
    return {'baseline': hashes, 'original': original, 'proposal_sha256': sha(pins_path)}


def check_approval(path: Path, institution: Path, institution_code: Path,
                   sec_features: Path | None = None, sec_sources: Path | None = None) -> dict:
    decision = json.loads(path.read_text())
    expected = {'task': 'B43', 'verdict': 'PASS_REAL_DATA_CHECKS',
                'independent': True, 'full_models_approved': True,
                'institution_manifest_sha256': sha(institution / 'manifest.json'),
                'institution_code_sha256': sha(institution_code),
                'model_code_sha256': sha(Path(__file__))}
    if bool(sec_features) != bool(sec_sources):
        raise ValueError('Combined models require both SEC source and feature artifacts')
    if sec_features:
        expected.update(sec_source_manifest_sha256=sha(sec_sources / 'manifest.json'),
                        sec_feature_manifest_sha256=sha(sec_features / 'manifest.json'),
                        sec_code_sha256=sha(SEC_CODE), combined_models_approved=True)
    reviewer = decision.get('evaluator', '')
    if not isinstance(reviewer, str) or not reviewer.strip() or reviewer.strip().casefold() in {
            'builder', 'self', 'coordinator', 'resource_models_b43', 'institution_builder_b43',
            'institution_collection_b43'} or any(decision.get(k) != v for k, v in expected.items()):
        raise ValueError('Named independent review must bind exact source/features/model code')
    permitted = decision.get('permitted_sensitivities')
    if not isinstance(permitted, list) or len(permitted) != len(set(permitted)) or any(x != SENSITIVITY for x in permitted):
        raise ValueError('Explicit permitted_sensitivities list required')
    return decision


def numeric_groups(manifest: dict, wide: pd.DataFrame, protected: set[str]) -> dict:
    protected = protected | set(b.LABEL_COLUMNS) | {
        'label', 'probability', 'year', 'model', 'feature_set', 'overall_status',
        'final_status', 'why_stopped', 'results_available'}
    groups = manifest.get('feature_groups', {})
    names = ('strict_coverage', 'strict_values', 'policy_coverage', 'policy_values')
    if set(groups) != set(names):
        raise ValueError('Require exactly four separate strict/policy numeric feature groups')
    for name in names:
        cols = groups[name]
        if not isinstance(cols, list) or len(cols) != len(set(cols)) or any(
                not isinstance(c, str) or c not in wide or c in protected for c in cols):
            raise ValueError('Invalid/protected institutional predictor')
        for col in cols:
            if not pd.api.types.is_numeric_dtype(wide[col]) or np.isinf(wide[col].to_numpy(dtype=float, na_value=np.nan)).any():
                raise ValueError('Institutional predictors must be finite-or-missing numeric')
    for branch in ('strict', 'policy'):
        if set(groups[branch + '_coverage']) & set(groups[branch + '_values']):
            raise ValueError('Coverage and values must be disjoint')
    if (set(groups['strict_coverage'] + groups['strict_values']) &
            set(groups['policy_coverage'] + groups['policy_values'])):
        raise ValueError('Strict and policy columns must remain separate')
    return groups


def combine_rows(base: pd.DataFrame, institution: pd.DataFrame, groups: dict,
                 sec: pd.DataFrame | None = None) -> pd.DataFrame:
    cols = list(dict.fromkeys(c for values in groups.values() for c in values))
    if len(base) != len(institution):
        raise ValueError('Institution cohort row count differs')
    rows = old.exact_join(base, institution[KEYS + cols])
    if sec is not None:
        if len(base) != len(sec):
            raise ValueError('SEC cohort row count differs')
        # Fixed B40 columns, never import any source identity/label fields.
        rows = old.exact_join(rows, sec[KEYS + list(sec_columns()[0] + sec_columns()[1])])
    pd.testing.assert_frame_equal(rows[base.columns], base, check_dtype=False)
    return rows


def sec_columns() -> tuple[tuple, tuple]:
    coverage = ('sec_mapped',) + tuple('sec_observed_' + c for c in old.CONCEPTS)
    values = tuple('sec_signedlog1p_' + c for c in old.CONCEPTS) + tuple('sec_age_days_' + c for c in old.CONCEPTS) + ('sec_cash_assets', 'sec_rd_assets')
    return coverage, values


def model_groups(rows: pd.DataFrame, declared: dict, decision: dict,
                 combined: bool) -> tuple[dict, list[dict], dict]:
    groups = {BASE_GROUP: tuple(b.DESIGN + b.SPONSOR)}
    reasons = []
    coverage_columns = {}
    # Non-null zero is genuinely observed, not a reason to skip.
    for branch in ('strict', 'policy'):
        coverage, values = declared[branch + '_coverage'], declared[branch + '_values']
        observed = int(rows[values].notna().any(axis=1).sum()) if values else 0
        if branch == 'policy' and SENSITIVITY not in decision['permitted_sensitivities']:
            reasons.append({'branch': branch, 'status': 'not_permitted', 'reason': 'annual_release_policy_revised_vintage_not_approved'})
            continue
        if not observed:
            reasons.append({'branch': branch, 'status': 'non_informative_not_estimable',
                            'observed_resource_rows': 0, 'reason': 'no_observed_dated_resource_values; no_new_fits_or_gain_claim'})
            continue
        prefix = BASE_GROUP + '+institution_' + branch
        groups[prefix + '_coverage'] = groups[BASE_GROUP] + tuple(coverage)
        groups[prefix + '_values'] = groups[prefix + '_coverage'] + tuple(values)
        coverage_columns[branch] = coverage
        if combined:
            sc, sv = sec_columns()
            prefix = BASE_GROUP + '+combined_' + branch
            groups[prefix + '_coverage'] = groups[BASE_GROUP] + sc + tuple(coverage)
            groups[prefix + '_values'] = groups[prefix + '_coverage'] + sv + tuple(values)
    return groups, reasons, coverage_columns


def make_model(name: str, columns: tuple | list) -> Pipeline:
    if name not in MODELS or not set(b.DESIGN + b.SPONSOR).issubset(columns) or len(columns) != len(set(columns)):
        raise ValueError('Unfrozen model/columns')
    model = b.make_model(name, True)
    model.set_params(preprocess=ColumnTransformer([
        ('numeric', Pipeline([('impute', SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True)),
                              ('scale', StandardScaler())]), [c for c in columns if c not in b.CAT]),
        ('categorical', Pipeline([('impute', SimpleImputer(strategy='constant', fill_value='__MISSING__', keep_empty_features=True)),
                                  ('encode', OneHotEncoder(handle_unknown='ignore', sparse_output=False))]), list(b.CAT))],
        remainder='drop', sparse_threshold=0))
    return model


def fit_worker(cell: Path) -> None:
    spec = json.loads((cell / 'cell.json').read_text())
    freeze_path = Path(spec['freeze_path'])
    old.checked(freeze_path, spec['freeze_sha256'])
    frozen = json.loads(freeze_path.read_text())
    if frozen['code_sha256'] != sha(Path(__file__)) or frozen['policy'] != POLICY:
        raise ValueError('Worker freeze code/policy mismatch')
    check_approval(Path(frozen['approval_path']), Path(frozen['institution_path']),
                   Path(frozen['institution_code']), Path(frozen['sec_features']) if frozen['sec_features'] else None,
                   Path(frozen['sec_sources']) if frozen['sec_sources'] else None)
    old.checked(Path(frozen['approval_path']), frozen['approval_sha256'])
    columns = frozen['groups'][spec['group']]
    for name in ('training_features.parquet', 'validation_features.parquet'):
        old.checked(cell / name, spec[name + '_sha256'])
    tr = pd.read_parquet(cell / 'training_features.parquet')
    va = pd.read_parquet(cell / 'validation_features.parquet')
    model = make_model(spec['model'], columns)
    with threadpool_limits(limits=2):
        model.fit(tr, tr.label.astype(int))
        probabilities = model.predict_proba(va)[:, 1]
    joblib.dump(model, cell / 'model.joblib', compress=3)
    np.save(cell / 'probabilities.npy', probabilities)


def run_fit(tr, va, name, group, columns, cell, out, started):
    tr[list(columns) + ['label']].to_parquet(cell / 'training_features.parquet', index=False)
    va[list(columns)].to_parquet(cell / 'validation_features.parquet', index=False)
    dump(cell / 'cell.json', {'freeze_path': str((out / 'freeze.json').resolve()),
         'freeze_sha256': sha(out / 'freeze.json'), 'model': name, 'group': group,
         **{f + '_sha256': sha(cell / f) for f in ('training_features.parquet', 'validation_features.parquet')}})
    old.monitor_usage(out)
    command = [sys.executable, '-m', 'phase_by_phase.resource_models_b43', 'fit-worker', '--cell', str(cell)]
    with (cell / 'fit.log').open('w') as log:
        proc = subprocess.Popen(command, stdout=log, stderr=log)
        try:
            while True:
                remaining = POLICY['max_seconds'] - (time.monotonic() - started)
                if remaining <= 0:
                    raise TimeoutError('B43 3600s model cap')
                try:
                    status = proc.wait(timeout=min(30, remaining))
                except subprocess.TimeoutExpired:
                    old.monitor_usage(out)
                    continue
                if status:
                    raise RuntimeError(f'Fit worker exit {status}: {cell / "fit.log"}')
                old.monitor_usage(out)
                break
        except BaseException:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            raise


def fresh(out: Path) -> None:
    if out.resolve().parent != (ROOT / 'data/processed').resolve() or not out.name.startswith('b43_'):
        raise ValueError('Only fresh ignored local b43_* model output paths permitted')
    out.mkdir(exist_ok=False)


def finish(out: Path, kind: str, **metadata) -> dict:
    result = {'kind': kind, 'code_sha256': sha(Path(__file__)), 'policy': POLICY, **metadata,
              'output_sha256': {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*'))
                                if p.is_file() and p != out / 'manifest.json'}}
    dump(out / 'manifest.json', result)
    return result


def assert_fold(tr: pd.DataFrame, va: pd.DataFrame, inherited: pd.DataFrame, year: int, model: str):
    expected = va.sort_values('nct_id')[KEYS + ['label']].reset_index(drop=True)
    actual = inherited.sort_values('nct_id')[KEYS + ['label']].reset_index(drop=True)
    pd.testing.assert_frame_equal(expected, actual, check_dtype=False)
    original_train = pd.read_parquet(BASE_MODELS / f'{year}_{model}_design_sponsor/training_keys.parquet')
    pd.testing.assert_frame_equal(tr[KEYS + ['label']].reset_index(drop=True), original_train, check_dtype=False)


def summarize(predictions: pd.DataFrame, groups: dict, coverage_columns: dict, out: Path) -> None:
    aggregate, subgroups, intervals = [], [], []
    for (model, group), frame in predictions.groupby(['model', 'feature_set']):
        if frame.nct_id.duplicated().any() or len(frame) != 20128:
            raise ValueError('Not exact unique 20128 validation IDs in each comparison')
        aggregate.append({'model': model, 'feature_set': group, **old.metrics(frame)})
    cols = ['phase_category', 'sponsor_missing', 'arm_rows_missing']
    cols += [c for cc in coverage_columns.values() for c in cc]
    cols += [c for c in sec_columns()[0] if c in predictions]
    for scope, frame in [('aggregate', predictions)] + [(str(y), predictions[predictions.year.eq(y)]) for y in b.YEARS]:
        for column in dict.fromkeys(cols):
            for (model, group, value), part in frame.groupby(['model', 'feature_set', column], dropna=False):
                subgroups.append({'scope': scope, 'model': model, 'feature_set': group,
                                  'subgroup': column, 'value': str(value), **old.metrics(part)})
        for model in MODELS:
            p = frame[frame.model.eq(model)]
            comparisons = [(BASE_GROUP, g) for g in groups if g != BASE_GROUP]
            comparisons += [(g, g.removesuffix('_coverage') + '_values') for g in groups if g.endswith('_coverage')]
            for reference, comparison in comparisons:
                intervals.extend({'scope': scope, 'model': model, 'reference': reference,
                                  'comparison': comparison, **item} for item in old.paired(
                                      p[p.feature_set.eq(reference)], p[p.feature_set.eq(comparison)]))
    dump(out / 'aggregate_metrics.json', aggregate)
    dump(out / 'subgroups.json', subgroups)
    dump(out / 'paired_intervals.json', intervals)


def evaluate(institution: Path, approval: Path, out: Path, institution_code: Path = INSTITUTION_CODE,
             sec_features: Path | None = None, sec_sources: Path | None = None) -> dict:
    started = time.monotonic()
    auth = authenticate()
    im = artifact(institution, institution_code)
    wide_name = im.get('wide_file')
    if wide_name not in im['output_sha256']:
        raise ValueError('Institution wide_file must be hash authenticated')
    sm = fm = None
    if bool(sec_features) != bool(sec_sources):
        raise ValueError('Need both SEC source and feature directories')
    if sec_features:
        sm = artifact(sec_sources, SEC_CODE, 'B40_sources')
        fm = artifact(sec_features, SEC_CODE, 'B40_features')
        if fm['source_manifest_sha256'] != sha(sec_sources / 'manifest.json') or fm['authenticated']['original'] != auth['original']:
            raise ValueError('SEC source/feature/original lineage mismatch')
    decision = check_approval(approval, institution, institution_code, sec_features, sec_sources)
    # Project only authenticated development design/history/labels; no source outcomes.
    columns = list(dict.fromkeys(KEYS + list(b.LABEL_COLUMNS + b.DESIGN + b.SPONSOR) + ['phase_category', 'sponsor_key']))
    base = pd.read_parquet(BASE / 'feature_rows.parquet', columns=columns)
    wide = pd.read_parquet(safe_member(institution, wide_name))
    declared = numeric_groups(im, wide, set(base.columns))
    sec = pd.read_parquet(sec_features / 'feature_rows.parquet', columns=KEYS + list(sum(sec_columns(), ()))) if sec_features else None
    rows = combine_rows(base, wide, declared, sec)
    if len(rows) != 112938 or rows.nct_id.nunique() != 112938:
        raise ValueError('Frozen broad 112938 target cohort mismatch')
    groups, reasons, coverage_columns = model_groups(rows, declared, decision, sec is not None)
    fresh(out)
    freeze = {'policy': POLICY, 'code_sha256': sha(Path(__file__)), 'authenticated': auth,
              'institution_manifest': im, 'institution_path': str(institution.resolve()),
              'institution_code': str(institution_code.resolve()), 'institution_code_sha256': sha(institution_code),
              'institution_manifest_sha256': sha(institution / 'manifest.json'),
              'sec_feature_manifest': fm, 'sec_source_manifest': sm,
              'sec_features': str(sec_features.resolve()) if sec_features else None,
              'sec_sources': str(sec_sources.resolve()) if sec_sources else None,
              'sec_code_sha256': sha(SEC_CODE) if sec_features else None,
              'approval_path': str(approval.resolve()), 'approval_sha256': sha(approval),
              'decision': decision, 'groups': groups, 'models': MODELS, 'years': b.YEARS,
              'declared_groups': declared, 'skipped_branches': reasons,
              'prior_exposure': 'B38 development scores seen; no new selection; final holdout sealed',
              'split': 'frozen_B33_fold_rows; Jan1_train_label_availability; pre2024_validation_labels'}
    dump(out / 'freeze.json', freeze)
    dump(out / 'branch_status.json', reasons)
    # Freeze all settings and lineage before any fit or new scientific score.
    old.monitor_usage(out)
    baseline = pd.read_parquet(BASE_MODELS / 'validation_predictions.parquet')
    baseline = baseline[baseline.feature_set.eq(BASE_GROUP) & baseline.model.isin(MODELS)].copy()
    predictions, funnels = [], []
    metadata = KEYS + ['label', 'phase_category', 'sponsor_key', 'sponsor_missing', 'arm_rows_missing']
    metadata += list(dict.fromkeys(c for cc in coverage_columns.values() for c in cc))
    metadata += list(sec_columns()[0]) if sec is not None else []
    for year in b.YEARS:
        train, valid = b.fold_rows(rows, year)
        tr, va = train[train.label.notna()].copy(), valid[valid.label.notna()].copy()
        for part, frame in [('train', train), ('validation', valid)]:
            frame[KEYS + ['label', 'completion_label_date', 'reversal_date', 'phase_category', 'sponsor_key']].to_parquet(out / f'{year}_{part}_keys.parquet', index=False)
        funnels.append({'year': year, 'train_known': len(tr), 'train_unknown': int(train.label.isna().sum()),
                        'validation_known': len(va), 'validation_unknown': int(valid.label.isna().sum()),
                        'validation_no_arm': int(valid.arm_rows_missing.sum()),
                        'validation_phase': valid.phase_category.value_counts().to_dict(), 'estimable': old.support(tr, va)})
        dump(out / 'coverage.json', funnels)
        if not old.support(tr, va):
            raise ValueError('Frozen fold unexpectedly lacks class support; no comparable complete run')
        for model in MODELS:
            inherited = baseline[baseline.year.eq(year) & baseline.model.eq(model)]
            assert_fold(tr, va, inherited, year, model)
            # Retain B38 probabilities exactly; only attach current coverage metadata.
            p = va[metadata].copy().merge(inherited[KEYS + ['probability']], on=KEYS, validate='one_to_one')
            p['year'], p['model'], p['feature_set'] = year, model, BASE_GROUP
            predictions.append(p)
            for group, selected in groups.items():
                if group == BASE_GROUP:
                    continue
                cell = out / f'{year}_{model}_{group.replace("+", "_")}'
                cell.mkdir()
                tr[KEYS + ['label']].reset_index(drop=True).to_parquet(cell / 'training_keys.parquet', index=False)
                run_fit(tr, va, model, group, selected, cell, out, started)
                p = va[metadata].copy()
                probabilities = np.load(cell / 'probabilities.npy')
                if probabilities.shape != (len(p),) or not np.isfinite(probabilities).all() or ((probabilities < 0) | (probabilities > 1)).any():
                    raise ValueError('Invalid worker probabilities')
                p['year'], p['model'], p['feature_set'], p['probability'] = year, model, group, probabilities
                p.to_parquet(cell / 'predictions.parquet', index=False)
                dump(cell / 'metrics.json', old.metrics(p))
                finish(cell, 'B43_cell', freeze_sha256=sha(out / 'freeze.json'), training_keys_sha256=sha(cell / 'training_keys.parquet'))
                predictions.append(p)
                print(json.dumps({'completed_cell': cell.name, 'seconds': time.monotonic() - started}), flush=True)
    result = pd.concat(predictions, ignore_index=True)
    result.to_parquet(out / 'validation_predictions.parquet', index=False)
    summarize(result, groups, coverage_columns, out)
    return finish(out, 'B43_models', freeze_sha256=sha(out / 'freeze.json'),
                  seconds=time.monotonic() - started, new_cells=8 * (len(groups) - 1),
                  status='completed_pending_independent_evaluation', skipped_branches=reasons)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='stage', required=True)
    models = sub.add_parser('models')
    for name in ('institution', 'approval', 'out'):
        models.add_argument('--' + name, type=Path, required=True)
    models.add_argument('--institution-code', type=Path, default=INSTITUTION_CODE)
    models.add_argument('--sec-features', type=Path)
    models.add_argument('--sec-sources', type=Path)
    worker = sub.add_parser('fit-worker')
    worker.add_argument('--cell', type=Path, required=True)
    args = parser.parse_args()
    if args.stage == 'fit-worker':
        fit_worker(args.cell)
        return
    result = evaluate(args.institution, args.approval, args.out, args.institution_code, args.sec_features, args.sec_sources)
    print(json.dumps({k: v for k, v in result.items() if k not in ('output_sha256', 'policy')}, default=str))


if __name__ == '__main__':
    main()
