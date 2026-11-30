"""Read-only verification of B46 retrospective approval APIs; no fits/HTTP/labels."""
import hashlib
import json
from pathlib import Path

import pandas as pd

from phase_by_phase import sec_expansion_b40 as s
from phase_by_phase import resource_models_b43 as r


def main():
    root = s.ROOT
    directory = root / 'data/processed/b46_current_identity_approval_2026-11-30_v1'
    sources = root / 'data/processed/b40_sources_staged_2026-11-30_v2'
    features = root / 'data/processed/b40_features_staged_2026-11-30_v1'
    institution = root / 'data/processed/b43institutionprocessed_features_2026-11-30_v1'
    strict_path = root / 'data/processed/b43_sec_final_audit_2026-11-30_v1/decision.json'
    assert s.sha(strict_path) == 'b93973e8153e2ce717fbd370629b4ba0dc72c1f3ff9a123e12c9e1e7d1f6a9cb'
    strict = json.loads(strict_path.read_text())
    assert strict['sec_models_approved'] is False and strict['combined_models_approved'] is False
    assert s.sha(Path(s.__file__)) == '504b94c3ad46b24e93d53c8fe0c41fe29070a21c56c0fa1adb063576f2fea928'
    assert s.sha(Path(r.__file__)) == '151fbf496c95baa160003152837451d3f29fe106f9f20d5967fe48b4065e931b'
    sm, fm = s.verify(sources, 'B40_sources'), s.verify(features, 'B40_features')
    im = r.artifact(institution, r.INSTITUTION_CODE)
    auth = s.authenticate()
    assert sm['authenticated'] == fm['authenticated'] == auth
    assert fm['source_manifest_sha256'] == s.sha(sources / 'manifest.json')
    assert fm['authenticated']['original'] == r.authenticate()['original']
    assert not sm['source_complete'] and not sm['acquisition_complete'] and not sm['identity_review_complete']
    sec_decision = s.check_approval(directory / 'sec_approval.json', features, sources)
    combined_decision = r.check_approval(directory / 'combined_approval.json', institution,
                                         r.INSTITUTION_CODE, features, sources)
    for decision in (sec_decision, combined_decision):
        assert decision['experiment'] == 'B46_current_identity'
        assert decision['strict_original_asof_approved'] is False
        assert decision['retrospective_only'] is True
        assert decision['source_complete'] is False
        assert decision['original_strict_decision_sha256'] == s.sha(strict_path)
        assert decision['evaluator'] == 'resource_reviewer_b43'
        assert decision['protocol']['years'] == list(s.b.YEARS) == [2016, 2017, 2018, 2019]
        assert decision['protocol']['no_tuning_or_holdout_access'] is True
        assert not (root / 'data/processed' / decision['protocol']['permitted_output_directory']).exists()
    # Only development metadata and existing predictors are projected here; no labels/outcomes.
    basecols = list(dict.fromkeys(r.KEYS + list(r.b.DESIGN + r.b.SPONSOR)))
    base = pd.read_parquet(r.BASE / 'feature_rows.parquet', columns=basecols)
    wide = pd.read_parquet(r.safe_member(institution, im['wide_file']))
    declared = r.numeric_groups(im, wide, set(basecols))
    sec = pd.read_parquet(features / 'feature_rows.parquet', columns=r.KEYS + list(sum(r.sec_columns(), ())))
    rows = r.combine_rows(base, wide, declared, sec)
    assert len(rows) == rows.nct_id.nunique() == 112938
    groups, reasons, _ = r.model_groups(rows, declared, combined_decision, True)
    assert len(groups) == 5
    assert set(groups) == {r.BASE_GROUP, r.BASE_GROUP + '+institution_policy_coverage',
                          r.BASE_GROUP + '+institution_policy_values',
                          r.BASE_GROUP + '+combined_policy_coverage',
                          r.BASE_GROUP + '+combined_policy_values'}
    assert any(x['branch'] == 'strict' and x['observed_resource_rows'] == 0 for x in reasons)
    assert r.sec_columns() == (s.COVERAGE, s.VALUES)
    assert all(set(columns) <= set(basecols) | set(sum(r.sec_columns(), ())) |
               set(sum(declared.values(), [])) for columns in groups.values())
    assert 'sec_mapped' in groups[r.BASE_GROUP + '+combined_policy_values']
    assert 'sec_mapped' in groups[r.BASE_GROUP + '+combined_policy_coverage']
    amendment = (root / 'harness/TASK_LEDGER.md').read_text().split('## B46:', 1)[1].split('\n## B45:', 1)[0]
    assert 'retrospective/current-company-identity sensitivity' in amendment
    assert 'b40_b46_current_identity_models_2026-11-30_v1' in amendment
    assert 'b43_b46_current_identity_combined_models_2026-11-30_v1' in amendment
    print(json.dumps({'verdict': 'PASS_REAL_DATA_CHECKS_RETROSPECTIVE_EXECUTION_ONLY',
                      'sec_approval_sha256': s.sha(directory / 'sec_approval.json'),
                      'combined_approval_sha256': s.sha(directory / 'combined_approval.json'),
                      'amendment_section_sha256': hashlib.sha256(amendment.encode()).hexdigest(),
                      'strict_decision_sha256': s.sha(strict_path),
                      'source_manifest_sha256': s.sha(sources / 'manifest.json'),
                      'feature_manifest_sha256': s.sha(features / 'manifest.json'),
                      'institution_manifest_sha256': s.sha(institution / 'manifest.json'),
                      'combined_groups': list(groups), 'combined_new_cells': 8 * (len(groups) - 1),
                      'repeated_institution_cells': 16, 'sec_new_cells': 16,
                      'rows': len(rows), 'strict_skipped': reasons}, indent=2))


if __name__ == '__main__':
    main()
