"""Independent tiny-fixture checks of B43 resource report; no real models/HTTP."""
import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from phase_by_phase import resource_report_b43 as r


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, obj):
    path.write_text(json.dumps(obj))


def manifest(directory, **fields):
    obj = {**fields, 'output_sha256': {p.name: digest(p) for p in directory.iterdir()
                                      if p.is_file() and p.name != 'manifest.json'}}
    write_json(directory / 'manifest.json', obj)
    return obj


@pytest.fixture
def artifacts(tmp_path, monkeypatch):
    monkeypatch.setattr(r, 'ROOT', tmp_path)
    monkeypatch.setattr(r, 'TOTAL', 4)
    sources, features, institution, models, visualizations = [tmp_path / name for name in
        ('sources', 'features', 'institution', 'models', 'visualizations')]
    for directory in (sources, features, institution, models, visualizations):
        directory.mkdir()
    write_json(sources / 'resource_usage.json', {'requests': 3, 'cache_hits': 1})
    write_json(sources / 'company_source_states.json', [
        {'cik': 1, 'state': 'downloaded'}, {'cik': 2, 'state': 'no_source'}])
    manifest(sources, kind='B40_sources', source_complete=True,
             identity_review_complete=False, facts=7)
    pd.DataFrame({'nct_id': ['N1', 'N2', 'N3', 'N4'],
                  'first_public_nct_version': [1] * 4,
                  'first_public_date': pd.Timestamp('2016-01-01'),
                  'sec_mapped': [1, 1, 1, 0], 'cik': [1, 1, 2, None],
                  'sec_observed_Assets': [1, 0, 0, 0],
                  'sec_observed_CashAndCashEquivalentsAtCarryingValue': [0, 1, 0, 0]
                  }).to_parquet(features / 'feature_rows.parquet', index=False)
    write_json(features / 'coverage.json', {'rows': 4, 'observed': {
        'Assets': 1, 'CashAndCashEquivalentsAtCarryingValue': 1}})
    manifest(features, kind='B40_features', source_manifest_sha256=digest(sources / 'manifest.json'))
    pd.DataFrame({'nct_id': ['N1', 'N2', 'N3', 'N4'],
                  'first_public_nct_version': [1] * 4,
                  'first_public_date': pd.Timestamp('2016-01-01'),
                  'inst_strict_value': [None] * 4,
                  'inst_policy_nih_awards': [0, 30, None, None],
                  'inst_policy_herd_spend': [None, 100, None, None],
                  }).to_parquet(institution / 'wide.parquet', index=False)
    manifest(institution, kind='B43_institution_features', wide_file='wide.parquet',
             source_note='<script>alert("not executable")</script>', feature_groups={
                 'strict_coverage': [], 'strict_values': ['inst_strict_value'],
                 'policy_coverage': [], 'policy_values': ['inst_policy_nih_awards', 'inst_policy_herd_spend']})
    write_json(models / 'aggregate_metrics.json', [{'model': 'random_forest',
        'feature_set': 'design+sponsor+secvalues', 'auc_completion': .654321,
        'auc_stopping': .654321, 'ap_completion': .8, 'ap_stopping': .456789,
        'brier': .123456, 'log_loss': .7, 'n': 20128}])
    write_json(models / 'freeze.json', {'features_sha256': digest(features / 'manifest.json'),
        'source_sha256': digest(sources / 'manifest.json'), 'years': [2016, 2017, 2018, 2019]})
    manifest(models, kind='B40_models', status='completed_pending_independent_evaluation',
             freeze_sha256=digest(models / 'freeze.json'))
    return sources, features, institution, models, visualizations


def build(artifacts, sec_models=False, institution_models=False, name='resource-expansion-test.html', facts=None, audit=None):
    sources, features, institution, models, visualizations = artifacts
    return r.build(sources, features, institution, models if sec_models else None,
                   models if institution_models else None, visualizations / name, facts, audit)


