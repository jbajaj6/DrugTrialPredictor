"""B43 exact-key, independent-gate, fixed-estimator and train-only checks."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from phase_by_phase import resource_models_b43 as r


def base(n=4):
    frame = pd.DataFrame({'nct_id': [f'N{i:04}' for i in range(n)],
                          'first_public_nct_version': 1,
                          'first_public_date': pd.Timestamp('2016-02-01')})
    for col in r.b.CAT:
        frame[col] = 'OTHER'
    for col in r.b.NUM + r.b.FLAGS + r.b.SPONSOR:
        frame[col] = np.arange(n) % 7
    frame['arm_rows_missing'] = True
    frame['phase_category'] = ['MISSING_PHASE', 'MIXED', 'PHASE1', 'OTHER'] * (n // 4) if n % 4 == 0 else 'OTHER'
    return frame


def declared():
    return {'strict_coverage': ['inst_strict_observed'], 'strict_values': ['inst_strict_value'],
            'policy_coverage': ['inst_policy_observed'], 'policy_values': ['inst_policy_value']}


def wide(n=4):
    frame = base(n)[r.KEYS].copy()
    frame['inst_strict_observed'] = 0
    frame['inst_strict_value'] = np.nan
    frame['inst_policy_observed'] = 1
    frame['inst_policy_value'] = np.arange(n, dtype=float)
    return frame


def approval_fixture(tmp_path):
    institution = tmp_path / 'institution'
    institution.mkdir()
    (institution / 'manifest.json').write_text('{}')
    code = tmp_path / 'institution.py'
    code.write_text('# builder')
    decision = {'task': 'B43', 'verdict': 'PASS_REAL_DATA_CHECKS', 'independent': True,
                'full_models_approved': True, 'evaluator': 'independent_resource_auditor_A',
                'institution_manifest_sha256': r.sha(institution / 'manifest.json'),
                'institution_code_sha256': r.sha(code), 'model_code_sha256': r.sha(Path(r.__file__)),
                'permitted_sensitivities': []}
    path = tmp_path / 'approval.json'
    path.write_text(json.dumps(decision))
    return institution, code, path, decision


def test_exact_join_preserves_all_missing_phase_noarm_and_values():
    original, inst = base(), wide()
    inst = inst.iloc[::-1]
    groups = r.numeric_groups({'feature_groups': declared()}, inst, set(original.columns))
    result = r.combine_rows(original, inst, groups)
    pd.testing.assert_frame_equal(result[original.columns], original)
    assert len(result) == 4 and result.arm_rows_missing.all()
    assert result.inst_strict_value.isna().all() and result.inst_policy_value.tolist() == [0, 1, 2, 3]


@pytest.mark.parametrize('change', ['date', 'version', 'duplicate', 'missing', 'extra'])
def test_join_rejects_inexact_cohort(change):
    inst = wide()
    if change == 'date':
        inst.loc[0, 'first_public_date'] += pd.Timedelta(days=1)
    elif change == 'version':
        inst.loc[0, 'first_public_nct_version'] = 2
    elif change == 'duplicate':
        inst.iloc[0] = inst.iloc[1]
    elif change == 'missing':
        inst = inst.iloc[1:]
    else:
        inst = pd.concat([inst, inst.iloc[:1].assign(nct_id='EXTRA')])
    with pytest.raises(ValueError):
        r.combine_rows(base(), inst, declared())


@pytest.mark.parametrize('mutation', ['label', 'fold_label', 'string', 'infinity', 'overlap', 'mixed_policy', 'duplicate', 'missing_group'])
def test_feature_group_firewall(mutation):
    inst, groups = wide(), declared()
    if mutation == 'label':
        inst['completion_label'] = 1
        groups['strict_values'] = ['completion_label']
    elif mutation == 'fold_label':
        inst['label'] = 1
        groups['strict_values'] = ['label']
    elif mutation == 'string':
        inst['inst_strict_value'] = '10'
    elif mutation == 'infinity':
        inst.loc[0, 'inst_strict_value'] = np.inf
    elif mutation == 'overlap':
        groups['strict_values'] = groups['strict_coverage']
    elif mutation == 'mixed_policy':
        groups['policy_values'] = groups['strict_values']
    elif mutation == 'duplicate':
        groups['strict_values'] *= 2
    else:
        groups.pop('policy_values')
    with pytest.raises(ValueError):
        r.numeric_groups({'feature_groups': groups}, inst, set(base().columns) | {'completion_label'})


def test_noninformative_strict_skips_all_strict_fits_not_fabricated_gain():
    rows = r.combine_rows(base(), wide(), declared())
    groups, reasons, _ = r.model_groups(rows, declared(), {'permitted_sensitivities': [r.SENSITIVITY]}, True)
    assert not any('_strict_' in name for name in groups)
    assert len(groups) == 5 and any('combined_policy_values' in name for name in groups)
    assert reasons[0]['status'] == 'non_informative_not_estimable'
    assert reasons[0]['observed_resource_rows'] == 0


def test_zero_is_observed_and_policy_explicitly_opt_in():
    inst = wide()
    inst.loc[0, 'inst_strict_value'] = 0
    rows = r.combine_rows(base(), inst, declared())
    groups, reasons, _ = r.model_groups(rows, declared(), {'permitted_sensitivities': []}, False)
    assert len(groups) == 3 and all('policy' not in name for name in groups)
    assert reasons[0]['status'] == 'not_permitted'


@pytest.mark.parametrize('field,value', [('evaluator', 'builder'), ('evaluator', ''), ('independent', False),
    ('model_code_sha256', 'wrong'), ('institution_manifest_sha256', 'wrong'),
    ('institution_code_sha256', 'wrong'), ('full_models_approved', False),
    ('permitted_sensitivities', None), ('permitted_sensitivities', ['unknown'])])
def test_review_gate_fail_closed(tmp_path, field, value):
    institution, code, path, decision = approval_fixture(tmp_path)
    decision[field] = value
    path.write_text(json.dumps(decision))
    with pytest.raises(ValueError, match='independent|sensitivities'):
        r.check_approval(path, institution, code)


def test_exact_named_approval_and_mutation_detected(tmp_path):
    institution, code, path, decision = approval_fixture(tmp_path)
    assert r.check_approval(path, institution, code) == decision
    code.write_text('# changed')
    with pytest.raises(ValueError):
        r.check_approval(path, institution, code)


def test_combined_requires_own_sec_bindings(tmp_path, monkeypatch):
    institution, code, path, decision = approval_fixture(tmp_path)
    sec, features = tmp_path / 'sec', tmp_path / 'sec_features'
    sec.mkdir()
    features.mkdir()
    (sec / 'manifest.json').write_text('{}')
    (features / 'manifest.json').write_text('{}')
    monkeypatch.setattr(r, 'SEC_CODE', code)
    with pytest.raises(ValueError):
        r.check_approval(path, institution, code, features, sec)
    decision.update(sec_source_manifest_sha256=r.sha(sec / 'manifest.json'),
                    sec_feature_manifest_sha256=r.sha(features / 'manifest.json'),
                    sec_code_sha256=r.sha(code), combined_models_approved=True)
    path.write_text(json.dumps(decision))
    assert r.check_approval(path, institution, code, features, sec) == decision
    with pytest.raises(ValueError, match='both'):
        r.check_approval(path, institution, code, features)


def test_artifact_hash_and_traversal_fail_closed(tmp_path):
    code = tmp_path / 'code.py'
    code.write_text('# code')
    data = tmp_path / 'wide.parquet'
    data.write_bytes(b'not read')
    manifest = {'kind': 'features', 'code_sha256': r.sha(code), 'output_sha256': {'wide.parquet': r.sha(data)}}
    (tmp_path / 'manifest.json').write_text(json.dumps(manifest))
    assert r.artifact(tmp_path, code, 'features') == manifest
    data.write_bytes(b'changed')
    with pytest.raises(ValueError, match='hash'):
        r.artifact(tmp_path, code)
    for name in ('../escape', '/absolute', 'nested/file', None):
        with pytest.raises(ValueError):
            r.safe_member(tmp_path, name)


@pytest.mark.parametrize('name', r.MODELS)
def test_actual_fixed_model_fit_train_only_numeric_missing_and_unknown_category(name):
    train = base(120)
    train['inst_value'] = np.nan
    train['inst_observed'] = 0
    train.loc[:59, 'estimated_enrollment_count'] = 0
    train.loc[60:, 'estimated_enrollment_count'] = 2
    valid = train.iloc[:8].copy()
    valid['study_type'] = 'UNSEEN_VALIDATION_ONLY'
    valid['estimated_enrollment_count'] = 1e9
    columns = r.b.DESIGN + r.b.SPONSOR + ('inst_observed', 'inst_value')
    model = r.make_model(name, columns)
    model.fit(train, np.arange(120) % 2)
    p = model.predict_proba(valid)[:, 1]
    assert p.shape == (8,) and np.isfinite(p).all() and ((p >= 0) & (p <= 1)).all()
    pre = model.named_steps['preprocess']
    encoder = pre.named_transformers_['categorical'].named_steps['encode']
    assert 'UNSEEN_VALIDATION_ONLY' not in encoder.categories_[0]
    numeric = pre.named_transformers_['numeric'].named_steps['impute']
    assert numeric.statistics_[list(c for c in columns if c not in r.b.CAT).index('estimated_enrollment_count')] == 1
    params = model.named_steps['model'].get_params()
    assert params['random_state'] == 42
    if name == 'random_forest':
        assert params['n_estimators'] == 1000 and params['min_samples_leaf'] == 5 and params['n_jobs'] == 2
    else:
        assert params['max_iter'] == 200 and params['learning_rate'] == .05
        assert params['max_leaf_nodes'] == 15 and params['min_samples_leaf'] == 20
        assert params['l2_regularization'] == 1 and params['early_stopping'] is False


def test_inherited_fold_label_availability_and_sealed_validation_cutoff():
    rows = base(4)
    rows['first_public_date'] = pd.to_datetime(['2015-01-01', '2015-02-01', '2016-02-01', '2016-03-01'])
    rows['completion_label'] = 1
    rows['completion_label_date'] = pd.to_datetime(['2015-12-31', '2016-01-01', '2023-12-31', '2024-01-01'])
    rows['reversal_date'] = pd.NaT
    train, valid = r.b.fold_rows(rows, 2016)
    assert train.label.notna().tolist() == [True, False]
    assert valid.label.notna().tolist() == [True, False]


def test_paired_metrics_both_classes_and_200_sponsor_cluster_draws():
    frame = base(20).assign(label=np.arange(20) % 2, probability=.4,
                            sponsor_key=['A', 'B'] * 10)
    other = frame.assign(probability=np.where(frame.label.eq(1), .7, .2))
    metrics = r.old.metrics(other)
    assert {'auc_completion', 'auc_stopping', 'ap_completion', 'ap_stopping', 'brier', 'log_loss', 'calibration'} <= set(metrics)
    intervals = r.old.paired(frame, other)
    assert len(intervals) == 6 and all(i['requested_draws'] == 200 for i in intervals)
    assert all(i['clusters'] == 2 for i in intervals)
    with pytest.raises(ValueError, match='Unmatched'):
        r.old.paired(frame, other.iloc[1:])


def test_fresh_output_no_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(r, 'ROOT', tmp_path)
    (tmp_path / 'data/processed').mkdir(parents=True)
    out = tmp_path / 'data/processed/b43_test'
    r.fresh(out)
    with pytest.raises(FileExistsError):
        r.fresh(out)
    with pytest.raises(ValueError):
        r.fresh(tmp_path / 'wrong')
