"""Read-only B43 actual institutional source/feature gate; no HTTP/labels/fits."""
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

from bs4 import BeautifulSoup
import numpy as np
import pandas as pd

from phase_by_phase import institution_collection_b43 as c
from phase_by_phase import resource_models_b43 as r


def check_artifact(path):
    manifest = json.loads((path / 'manifest.json').read_text())
    assert manifest['code_sha256'] == r.sha(c.ROOT / 'src/phase_by_phase/institution_collection_b43.py')
    for member, expected in manifest['output_sha256'].items():
        assert r.sha(path / member) == expected, member
    return manifest


def main():
    assert r.sha(Path(r.__file__)) == '151fbf496c95baa160003152837451d3f29fe106f9f20d5967fe48b4065e931b'
    assert r.sha(Path(c.__file__)) == '785086d7ee8d01cb544b3cf01837b6ef2c952a33088d7b0df6d0d0fc98d72ab7'
    root = c.ROOT
    cache = root / 'data/raw/b43institutionraw_2026-11-30_v1'
    assembly = root / 'data/processed/b43institutionprocessed_assembly_2026-11-30_v1'
    features = root / 'data/processed/b43institutionprocessed_features_2026-11-30_v1'
    am, fm = check_artifact(assembly), check_artifact(features)
    parent = Path(am['parent_facts_manifest'])
    assert r.sha(parent) == am['parent_facts_manifest_sha256']
    pm = check_artifact(parent.parent)
    assert r.sha(assembly / 'manifest.json') == fm['facts_manifest_sha256']
    assert am['authentication'] == fm['authentication'] == c.authenticate()
    checked_raw = 0
    for member, expected in am['raw_cache_metadata_sha256'].items():
        meta_path = cache / member
        assert r.sha(meta_path) == expected
        meta = json.loads(meta_path.read_text())
        if isinstance(meta, dict) and meta.get('sha256') and meta.get('body_file'):
            assert r.sha(cache / meta['body_file']) == meta['sha256']
            assert (cache / meta['body_file']).stat().st_size == meta['bytes']
            checked_raw += 1
    facts = pd.read_parquet(assembly / 'resource_facts.parquet')
    basefacts = pd.read_parquet(parent.parent / 'resource_facts.parquet')
    assert len(facts) == 100243 and facts.value.notna().all()
    assert not facts.duplicated(['source', 'entity_key', 'source_fy', 'metric']).any()
    assert np.isfinite(facts.value.to_numpy()).all()
    assert facts.loc[facts.source.eq('nih_frozen_awards'), 'source_fy'].isin([2007, 2016]).sum() == 0
    assert set(facts.loc[facts.source.str.startswith('nsf'), 'source_fy']) == set(range(2003, 2019))
    added = facts[facts.source.str.startswith('nsf') & facts.source_fy.eq(2016)]
    unaffected = facts[~(facts.source.str.startswith('nsf') & facts.source_fy.eq(2016))]
    pd.testing.assert_frame_equal(unaffected.reset_index(drop=True), basefacts.reset_index(drop=True))
    guide = json.loads((cache / 'nsf_guide.json').read_text())
    catalog = json.loads((cache / 'nsf_catalog.json').read_text())
    parsed2016 = []
    for key in ['nsf_annual_2016', 'nsf_annual_2016_short']:
        meta = json.loads((cache / (key + '.json')).read_text())
        _, part, _ = c.parse_nsf((cache / meta['body_file']).read_bytes(), 2016, meta, guide)
        part['availability_evidence_sha256'] = catalog['sha256']
        parsed2016.append(part)
    parsed2016 = pd.concat(parsed2016, ignore_index=True)
    assert set(added.columns) == set(parsed2016.columns)
    pd.testing.assert_frame_equal(added.reset_index(drop=True), parsed2016[added.columns], check_dtype=False)

    # Direct source organization/location controls, independent of project XLS.
    nih_checks = []
    for year in sorted(facts.loc[facts.source.eq('nih_frozen_awards'), 'source_fy'].unique()):
        meta = json.loads((cache / f'nih_page_{year}.json').read_text())
        soup = BeautifulSoup((cache / meta['body_file']).read_bytes(), 'html.parser')
        table = soup.select('table#orgtable')
        assert len(table) == 1
        org = []
        for row in table[0].select('tbody > tr'):
            cells = row.find_all('td', recursive=False)
            assert len(cells) == 6
            href = cells[0].find('a', href=True)['href']
            match = re.fullmatch(r"javascript:goToOrgFM\('([0-9]+)','n'\);", href)
            assert match and int(match[1]) > 0
            text = [cell.get_text(' ', strip=True) for cell in cells]
            org.append((f'nih:{match[1]}', int(text[4].replace(',', '')), int(text[5].replace('$', '').replace(',', ''))))
        frame = pd.DataFrame(org, columns=['entity_key', 'awards', 'funding'])
        ctrl = soup.select('#locationsortable tr.sortbottom')
        assert len(ctrl) == 1
        control = [x.get_text(' ', strip=True) for x in ctrl[0].find_all('td', recursive=False)]
        assert int(control[1].replace(',', '')) == frame.awards.sum()
        assert int(control[2].replace('$', '').replace(',', '')) == frame.funding.sum()
        grouped = frame.groupby('entity_key')[['awards', 'funding']].sum()
        for metric, value in [('nih_awards', 'awards'), ('nih_funding_usd', 'funding')]:
            part = facts[facts.source_fy.eq(year) & facts.metric.eq(metric)].set_index('entity_key')
            pd.testing.assert_series_equal(part.value.sort_index().astype(float), grouped[value].sort_index().astype(float), check_names=False)
            assert part.raw_sha256.eq(meta['sha256']).all()
        nih_checks.append({'year': int(year), 'rows': len(frame), 'awards': int(frame.awards.sum()), 'funding': int(frame.funding.sum())})

    # Every selected NSF total is traceable to the correct long source selector.
    nsf_checks = []
    for path in sorted(cache.glob('nsf_annual_*.json')):
        meta = json.loads(path.read_text())
        with zipfile.ZipFile(cache / meta['body_file']) as z:
            members = [x for x in z.namelist() if x.endswith('.csv')]
            assert len(members) == 1
            csv = z.read(members[0])
            try:
                text = csv.decode('utf-8-sig')
            except UnicodeDecodeError:
                text = csv.decode('cp1252')
            raw = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
        year = int(raw.year.iloc[0]); assert set(raw.year) == {str(year)}
        idcol = 'inst_id' if 'inst_id' in raw else 'fice'
        total = raw[raw.question.eq('Source') & raw.row.eq('Total') & raw.column.eq('')]
        assert not total.duplicated(idcol).any()
        metric = 'nsf_all_rd_thousands' if year >= 2010 else 'nsf_se_rd_thousands'
        saved = facts[facts.source_fy.eq(year) & facts.metric.eq(metric) & facts.raw_sha256.eq(meta['sha256'])].set_index('entity_key')
        expected = pd.Series(pd.to_numeric(total.data, errors='coerce').to_numpy(), index='nsf:' + total[idcol])
        expected.loc[('nsf:' + total.loc[total.status.eq('n'), idcol]).tolist()] = np.nan
        pd.testing.assert_series_equal(saved.value.sort_index().astype(float), expected.sort_index().astype(float), check_names=False)
        assert saved.reported_unit.eq('USD_thousands').all()
        if year not in range(2010, 2017):
            assert saved.available_date.isna().all()
        else:
            assert saved.available_date.eq('2018-12-31').all()
        nsf_checks.append({'file': meta['key'], 'year': year, 'totals': len(total)})

    # No labels are projected; independently reconstruct exact annual identities.
    target = pd.read_parquet(c.TARGET, columns=c.PROJECTION)
    wide = pd.read_parquet(features / fm['wide_file'])
    pd.testing.assert_frame_equal(target[c.KEYS].reset_index(drop=True), wide[c.KEYS].reset_index(drop=True))
    assert len(wide) == wide.nct_id.nunique() == 112938
    assert set(wide) == set(c.KEYS + sum(fm['feature_groups'].values(), []))
    assert wide[fm['feature_groups']['strict_coverage']].eq(0).all().all()
    assert wide[fm['feature_groups']['strict_values']].isna().all().all()
    for values in fm['feature_groups'].values():
        assert not np.isinf(wide[values].to_numpy(dtype=float)).any()
    matches = pd.read_parquet(features / 'identity_matches.parquet')
    names = []
    for row in facts[['source', 'entity_key', 'source_fy', 'source_names_json', 'boundary_eligible']].drop_duplicates().itertuples():
        if row.boundary_eligible:
            for name in json.loads(row.source_names_json):
                names.append((row.source, row.entity_key, row.source_fy, ' '.join(name.casefold().split())))
    names = pd.DataFrame(names, columns=['source', 'entity_key', 'source_fy', 'name_key']).drop_duplicates()
    sponsor = target[['lead_sponsor_name']].drop_duplicates().copy()
    sponsor['name_key'] = sponsor.lead_sponsor_name.map(lambda name: ' '.join(str(name).casefold().split()))
    expected = sponsor.merge(names, on='name_key')
    count = expected.groupby(['lead_sponsor_name', 'source', 'source_fy']).entity_key.transform('nunique')
    expected = expected[count.eq(1)].drop_duplicates(['lead_sponsor_name', 'source', 'source_fy', 'entity_key'])
    cols = ['lead_sponsor_name', 'source', 'source_fy', 'entity_key']
    pd.testing.assert_frame_equal(expected[cols].sort_values(cols).reset_index(drop=True), matches[cols].sort_values(cols).reset_index(drop=True))
    assert matches.match_method.eq('exact_case_whitespace_unique_annual_source_name').all()
    assert matches.relationship_state.eq('direct_source_entity_no_family_merge').all()
    selected = pd.read_parquet(features / 'selected_resource_facts.parquet')
    assert set(selected.feature_policy) == {'policy'}
    assert selected.boundary_eligible.all() and selected.value.notna().all()
    assert (pd.to_datetime(selected.available_date) < selected.first_public_date).all()
    assert (pd.to_datetime(selected.source_period_end_upper_bound) < selected.first_public_date).all()
    assert (selected.source_fy < selected.first_public_date.dt.year).all()
    assert not selected.duplicated(['nct_id', 'metric']).any()
    assert not selected[selected.source.eq('nih_frozen_awards')].source_fy.isin([2007, 2016]).any()
    assert selected[selected.source.str.startswith('nsf')].source_fy.isin(range(2010, 2017)).all()
    # Recompute latest eligible source facts with an independent DuckDB query.
    with c.connect() as con:
        con.register('itarget', target); con.register('imatch', matches); con.register('ifact', facts)
        replay = con.execute('''SELECT t.nct_id,f.metric,f.source_fy,f.value,f.available_date,f.source_period_end_upper_bound,f.raw_sha256
            FROM itarget t JOIN imatch m ON t.lead_sponsor_name=m.lead_sponsor_name
            JOIN ifact f ON m.source=f.source AND m.entity_key=f.entity_key AND m.source_fy=f.source_fy
            WHERE f.boundary_eligible AND f.value IS NOT NULL AND f.available_date IS NOT NULL
            AND CAST(f.available_date AS DATE)<CAST(t.first_public_date AS DATE)
            AND f.source_fy<year(t.first_public_date) AND CAST(f.source_period_end_upper_bound AS DATE)<CAST(t.first_public_date AS DATE)
            QUALIFY row_number() OVER(PARTITION BY t.nct_id,f.metric ORDER BY f.source_fy DESC,CAST(f.available_date AS DATE) DESC)=1''').df()
    cols = list(replay.columns)
    pd.testing.assert_frame_equal(replay.sort_values(['nct_id', 'metric']).reset_index(drop=True), selected[cols].sort_values(['nct_id', 'metric']).reset_index(drop=True), check_dtype=False)
    index = wide.set_index('nct_id')
    for metric in facts.metric.unique():
        part = selected[selected.metric.eq(metric)].set_index('nct_id')
        observed = index[f'b43_policy_{metric}_observed']
        assert observed.eq(observed.index.isin(part.index).astype(int)).all()
        pd.testing.assert_series_equal(index[f'b43_policy_{metric}_value'].astype(float), index.index.to_series().map(part.value).astype(float), check_names=False)
        age = index.index.to_series().map(part.source_fy)
        year = pd.Series(pd.to_datetime(wide.first_public_date).dt.year.to_numpy(), index=wide.nct_id)
        pd.testing.assert_series_equal(index[f'b43_policy_{metric}_age_years'].astype(float), (year-age).astype(float), check_names=False)
    nsfcols = [x for x in fm['feature_groups']['policy_coverage'] if '_nsf_' in x]
    nihr = wide.b43_policy_nih_funding_usd_observed
    folds = []
    for year in [2016, 2017, 2018, 2019]:
        train = pd.to_datetime(wide.first_public_date).dt.year.lt(year)
        valid = pd.to_datetime(wide.first_public_date).dt.year.eq(year)
        folds.append({'year': year, 'checkpoint_train_nih': int(nihr[train].sum()), 'checkpoint_valid_nih': int(nihr[valid].sum()), 'checkpoint_train_nsf_any': int(wide.loc[train, nsfcols].max(axis=1).sum()), 'checkpoint_valid_nsf_any': int(wide.loc[valid, nsfcols].max(axis=1).sum())})
    result = {'verdict': 'PASS_REAL_DATA_CHECKS', 'scope': 'institution_policy_only',
              'feature_manifest_sha256': r.sha(features / 'manifest.json'), 'facts_manifest_sha256': r.sha(assembly / 'manifest.json'),
              'raw_body_hashes_verified': checked_raw, 'fact_rows': len(facts), 'assembly_added_NSF2016': len(added),
              'strict_observed': 0, 'policy_observed': int(wide[fm['feature_groups']['policy_coverage']].max(axis=1).sum()),
              'identity_matches': len(matches), 'matched_names': int(matches.lead_sponsor_name.nunique()),
              'selected_facts': len(selected), 'nih_annual_controls': nih_checks, 'nsf_annual_controls': nsf_checks, 'fold_checkpoint_support': folds}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