def test_measured_source_counts_zero_distinct_from_missing_and_escaped_manifest(artifacts):
    sources, features, institution, _, _ = artifacts
    sec = r.inspect_sec(sources, features)
    assert sec['mapped_trials'] == 3 and sec['usable_trials'] == 2
    assert sec['downloaded_companies'] == 1 and sec['companies_with_eligible_values'] == 1
    assert sec['source_states'] == {'downloaded': 1, 'no_source': 1}
    inst = r.inspect_institution(institution)
    assert inst['counts'] == {'strict': 0, 'policy': 2}  # observed zero counts; missing never becomes zero
    result = build(artifacts)
    page = Path(result['page']).read_text()
    assert '<script>' not in page and '&lt;script&gt;' in page
    assert 'no completed model artifact supplied' in page
    assert '0.0000' not in page and result['model_rows'] == 0
    assert 'NIH awards received ≠ university R&amp;D expenditure' in page
    assert r.number(None) == 'Not available' and r.number(0) == '0'
    assert r.score(None) == 'Not estimable' and r.score(0) == '0.0000'


def test_model_metric_keys_and_html_cells(artifacts):
    *_, models, _ = artifacts
    metrics = json.loads((models / 'aggregate_metrics.json').read_text())
    metrics[0]['model'] = '<img src=x onerror=alert(1)>'
    write_json(models / 'aggregate_metrics.json', metrics)
    existing = json.loads((models / 'manifest.json').read_text())
    manifest(models, **{k: v for k, v in existing.items() if k != 'output_sha256'})
    result = build(artifacts, sec_models=True)
    page = Path(result['page']).read_text()
    assert '<img src=x' not in page and '&lt;img src=x' in page
    assert '0.6543' in page and '0.4568' in page and '0.1235' in page and '20128' in page
    saved = json.loads(Path(result['page']).with_suffix('.json').read_text())
    assert saved['models'][0][3:] == ['0.6543', '0.4568', '0.1235', 20128]


@pytest.mark.parametrize('target', ['sec_features', 'institution'])
def test_exact_total_row_count_required(artifacts, target):
    _, features, institution, _, _ = artifacts
    directory = features if target == 'sec_features' else institution
    member = 'feature_rows.parquet' if target == 'sec_features' else 'wide.parquet'
    frame = pd.read_parquet(directory / member).iloc[:3]
    frame.to_parquet(directory / member, index=False)
    existing = json.loads((directory / 'manifest.json').read_text())
    manifest(directory, **{k: v for k, v in existing.items() if k != 'output_sha256'})
    with pytest.raises(ValueError, match='cohort'):
        build(artifacts)


def test_modified_member_and_source_lineage_rejected(artifacts):
    sources, features, _, _, _ = artifacts
    (features / 'coverage.json').write_text('{}')
    with pytest.raises(ValueError, match='Unauthenticated'):
        r.inspect_sec(sources, features)
    write_json(features / 'coverage.json', {'observed': {'Assets': 1}})
    manifest(features, source_manifest_sha256='wrong')
    with pytest.raises(ValueError, match='lineage'):
        r.inspect_sec(sources, features)


def test_fresh_html_refuses_overwrite(artifacts):
    result = build(artifacts)
    before = Path(result['page']).read_bytes()
    with pytest.raises(ValueError, match='Fresh'):
        build(artifacts)
    assert Path(result['page']).read_bytes() == before


def test_existing_json_sidecar_must_not_be_overwritten(artifacts):
    *_, visualizations = artifacts
    sidecar = visualizations / 'resource-expansion-test.json'
    sidecar.write_text('previous report evidence')
    with pytest.raises(ValueError, match='Fresh'):
        build(artifacts)
    assert sidecar.read_text() == 'previous report evidence'


def test_stale_model_feature_binding_must_be_rejected(artifacts):
    *_, models, _ = artifacts
    freeze = json.loads((models / 'freeze.json').read_text())
    freeze['features_sha256'] = 'not-the-supplied-feature-manifest'
    write_json(models / 'freeze.json', freeze)
    existing = json.loads((models / 'manifest.json').read_text())
    existing['freeze_sha256'] = digest(models / 'freeze.json')
    manifest(models, **{k: v for k, v in existing.items() if k != 'output_sha256'})
    with pytest.raises(ValueError, match='lineage|binding|model'):
        build(artifacts, sec_models=True)


