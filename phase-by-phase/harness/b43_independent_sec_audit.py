"""Read-only frozen SEC assembly replay and actual temporal counterexample."""
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd

from phase_by_phase import sec_expansion_b40 as s


def same(a, b, keys):
    assert set(a.columns) == set(b.columns)
    pd.testing.assert_frame_equal(a.sort_values(keys).reset_index(drop=True),
                                  b[a.columns].sort_values(keys).reset_index(drop=True), check_dtype=False)


def source_path(value):
    path = Path(value)
    return path if path.is_absolute() else s.ROOT / path


def main():
    root = s.ROOT
    sources = root / 'data/processed/b40_sources_staged_2026-11-30_v2'
    features = root / 'data/processed/b40_features_staged_2026-11-30_v1'
    scope_dir = root / 'data/processed/b40_scope_identity_repair3_2026-11-30_v2'
    proof_dir = root / 'data/processed/b40_temporal_evidence_2026-11-30_v1'
    assert s.sha(Path(s.__file__)) == '504b94c3ad46b24e93d53c8fe0c41fe29070a21c56c0fa1adb063576f2fea928'
    sm = s.verify(sources, 'B40_sources')
    fm = s.verify(features, 'B40_features')
    sc = s.verify(scope_dir, 'B40_scope')
    pm = s.verify(proof_dir, 'B43_SEC_temporal_evidence')
    auth = s.authenticate()
    assert sm['authenticated'] == fm['authenticated'] == sc['authenticated'] == auth
    assert sm['scope_manifest_sha256'] == fm['scope_manifest_sha256'] == s.sha(scope_dir / 'manifest.json')
    assert fm['source_manifest_sha256'] == pm['source_manifest_sha256'] == s.sha(sources / 'manifest.json')
    assert pm['identity_mapping_sha256'] == s.sha(sources / 'identity_mapping.parquet')
    assert not sm['source_complete'] and not sm['acquisition_complete'] and not sm['identity_review_complete']
    assert sm['accepted_metadata_complete'] is True
    contract = json.loads((sources / 'execution_contract.json').read_text())
    assert sm['assembly_script_sha256'] == contract['script_sha256'] == s.sha(Path(contract['script']))
    inventories = json.loads((sources / 'used_source_inventory.json').read_text())
    used = {}
    for item in inventories:
        assert s.sha(source_path(item['body_file'])) == item['body_sha256']
        assert s.sha(source_path(item['metadata_file'])) == item['metadata_sha256']
        meta = json.loads(source_path(item['metadata_file']).read_text())
        assert meta['url'] == item['url'] and meta['sha256'] == item['body_sha256']
        used[item['url']] = item
    scope = pd.read_parquet(scope_dir / 'sponsor_scope.parquet')
    targets = pd.read_parquet(scope_dir / 'targets.parquet')
    names = s.parse_names(source_path(used[s.NAME_URL]['body_file']).read_bytes())
    same(names, pd.read_parquet(sources / 'official_names.parquet'), ['normalized_name', 'cik'])
    with s.connect() as con:
        candidates = s.candidate_map(scope, names, con)
    initial = s.resolve_names(scope, candidates, True)
    review_audit = json.loads((sources / 'reviewed_alias_evidence.json').read_text())
    assert len(review_audit) == 1 and review_audit[0]['raw_name'] == 'Regeneron Pharmaceuticals'
    for entry in review_audit:
        assert hashlib.sha256(source_path(used[entry['evidence_url']]['body_file']).read_bytes()).hexdigest() == entry['evidence_sha256']
        assert entry['evidence_excerpt'] in source_path(used[entry['evidence_url']]['body_file']).read_text()
    accepted = [entry for entry in review_audit if entry['decision'] == 'accept']
    imported = pd.DataFrame([{'raw_name': entry['raw_name'], 'cik': entry['cik'], 'official_name': entry['official_name'],
                              'evidence_url': entry['evidence_url'], 'method': 'reviewed_alias_research_seed'} for entry in accepted])
    candidates = pd.concat([candidates, imported], ignore_index=True).drop_duplicates()
    by_name = candidates.groupby('raw_name').cik.agg(lambda values: json.dumps(sorted(set(map(int, values)))))
    initial['candidate_ciks'] = initial.raw_name.map(by_name).fillna('[]')
    same(candidates, pd.read_parquet(sources / 'identity_candidates.parquet'), ['raw_name', 'cik', 'official_name', 'method'])
    submissions = {}
    for url, item in used.items():
        match = re.fullmatch(r'https://data\.sec\.gov/submissions/CIK([0-9]{10})\.json', url)
        if match:
            cik = int(match[1]); sub = json.loads(source_path(item['body_file']).read_text())
            assert int(sub['cik']) == cik
            submissions[cik] = sub
    mapping = initial.copy(deep=True)
    for raw, info in s.pilot.ISSUERS.items():
        select = mapping.normalized_name.eq(raw) & mapping.cik.isna() & ~mapping.mapping_state.eq('review_collision')
        mapping.loc[select, ['cik', 'mapping_state', 'confidence', 'evidence_url']] = [
            info['cik'], 'documented_B36_alias', 'inherited_official_filing_alias', info['evidence']]
    mapping = s.apply_reviewed_aliases(s.reconcile_submissions(mapping, submissions), accepted)
    for index, row in mapping.iterrows():
        if pd.isna(row.cik) and row.mapping_state == 'review_candidate':
            tried = set(json.loads(row.candidate_ciks)) & submissions.keys()
            mapping.loc[index, 'identity_review_state'] = 'candidate_submissions_checked_alias_review_pending' if tried else 'review_unattempted'
    mapping['cik'] = mapping.cik.astype('Int64')
    same(mapping, pd.read_parquet(sources / 'identity_mapping.parquet'), ['raw_name'])
    assert all(int(cik) in submissions for cik in mapping.cik.dropna())
    with s.connect() as con:
        needs = s.needed_cik_years(targets, mapping, con)
    same(needs, pd.read_parquet(sources / 'company_year_needed.parquet'), ['cik', 'checkpoint_year'])
    states = json.loads((sources / 'company_source_states.json').read_text())
    assert len(states) == len({state['cik'] for state in states}) == needs.cik.nunique() == 569
    assert set(state['cik'] for state in states) == set(needs.cik)
    journal = [json.loads(line) for line in (sources / 'requests_after_staged.jsonl').read_text().splitlines() if line]
    assert not any(item.get('http_status') in [401, 403, 407, 429] for item in journal)
    historical404 = {item['url'] for item in journal if item.get('http_status') == 404}
    parts = []
    for state in states:
        if state['state'] == 'no_companyfacts_404':
            assert state['url'] in historical404
            continue
        item = used[state['url']]
        source = json.loads(source_path(item['body_file']).read_text())
        assert source.get('cik') == state['cik'] or state['state'] == 'schema_rejected_unknown'
        if state['state'] == 'schema_rejected_unknown':
            assert source.get('cik') != state['cik'] or not isinstance(source.get('facts'), dict)
            assert state['normalized_rows'] == 0
            continue
        assert state['state'] == 'downloaded' and isinstance(source.get('facts'), dict)
        maximum = needs[needs.cik.eq(state['cik'])].max_checkpoint.max()
        part = s.normalize_facts(source, state['cik'], maximum)
        assert len(part) == state['rows']
        parts.append(part)
    facts = pd.concat(parts, ignore_index=True)
    same(facts, pd.read_parquet(sources / 'company_facts.parquet'), s.FACT_COLUMNS)
    assert len(facts) == 36557 and int(facts.eligible.sum()) == 21896
    with s.connect() as con:
        wide, selected = s.dated_join(targets, mapping, facts, con)
    same(selected, pd.read_parquet(features / 'selected_facts.parquet'), ['nct_id', 'concept'])
    cols = s.KEYS + ['cik', 'mapping_state'] + list(s.COVERAGE + s.VALUES) + ['sec_raw_' + concept for concept in s.CONCEPTS]
    actual = pd.read_parquet(features / 'feature_rows.parquet', columns=cols)
    same(wide[cols], actual, ['nct_id'])
    keycols = s.KEYS + list(dict.fromkeys(s.b.DESIGN + s.b.SPONSOR))
    baseline = pd.read_parquet(s.BASE / 'feature_rows.parquet', columns=keycols)
    saved = pd.read_parquet(features / 'feature_rows.parquet', columns=keycols)
    same(baseline, saved, ['nct_id'])
    assert len(actual) == actual.nct_id.nunique() == 112938
    assert not selected.duplicated(['nct_id', 'concept']).any()
    assert (selected.filed < selected.checkpoint).all() and (selected.end <= selected.filed).all()
    assert selected.unit.eq('USD').all() and selected.namespace.eq('us-gaap').all()
    assert selected.eligible.all()

    # Independent raw XML interpretation; no first-filing/absence inference.
    raw = proof_dir / 'primary_doc.xml'
    assert s.sha(raw) == pm['raw_sha256'] == '8d3fc930f9712ff9e971fa3ddd87da53d94d8d252f05ea9ca813ea3fb39390b4'
    issuer = ET.parse(raw).getroot().find('primaryIssuer')
    assert int(issuer.findtext('cik')) == 1848940
    assert s.name_key(issuer.findtext('entityName')) == 'biosplice therapeutics, inc.'
    assert issuer.findtext('yearOfInc/value') == '2021'
    assert issuer.findtext('entityType') == 'Corporation'
    assert issuer.findtext('issuerPreviousNameList/value') == 'None'
    badids = targets[targets.raw_name.eq('Biosplice Therapeutics, Inc.')].nct_id
    bad = actual[actual.nct_id.isin(badids)]
    assert len(bad) == 13 and bad.cik.eq(1848940).all() and bad.sec_mapped.eq(1).all()
    assert bad.first_public_date.dt.year.lt(2021).all()
    assert bad.mapping_state.eq('exact_unique_official_name').all()
    assert bad[[f'sec_observed_{concept}' for concept in s.CONCEPTS]].eq(0).all().all()
    print(json.dumps({'engineering_source_checks': 'PASS_REAL_DATA_CHECKS_PARTIAL_COVERAGE',
        'model_gate': 'FAIL_TEMPORAL_IDENTITY_NO_FITS',
        'source_manifest_sha256': s.sha(sources / 'manifest.json'),
        'feature_manifest_sha256': s.sha(features / 'manifest.json'),
        'proof_manifest_sha256': s.sha(proof_dir / 'manifest.json'),
        'raw_proof_sha256': s.sha(raw), 'used_source_bodies_verified': len(used),
        'resolved_names': int(mapping.cik.notna().sum()), 'resolved_ciks': int(mapping.cik.nunique()),
        'candidate_names': int(candidates.raw_name.nunique()), 'candidate_ciks': sm['candidate_ciks'],
        'verified_submission_ciks': len(submissions), 'needed_ciks': int(needs.cik.nunique()),
        'source_states': pd.Series([state['state'] for state in states]).value_counts().to_dict(),
        'facts': len(facts), 'eligible_facts': int(facts.eligible.sum()), 'eligible_ciks': int(facts.loc[facts.eligible, 'cik'].nunique()),
        'target_rows': len(actual), 'sec_mapped_rows': int(actual.sec_mapped.sum()),
        'observed_rows': {concept: int(actual['sec_observed_' + concept].sum()) for concept in s.CONCEPTS},
        'selected_facts': len(selected), 'actual_preincorporation_mapped_rows': len(bad),
        'counterexample_min_checkpoint': str(bad.first_public_date.min().date()),
        'counterexample_max_checkpoint': str(bad.first_public_date.max().date()),
        'counterexample_keys': bad[s.KEYS].to_dict('records')}, default=str, indent=2))


if __name__ == '__main__':
    main()