def test_metric_validation_n_must_match_fixed_comparison_claim(artifacts):
    *_, models, _ = artifacts
    metrics = json.loads((models / 'aggregate_metrics.json').read_text())
    metrics[0]['n'] = 20127
    write_json(models / 'aggregate_metrics.json', metrics)
    existing = json.loads((models / 'manifest.json').read_text())
    manifest(models, **{k: v for k, v in existing.items() if k != 'output_sha256'})
    with pytest.raises(ValueError, match='validation|cohort|20128|20,128'):
        build(artifacts, sec_models=True)


def test_missing_coverage_count_remains_unknown_not_crash_or_zero(artifacts):
    _, features, _, _, _ = artifacts
    write_json(features / 'coverage.json', {'rows': 4, 'observed': {
        'Assets': None, 'CashAndCashEquivalentsAtCarryingValue': 1}})
    existing = json.loads((features / 'manifest.json').read_text())
    manifest(features, **{k: v for k, v in existing.items() if k != 'output_sha256'})
    result = build(artifacts)
    page = Path(result['page']).read_text()
    assert 'Not available' in page
    assets_bar = page.split('<span>Assets</span>', 1)[1].split('</div></div></div>', 1)[0]
    assert 'width:0%' not in assets_bar, 'Unknown count must not use an observed-zero coverage bar'


def make_institution_models(artifacts, combined=False):
    sources, features, institution, models, _ = artifacts
    metrics = json.loads((models / 'aggregate_metrics.json').read_text())
    metrics[0]['feature_set'] = 'design+sponsor+' + ('combined' if combined else 'institution') + '_policy_values'
    write_json(models / 'aggregate_metrics.json', metrics)
    freeze = {'institution_manifest_sha256': digest(institution / 'manifest.json'),
        'institution_manifest': json.loads((institution / 'manifest.json').read_text()),
        'sec_feature_manifest': json.loads((features / 'manifest.json').read_text()) if combined else None,
        'sec_source_manifest': json.loads((sources / 'manifest.json').read_text()) if combined else None,
        'decision': {'permitted_sensitivities': ['annual_release_policy_revised_vintage'],
                     **({'sec_feature_manifest_sha256': digest(features / 'manifest.json'),
                         'sec_source_manifest_sha256': digest(sources / 'manifest.json')} if combined else {})},
        'skipped_branches': [{'branch': 'strict', 'status': 'non_informative_not_estimable',
                            'reason': 'no_observed_dated_resource_values; no_new_fits_or_gain_claim'}]}
    write_json(models / 'freeze.json', freeze)
    manifest(models, kind='B43_models', status='completed_pending_independent_evaluation',
             freeze_sha256=digest(models / 'freeze.json'))
    return models, freeze


@pytest.mark.parametrize('combined', [False, True])
def test_actual_b43_policy_only_freeze_schema_and_no_fabricated_strict_scores(artifacts, combined):
    make_institution_models(artifacts, combined)
    result = build(artifacts, institution_models=True)
    page = Path(result['page']).read_text()
    saved = json.loads(Path(result['page']).with_suffix('.json').read_text())
    assert saved['institution']['counts']['strict'] == 0
    assert saved['institution']['counts']['policy'] == 2
    assert len(saved['models']) == 1 and saved['models'][0][2].endswith('_policy_values')
    assert saved['models'][0][-1] == 20128
    assert 'Annual-release-policy sensitivity' in page and 'not equivalent to strict historical evidence' in page
    assert 'no new strict model is fitted' in page and 'policy scores are not strict historical validation' in page
    assert 'later restatements and uncertain parent-company backfills are excluded' not in page, (
        'A global exclusion claim must not imply that policy revised vintages are strict historical data')


@pytest.mark.parametrize('wrong_binding', ['institution', 'sec_features', 'sec_sources'])
def test_actual_b43_freeze_rejects_changed_current_dependency(artifacts, wrong_binding):
    models, freeze = make_institution_models(artifacts, combined=True)
    if wrong_binding == 'institution':
        freeze['institution_manifest_sha256'] = 'wrong'
    else:
        name = 'sec_feature_manifest_sha256' if wrong_binding == 'sec_features' else 'sec_source_manifest_sha256'
        freeze['decision'][name] = 'wrong'
    write_json(models / 'freeze.json', freeze)
    manifest(models, kind='B43_models', status='completed_pending_independent_evaluation',
             freeze_sha256=digest(models / 'freeze.json'))
    with pytest.raises(ValueError, match='lineage|binding'):
        build(artifacts, institution_models=True)


def institution_facts_fixture(artifacts):
    _, _, institution, _, _ = artifacts
    facts = institution.parent / 'facts'
    facts.mkdir()
    counts = {'downloaded_annual_bytes': 123456, 'downloaded_nih_years': 3,
              'downloaded_nsf_files': 4, 'downloaded_nsf_years': 3, 'fact_rows': 5,
              'nih_accepted_years': [2003, 2004], 'nih_rejected_years': [2005],
              'nsf_accepted_years': [2003, 2004, 2005]}
    write_json(facts / 'collection_counts.json', counts)
    manifest(facts, kind='B43_actual_annual_facts', counts=counts)
    inst = json.loads((institution / 'manifest.json').read_text())
    inst['facts_manifest_sha256'] = digest(facts / 'manifest.json')
    inst['counts'] = {'per_metric_policy_observed': {
        'nih_awards': 2, 'nih_funding_usd': 2, 'nsf_all_rd_thousands': 1,
        'nsf_medical_school_rd_thousands': 0}}
    write_json(institution / 'manifest.json', inst)
    return facts, counts


def test_institution_facts_counts_year_gaps_units_and_input_hash_display(artifacts):
    facts, counts = institution_facts_fixture(artifacts)
    result = build(artifacts, facts=facts)
    page = Path(result['page']).read_text()
    saved = json.loads(Path(result['page']).with_suffix('.json').read_text())
    assert saved['institution']['collection'] == counts
    assert saved['input_manifest_sha256'][str(facts)] == digest(facts / 'manifest.json')
    assert 'Annual downloads and source gaps' in page and '123,456' in page
    assert 'NIH years accepted: 2003, 2004' in page and 'NIH years rejected: 2005' in page
    assert 'NSF years retained: 2003, 2004, 2005' in page
    assert '<td>nih_awards</td><td>2</td><td>Award count</td>' in page
    assert '<td>nih_funding_usd</td><td>2</td><td>USD</td>' in page
    assert '<td>nsf_all_rd_thousands</td><td>1</td><td>USD thousands</td>' in page
    assert '<td>nsf_medical_school_rd_thousands</td><td>0</td><td>USD thousands</td>' in page
    assert 'Rejected source years are not silently repaired or treated as zero' in page


@pytest.mark.parametrize('mutation', ['lineage', 'counts_hash'])
def test_institution_facts_lineage_and_count_file_hash_fail_closed(artifacts, mutation):
    facts, _ = institution_facts_fixture(artifacts)
    if mutation == 'lineage':
        institution = artifacts[2]
        inst = json.loads((institution / 'manifest.json').read_text())
        inst['facts_manifest_sha256'] = 'wrong'
        write_json(institution / 'manifest.json', inst)
    else:
        write_json(facts / 'collection_counts.json', {'downloaded_annual_bytes': 0})
    with pytest.raises(ValueError, match='lineage|Unauthenticated'):
        build(artifacts, facts=facts)


def test_optional_collection_not_invented_when_no_facts_supplied(artifacts):
    result = build(artifacts)
    page = Path(result['page']).read_text()
    saved = json.loads(Path(result['page']).with_suffix('.json').read_text())
    assert 'collection' not in saved['institution']
    assert 'Annual downloads and source gaps' not in page


def audit_fixture(artifacts, approved=False):
    sources, features, _, _, visualizations = artifacts
    audit = {'sec_source_manifest_sha256': digest(sources / 'manifest.json'),
             'sec_feature_manifest_sha256': digest(features / 'manifest.json'),
             'sec_models_approved': approved,
             'summary': '<script>SEC model is blocked</script>',
             'blockers': [{'reason': '<img src=x onerror=alert(1)>', 'evidence': 'independent SEC identity review'}]}
    path = visualizations.parent / 'report-audit.json'
    write_json(path, audit)
    return path, audit


@pytest.mark.parametrize('binding', ['sec_source_manifest_sha256', 'sec_feature_manifest_sha256'])
def test_audit_wrong_current_source_or_feature_binding_is_rejected(artifacts, binding):
    path, audit = audit_fixture(artifacts)
    audit[binding] = 'wrong'
    write_json(path, audit)
    with pytest.raises(ValueError, match='audit/source lineage'):
        build(artifacts, audit=path)


@pytest.mark.parametrize('approved', [False, None, 'true'])
def test_unapproved_sec_model_scores_cannot_be_displayed(artifacts, approved):
    path, _ = audit_fixture(artifacts, approved)
    with pytest.raises(ValueError, match='unapproved SEC'):
        build(artifacts, sec_models=True, audit=path)
    assert not (artifacts[-1] / 'resource-expansion-test.html').exists()


def test_audit_warning_is_escaped_and_original_evidence_hash_preserved(artifacts):
    path, audit = audit_fixture(artifacts)
    result = build(artifacts, audit=path)
    page = Path(result['page']).read_text()
    saved = json.loads(Path(result['page']).with_suffix('.json').read_text())
    assert 'Safety gate and remaining blockers' in page
    assert '&lt;script&gt;SEC model is blocked&lt;/script&gt;' in page
    assert '<script>' not in page and '<img src=x' not in page
    assert saved['audit'] == audit
    assert saved['input_evidence_sha256'][str(path)] == digest(path)
    assert saved['models'] == []


def test_incomplete_source_warning_is_independent_of_optional_audit(artifacts):
    sources, features, _, _, _ = artifacts
    sm = json.loads((sources / 'manifest.json').read_text())
    sm['source_complete'] = False
    write_json(sources / 'manifest.json', sm)
    fm = json.loads((features / 'manifest.json').read_text())
    fm['source_manifest_sha256'] = digest(sources / 'manifest.json')
    write_json(features / 'manifest.json', fm)
    result = build(artifacts)
    page = Path(result['page']).read_text()
    assert 'SEC acquisition is not fully accepted' in page
    assert 'not a claim of complete historical coverage or permission to fit' in page
    assert 'Compatible Company Facts responses' in page
    saved = json.loads(Path(result['page']).with_suffix('.json').read_text())
    assert saved['sec']['source_complete'] is False and saved['models'] == []


def test_explicit_true_sec_model_approval_allows_bound_scores(artifacts):
    path, _ = audit_fixture(artifacts, True)
    result = build(artifacts, sec_models=True, audit=path)
    saved = json.loads(Path(result['page']).with_suffix('.json').read_text())
    assert len(saved['models']) == 1 and saved['models'][0][0] == 'Expanded SEC'


def test_combined_b43_cannot_bypass_sec_model_audit_block(artifacts):
    make_institution_models(artifacts, combined=True)
    path, _ = audit_fixture(artifacts, False)
    with pytest.raises(ValueError, match='unapproved SEC|combined|Combined'):
        build(artifacts, institution_models=True, audit=path)


def test_pure_institution_b43_stays_available_when_sec_model_audit_blocked(artifacts):
    make_institution_models(artifacts, combined=False)
    path, _ = audit_fixture(artifacts, False)
    result = build(artifacts, institution_models=True, audit=path)
    saved = json.loads(Path(result['page']).with_suffix('.json').read_text())
    assert len(saved['models']) == 1
    assert saved['models'][0][2] == 'design+sponsor+institution_policy_values'
    assert saved['audit']['sec_models_approved'] is False
