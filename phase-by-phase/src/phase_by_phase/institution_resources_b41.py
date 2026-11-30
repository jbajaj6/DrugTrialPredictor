"""B41 institution resources: immutable acquisition, reviewed identity, dated joins.

No outcome columns are projected. Source facts never substitute NIH awards for
HERD expenditure. Network/schema failures are terminal partial evidence, not zero.
The command-line run is deliberately pilot gated; an independent reviewer must
supply a hash-pinned gate before needed-year acquisition/replay can scale.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import io
import json
import re
import shutil
import ssl
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

import certifi
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / 'harness/NIH_SEC_EXPANSION_2026-11-30.json'
TARGET = ROOT / 'data/processed/b38_features_2026-11-27_v1/feature_rows.parquet'
KEYS = ['nct_id', 'first_public_nct_version', 'first_public_date']
PROJECTION = KEYS + ['lead_sponsor_name', 'sponsor_key', 'lead_sponsor_class', 'phase_category']
NIH = 'https://report.nih.gov/award/index.cfm'
DICT = 'https://report.nih.gov/exporter-data-dictionary'
LOOKUP = 'https://report.nih.gov/reportweb/web/displayreport?rId=962&ver=2'
HERD = 'https://ncses.nsf.gov/explore-data/microdata/higher-education-research-development'
NIH_FILTERS = dict(ot='', state='', ic='', fm='', orgid='', distr='', rfa='', om='n', pid='')
FACT_COLUMNS = ['source', 'entity_key', 'source_fy', 'source_period_start', 'source_period_end',
                'metric', 'value', 'reported_unit', 'value_state', 'available_date', 'available_year',
                'date_basis', 'availability_evidence_url', 'vintage_state', 'revision_flag',
                'imputation_flag', 'institution_level', 'funding_source', 'field', 'mechanism',
                'arra_excluded', 'rollup', 'source_url', 'raw_sha256', 'source_row_key']
MATCH_COLUMNS = ['source', 'raw_name', 'canonical_name', 'entity_key', 'nih_ipf', 'institution_level',
                 'match_method', 'confidence', 'evidence_url', 'evidence_sha256', 'valid_from',
                 'valid_to', 'relationship_state']
AFFILIATION_COLUMNS = ['raw_name', 'entity_key', 'family_entity_key', 'relationship_state',
                       'valid_from', 'valid_to', 'evidence_url', 'evidence_sha256']


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path: Path, value) -> None:
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True, default=str, allow_nan=False)
        stream.write('\n')


def fresh(path: Path, area: str) -> Path:
    path = path.resolve()
    if path.parent != (ROOT/'data'/area).resolve() or not path.name.startswith('b41_'):
        raise ValueError('Output must be a fresh ignored local data/' + area + '/b41_* directory')
    path.mkdir(exist_ok=False)
    return path


def connect():
    return duckdb.connect(config={'memory_limit': '2GiB', 'threads': '2',
                                 'max_temp_directory_size': '0B', 'preserve_insertion_order': 'false'})


def authenticate(root: Path = ROOT, pinfile: Path = BASELINE) -> dict:
    pins = json.loads(pinfile.read_text())['baseline']
    checked = {}
    for name, expected in pins['sha256'].items():
        actual = digest(root/name)
        if actual != expected:
            raise ValueError('Baseline hash mismatch: ' + name)
        checked[name] = actual
    return {'pin_manifest_sha256': digest(pinfile), 'sha256': checked,
            'expected_rows': pins['trial_rows'], 'labels_projected': False}


def canonical(name) -> str:
    """Retrieval only: punctuation equivalence is never identity evidence."""
    if name is None or pd.isna(name):
        return ''
    value = unicodedata.normalize('NFKC', str(name)).casefold().replace('&', ' and ')
    return ' '.join(re.sub(r'[^\w\s]', ' ', value).split())


def scope(out: Path) -> dict:
    auth = authenticate()  # before DESCRIBE or any target-row projection
    out = fresh(out, 'processed')
    with connect() as con:
        con.from_parquet(str(TARGET)).project(','.join(PROJECTION)).create_view('targets')
        n, unique, bad = con.execute("""SELECT count(*), count(DISTINCT nct_id),
            count(*) FILTER (WHERE first_public_date IS NULL OR nct_id IS NULL OR
            first_public_nct_version IS NULL OR first_public_date<DATE '2005-01-01' OR
            first_public_date>=DATE '2020-01-01') FROM targets""").fetchone()
        if n != auth['expected_rows'] or unique != n or bad:
            raise ValueError('Baseline row/key/date mismatch')
        # FIRST relational operation on scope: distinct sponsor/date/year, no labels.
        con.execute("""CREATE TABLE sponsor_date_needs AS SELECT DISTINCT lead_sponsor_name,
            sponsor_key, lead_sponsor_class, first_public_date,
            year(first_public_date)::INTEGER prediction_year FROM targets""")
        names = con.execute("""SELECT lead_sponsor_name raw_name, sponsor_key,
            lead_sponsor_class, count(*) trial_rows, min(first_public_date) first_checkpoint,
            max(first_public_date) last_checkpoint FROM targets GROUP BY ALL
            ORDER BY trial_rows DESC, raw_name""").df()
        names['canonical_name'] = names.raw_name.map(canonical)
        names.to_parquet(out/'sponsor_scope.parquet', index=False)
        con.execute("COPY sponsor_date_needs TO ? (FORMAT PARQUET)", [str(out/'sponsor_date_needs.parquet')])
        con.execute("COPY targets TO ? (FORMAT PARQUET)", [str(out/'target_keys.parquet')])
        # Two prior FYs support conservative annual releases and one earlier carry.
        # This is an acquisition scope, never a claim about availability.
        con.execute("""CREATE TABLE entity_year_needs AS SELECT DISTINCT lead_sponsor_name raw_name,
            sponsor_key, lead_sponsor_class, prediction_year, fy::INTEGER source_fy,
            source FROM sponsor_date_needs,
            LATERAL range(prediction_year-2,prediction_year) r(fy),
            (VALUES ('nih_frozen_awards'),('nsf_herd')) s(source)""")
        con.execute('COPY entity_year_needs TO ? (FORMAT PARQUET)', [str(out/'entity_year_needs.parquet')])
        years = [r[0] for r in con.execute('SELECT DISTINCT source_fy FROM entity_year_needs ORDER BY 1').fetchall()]
        counts = dict(target_rows=n, raw_names=int(names.raw_name.nunique()),
                      sponsor_date_rows=con.execute('SELECT count(*) FROM sponsor_date_needs').fetchone()[0],
                      entity_year_need_rows=con.execute('SELECT count(*) FROM entity_year_needs').fetchone()[0],
                      source_years=years,
                      by_year=con.execute('SELECT year(first_public_date),count(*) FROM targets GROUP BY 1 ORDER BY 1').fetchall())
    write_json(out/'authenticated_inputs.json', auth)
    write_json(out/'scope_counts.json', counts)
    return finish(out, 'B41_scope', counts=counts, status='SCOPED_ONLY',
                  acquisition_lookback='two_prior_fiscal_years; earlier carry beyond floor not acquired',
                  required_gaps='No availability or identity asserted by acquisition scope')


def finish(out: Path, kind: str, **kwargs) -> dict:
    manifest = dict(kind=kind, code_sha256=digest(Path(__file__)), utc=datetime.now(timezone.utc).isoformat(),
                    duckdb_memory_limit='2GiB', duckdb_threads=2, spill_allowed_bytes=0,
                    output_sha256={str(p.relative_to(out)): digest(p) for p in sorted(out.rglob('*')) if p.is_file()}, **kwargs)
    write_json(out/'manifest.json', manifest)
    return manifest


def verify(out: Path, kind: str | None = None) -> dict:
    manifest = json.loads((out/'manifest.json').read_text())
    if kind and manifest['kind'] != kind:
        raise ValueError('Wrong B41 stage')
    for name, expected in manifest['output_sha256'].items():
        if digest(out/name) != expected:
            raise ValueError('Cache hash mismatch: ' + name)
    return manifest


def official(url: str) -> bool:
    u = urllib.parse.urlsplit(url)
    return u.scheme == 'https' and any(u.hostname == d or (u.hostname or '').endswith('.'+d)
                                           for d in ('nih.gov', 'nsf.gov'))


class OfficialRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not official(newurl):
            raise ValueError('Redirect outside official sources: ' + newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_once(out: Path, key: str, url: str, filters: dict, limit: int = 30_000_000) -> dict:
    """One HTTP attempt, no retries. Cached errors are immutable cache hits too."""
    if not re.fullmatch(r'[a-z0-9_]+', key) or not official(url):
        raise ValueError('Unsafe cache key/nonofficial URL')
    metadata = out/(key+'.json')
    if metadata.exists():
        old = json.loads(metadata.read_text())
        if old['url'] != url or old['filters'] != filters:
            raise ValueError('Cache key reused for different query')
        if old.get('sha256') and digest(out/old['body_file']) != old['sha256']:
            raise ValueError('Raw cache mutated')
        return {**old, 'cache_hit': True}
    headers = {'User-Agent': 'B41 academic institutional-resource research; offline cached; one request per source-year',
               'Accept': '*/*'}
    started = time.monotonic()
    record = dict(url=url, filters=filters, request_headers=headers, requested_utc=datetime.now(timezone.utc).isoformat(),
                  pagination_state='unverified', cache_hit=False)
    try:
        context = ssl.create_default_context(cafile=certifi.where())
        opener = urllib.request.build_opener(OfficialRedirect(), urllib.request.HTTPSHandler(context=context))
        with opener.open(urllib.request.Request(url, headers=headers), timeout=25) as response:
            body = response.read(limit+1)
            record.update(http_status=response.status, final_url=response.url, response_headers=list(response.headers.items()))
            if len(body) > limit:
                raise ValueError('Source body exceeds bounded cache size')
            bodyfile = key+'.body'
            with (out/bodyfile).open('xb') as stream:
                stream.write(body)
            record.update(state='downloaded_unvalidated', body_file=bodyfile, bytes=len(body), sha256=digest(out/bodyfile))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        record.update(state='access_failed', error=repr(exc))
        if isinstance(exc, urllib.error.HTTPError):
            body = exc.read(limit)
            with (out/(key+'.error_body')).open('xb') as stream:
                stream.write(body)
            record.update(http_status=exc.code, response_headers=list(exc.headers.items()),
                          error_body_sha256=digest(out/(key+'.error_body')))
    record['seconds'] = time.monotonic()-started
    write_json(metadata, record)
    return record


def require_gate(gate: Path, pilot: Path) -> dict:
    verify(pilot, 'B41_acquisition')
    value = json.loads(gate.read_text())
    if value.get('verdict') != 'PASS_REAL_DATA_CHECKS' or not value.get('independent_reviewer') or value.get('pilot_manifest_sha256') != digest(pilot/'manifest.json'):
        raise ValueError('Independent real-data pilot gate absent/mismatched')
    return value


def acquire(scoped: Path, out: Path, full: bool = False, gate: Path | None = None, pilot: Path | None = None, access_evidence: Path | None = None) -> dict:
    sm = verify(scoped, 'B41_scope')
    if full:
        if gate is None or pilot is None:
            raise ValueError('Full acquisition requires independent pilot review')
        require_gate(gate, pilot)
    out = fresh(out, 'raw')
    if full:
        # Reuse independently pinned pilot bodies/metadata, never refetch its FY.
        for path in pilot.iterdir():
            if path.is_file() and path.name!='manifest.json':
                shutil.copy2(path,out/path.name)
    years = sm['counts']['source_years']
    chosen = years if full else [2006 if 2006 in years else years[0]]
    requests = []
    if access_evidence is not None:
        evidence = json.loads(access_evidence.read_text())
        if 'gaierror' not in evidence.get('error','') or not official(evidence['url']):
            raise ValueError('Not an evidenced official-source DNS failure')
        write_json(out/'prior_access_failure.json',evidence)
        return finish(out,'B41_acquisition',status='BLOCKED_DNS',requests=[evidence],
            access_evidence_sha256=digest(access_evidence),scope_manifest_sha256=digest(scoped/'manifest.json'),
            requested_years=chosen,unattempted_sources=['nih_frozen_awards','nih_lookup','nsf_herd'],
            source_facts=0,full_needed_years_complete=False)
    for key, url in [('nih_dictionary', DICT), ('nih_lookup', LOOKUP), ('herd_catalog', HERD)]:
        record = fetch_once(out, key, url, {})
        requests.append(record)
        # Global DNS failure: do not try other endpoints/years/CLI workarounds.
        if 'gaierror' in record.get('error', ''):
            return finish(out, 'B41_acquisition', status='BLOCKED_DNS', requests=requests,
                          scope_manifest_sha256=digest(scoped/'manifest.json'), requested_years=chosen,
                          unattempted_sources=['nih_frozen_awards','nsf_herd','remaining_metadata'],
                          source_facts=0, full_needed_years_complete=False)
    for year in chosen:
        filters = {**NIH_FILTERS, 'fy': year}
        requests.append(fetch_once(out, f'nih_{year}', NIH+'?'+urllib.parse.urlencode(filters), filters))
        # Official legacy NSF CSV links: save response as-is; wrong HTML/redirects
        # must fail zip/schema validation and never become numeric facts.
        url = f'https://www.nsf.gov/statistics/herd/data/csv/herd_{year}.csv.zip'
        requests.append(fetch_once(out, f'herd_{year}', url, {'source_fy': year, 'population': 'standard'}))
        if year >= 2012:
            url = f'https://www.nsf.gov/statistics/herd/data/csv/herd_{year}_short.csv.zip'
            requests.append(fetch_once(out, f'herd_{year}_short', url, {'source_fy': year, 'population': 'short'}))
        if any(r['state'] == 'access_failed' for r in requests[-3:]):
            break  # pilot source failures must be reviewed before scaling
    return finish(out, 'B41_acquisition', status='AWAITING_SCHEMA_AND_PILOT_REVIEW', requests=requests,
                  scope_manifest_sha256=digest(scoped/'manifest.json'), requested_years=chosen,
                  source_facts=0, full_needed_years_complete=False)


class Tables(HTMLParser):
    """Retain table, row, cell attributes and links; never flatten nested rollups."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.stack, self.links = [], [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and attrs.get('href'):
            self.links.append(attrs['href'])
        if tag == 'table':
            item = dict(attrs=attrs, rows=[])
            self.tables.append(item)
            self.stack.append(dict(table=item, row=None, cell=None))
        elif self.stack:
            state = self.stack[-1]
            if tag == 'tr':
                state['row'] = dict(attrs=attrs, cells=[])
                state['table']['rows'].append(state['row'])
            elif tag in ('td', 'th') and state['row'] is not None:
                state['cell'] = dict(attrs=attrs, text='', links=[])
                state['row']['cells'].append(state['cell'])
            elif tag == 'a' and state['cell'] is not None:
                state['cell']['links'].append(attrs)
            elif tag == 'br' and state['cell'] is not None:
                state['cell']['text'] += '\n'

    def handle_endtag(self, tag):
        if tag == 'table' and self.stack:
            self.stack.pop()
        elif self.stack and tag in ('td', 'th'):
            self.stack[-1]['cell'] = None
        elif self.stack and tag == 'tr':
            self.stack[-1]['row'] = None

    def handle_data(self, data):
        if self.stack and self.stack[-1]['cell'] is not None:
            self.stack[-1]['cell']['text'] += data


def number(raw, unit: str) -> tuple[float | None, str]:
    if unit not in ('USD', 'USD_thousands', 'awards'):
        raise ValueError('Unreviewed unit: '+unit)
    if raw is None or pd.isna(raw) or str(raw).strip().casefold() in ('', 'na', 'n/a', 'd', 's', '-', '--', '*', '.'):
        return None, 'unknown'
    text = re.sub(r'[$,\s]', '', str(raw))
    if not re.fullmatch(r'-?\d+(\.\d+)?', text):
        raise ValueError('Unclassified numeric flag: '+str(raw))
    value = float(text)
    if value < 0:
        raise ValueError('Negative expenditure/award value')
    if unit == 'awards' and not value.is_integer():
        raise ValueError('Noninteger award count')
    return value, 'confirmed_zero' if value == 0 else 'observed'


def pagination(pages: list[dict]) -> None:
    """Require explicit page/count evidence; a successful HTTP is insufficient."""
    if not pages:
        raise ValueError('No source pages')
    total = pages[0]['total_pages']
    if total < 1 or len(pages) != total or {p['page'] for p in pages} != set(range(1,total+1)):
        raise ValueError('Incomplete/duplicate pagination')
    if any(p['total_pages'] != total or not p.get('sha256') or p.get('state') != 'validated' for p in pages):
        raise ValueError('Unvalidated pagination')
    allkeys = [key for p in pages for key in p['row_keys']]
    if len(allkeys) != len(set(allkeys)):
        raise ValueError('Duplicate source row keys across pages')


def parse_nih(body: bytes, year: int, url: str, table_index: int, page_evidence: list[dict]) -> pd.DataFrame:
    """Explicit reviewed flat table selector prevents flat/grouped double counting.

    Unknown duplicate name/location rows remain raw, not summed. There is no
    inferred NIH IPF from row numbers, HTML orgid, similarity, or local keys.
    """
    pagination(page_evidence)
    parser = Tables(); parser.feed(body.decode('utf-8-sig', errors='strict'))
    if len(page_evidence)!=1 or page_evidence[0]['sha256'] != hashlib.sha256(body).hexdigest():
        raise ValueError('NIH page/body hash disagreement; replay each reviewed flat page separately')
    if not official(url) or urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).get('fy') != [str(year)]:
        raise ValueError('NIH requested fiscal year missing/mismatched')
    table = parser.tables[table_index]
    if any(t in str(table['attrs']).casefold() for t in ('group','system','parent','rollup')):
        raise ValueError('Grouped NIH table selected instead of flat direct entities')
    header = [' '.join(c['text'].split()).casefold() for c in table['rows'][0]['cells']]
    if header != ['organization','city','state','country','awards','funding']:
        raise ValueError('NIH schema/table selection requires review')
    rows = []
    rawhash = hashlib.sha256(body).hexdigest()
    for ordinal, row in enumerate(table['rows'][1:], 1):
        if len(row['cells']) != 6:
            raise ValueError('Nested/nonflat NIH row')
        values = [' '.join(c['text'].split()) for c in row['cells']]
        name, city, state, country, awards, funding = values
        if name.casefold() == 'total':
            continue
        attrs = ' '.join(str(x) for x in [table['attrs'], row['attrs']] + [c['attrs'] for c in row['cells']]).casefold()
        level = 'ambiguous_rollup' if any(t in attrs for t in ('parent','group','system','child','rollup')) else 'direct_organization'
        key = 'nih_local:'+hashlib.sha256(json.dumps(values[:4], ensure_ascii=False).encode()).hexdigest()[:24]
        base = dict(source='nih_frozen_awards', entity_key=key, source_fy=year,
                    source_period_start=f'{year-1}-10-01', source_period_end=f'{year}-09-30',
                    available_date=None, available_year=None, date_basis='unverified',
                    availability_evidence_url=None, vintage_state='historical_current_download_unverified',
                    revision_flag='possible_corrections', imputation_flag='not_reported', institution_level=level,
                    funding_source='NIH', field='all_reported', mechanism='all_selected_mechanisms',
                    arra_excluded=True, rollup='flat' if level=='direct_organization' else 'unresolved',
                    source_url=url, raw_sha256=rawhash, source_row_key=f'{year}:{table_index}:{ordinal}',
                    source_name=name, canonical_name=canonical(name), city=city, state=state, country=country,
                    nih_ipf=None, source_row_json=json.dumps(row, sort_keys=True))
        for metric, raw, unit in [('nih_funding', funding, 'USD'), ('nih_awards', awards, 'awards')]:
            value, value_state = number(raw, unit)
            rows.append(dict(base, metric=metric, value=value, reported_unit=unit, value_state=value_state))
    frame = pd.DataFrame(rows)
    if frame.empty:
        raise ValueError('Empty NIH table')
    duplicated = frame.duplicated(['entity_key','source_fy','metric'], keep=False)
    frame.loc[duplicated, 'institution_level'] = 'ambiguous_duplicate_source_rows'
    frame.loc[duplicated, 'rollup'] = 'unresolved'
    expected = {r['source_row_key'] for r in rows}
    if expected != {k for p in page_evidence for k in p['row_keys']}:
        raise ValueError('Parsed rows disagree with reviewed pagination keys')
    return frame


def parse_herd_zip(body: bytes, schema: dict, year: int, url: str) -> pd.DataFrame:
    """Reviewed year-specific mapping, no guessed medical/total/funder columns.

    Mapping contains CSV member, name/id fields, metrics, documented units,
    institution boundary and units/dictionary URLs+hashes. Unmapped headers and
    raw rows are retained. ZIP safety limits exclude accidental huge extraction.
    """
    for required in ('member','name_column','id_column','metrics','dictionary_url','dictionary_sha256','institution_level'):
        if not schema.get(required):
            raise ValueError('Missing HERD schema evidence: '+required)
    if not official(schema['dictionary_url']):
        raise ValueError('HERD dictionary must be official')
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        info = archive.getinfo(schema['member'])
        if info.file_size > 80_000_000 or len(archive.infolist()) > 100:
            raise ValueError('Unbounded HERD archive')
        data = archive.read(info).decode(schema.get('encoding','utf-8-sig'))
    reader = csv.DictReader(io.StringIO(data))
    rows = []
    for ordinal, row in enumerate(reader, 2):
        if schema.get('year_column') and int(row[schema['year_column']]) != year:
            raise ValueError('HERD year mismatch')
        name, orgid = row[schema['name_column']], row[schema['id_column']]
        if not name.strip() or not orgid.strip():
            raise ValueError('Missing HERD institution identity')
        for metric, spec in schema['metrics'].items():
            if not metric.startswith('herd_') or spec.get('field') is None or spec.get('funding_source') is None:
                raise ValueError('HERD metric needs separate field/funding-source definition')
            value, state = number(row[spec['column']], spec['unit'])
            rows.append(dict(source='nsf_herd' if year>=2010 else 'nsf_academic_rd',
                entity_key='nsf_local:'+orgid, source_fy=year,
                source_period_start=row.get(schema.get('period_start_column','')),
                source_period_end=row.get(schema.get('period_end_column','')),
                metric=metric, value=value, reported_unit=spec['unit'], value_state=state,
                available_date=None, available_year=None, date_basis='unverified', availability_evidence_url=None,
                vintage_state='historical_current_download_unverified', revision_flag='current_revised_history_possible',
                imputation_flag=row.get(spec.get('imputation_column',''), 'not_reported'),
                institution_level=schema['institution_level'], funding_source=spec['funding_source'], field=spec['field'],
                mechanism='not_applicable', arra_excluded=None, rollup=schema.get('rollup','institution_reported_boundary'),
                source_url=url, raw_sha256=hashlib.sha256(body).hexdigest(), source_row_key=f'{year}:{schema["member"]}:{ordinal}',
                source_name=name, canonical_name=canonical(name), city=row.get(schema.get('city_column','')),
                state=row.get(schema.get('state_column','')), country='UNITED STATES', nih_ipf=None,
                source_row_json=json.dumps(row, sort_keys=True), dictionary_url=schema['dictionary_url'],
                dictionary_sha256=schema['dictionary_sha256']))
    frame = pd.DataFrame(rows)
    if frame.empty or frame.duplicated(['entity_key','source_fy','metric']).any():
        raise ValueError('Empty/duplicate HERD institution-metric rows; review boundaries/populations')
    return frame


def candidates(names: pd.DataFrame, entities: pd.DataFrame, limit: int = 3) -> pd.DataFrame:
    """Bounded inverted-token retrieval; all hits await evidence, including exact."""
    records, index, exact_index = [], {}, {}
    catalog = entities.drop_duplicates(['entity_key','canonical_name']).to_dict('records')
    for i, e in enumerate(catalog):
        exact_index.setdefault(e['canonical_name'], set()).add(i)
        for token in set(e['canonical_name'].split()):
            if len(token)>2 and token not in ('the','and','university','hospital','center','institute','medical'):
                index.setdefault(token,set()).add(i)
    for raw in names.raw_name.drop_duplicates():
        key = canonical(raw)
        pool = set(exact_index.get(key, set()))
        for token in key.split():
            pool.update(index.get(token,set()))
        exact = [i for i in pool if catalog[i]['canonical_name']==key]
        ranked = sorted(pool, key=lambda i:(-difflib.SequenceMatcher(None,key,catalog[i]['canonical_name']).ratio(), catalog[i]['entity_key']))
        for i in sorted(set(exact)) + [i for i in ranked if i not in exact][:limit]:
            e = catalog[i]
            records.append(dict(raw_name=raw, canonical_name=key, candidate_entity_key=e['entity_key'],
                candidate_source_name=e['source_name'], candidate_level=e['institution_level'],
                similarity=difflib.SequenceMatcher(None,key,e['canonical_name']).ratio(),
                retrieval_method='normalized_exact_candidate' if i in exact else 'token_similarity_candidate',
                relationship_state='needs_evidence', evidence_url=None))
    return pd.DataFrame(records, columns=['raw_name','canonical_name','candidate_entity_key','candidate_source_name',
        'candidate_level','similarity','retrieval_method','relationship_state','evidence_url'])


def validate_matches(matches: pd.DataFrame) -> None:
    if matches.duplicated(['source','raw_name','entity_key','valid_from','valid_to']).any():
        raise ValueError('Duplicate reviewed match')
    for m in matches.to_dict('records'):
        if m['relationship_state'] == 'verified':
            if m['match_method'] in ('fuzzy','similarity','normalized_exact_candidate') or not m['evidence_url'] or not m['evidence_sha256']:
                raise ValueError('Identity cannot self-verify from name similarity')
            if not m.get('source') or not m['valid_from'] or not m['valid_to']:
                raise ValueError('Verified historical identity needs relationship validity interval')
            if m['institution_level'] in ('ambiguous_rollup','ambiguous_duplicate_source_rows','unknown'):
                raise ValueError('Unresolved institution level')
    verified = matches[matches.relationship_state.eq('verified')].copy()
    for _, group in verified.groupby(['raw_name','source'] if 'source' in verified else ['raw_name'],dropna=False):
        intervals=sorted((pd.Timestamp(r.valid_from),pd.Timestamp(r.valid_to)) for r in group.itertuples())
        if any(b[0] <= a[1] for a,b in zip(intervals,intervals[1:])):
            raise ValueError('Overlapping/colliding verified alias intervals')


def set_availability(facts: pd.DataFrame, releases: pd.DataFrame) -> pd.DataFrame:
    """Assign publication evidence, never FY-as-date or page Last-Modified-as-release."""
    keys=['source','source_fy']
    if releases.duplicated(keys).any():
        raise ValueError('Ambiguous release record')
    additions=['available_date','available_year','date_basis','availability_evidence_url']
    merged=facts.drop(columns=additions).merge(releases[keys+additions], on=keys, how='left', validate='many_to_one')
    for row in merged.to_dict('records'):
        basis=row['date_basis']
        if basis in ('documented_exact_release','annual_release_policy'):
            if pd.isna(row['available_date']) or not row['availability_evidence_url'] or pd.isna(row['available_year']):
                raise ValueError('Release evidence incomplete')
            d=pd.Timestamp(row['available_date'])
            if d.year!=int(row['available_year']):
                raise ValueError('Release year/date mismatch')
            if basis=='annual_release_policy' and (d.month,d.day)!=(12,31):
                raise ValueError('Annual policy must use latest possible date bound')
            if row['source']=='nih_frozen_awards' and d<=pd.Timestamp(f'{row["source_fy"]}-09-30'):
                raise ValueError('NIH release precedes completed FY')
    return merged


def dated_join(targets: pd.DataFrame, matches: pd.DataFrame, facts: pd.DataFrame,
               affiliations: pd.DataFrame, policy: str = 'strict') -> pd.DataFrame:
    """DuckDB dated left joins, complete trial retention, separate family channels.

    Long features contain at least one row per target/channel even with no fact.
    Strict requires proven original vintage AND exact release, excludes current
    historical revisions. Policy allows flagged revised values and schedule bounds.
    No sums are performed, hence hospital and university values cannot doublecount.
    """
    if policy not in ('strict','annual_release_policy'):
        raise ValueError(policy)
    if targets.nct_id.duplicated().any() or targets[KEYS].isna().any().any():
        raise ValueError('Duplicate/missing target key')
    validate_matches(matches)
    if affiliations.duplicated(AFFILIATION_COLUMNS).any():
        raise ValueError('Duplicate affiliation row')
    if not set(FACT_COLUMNS).issubset(facts.columns):
        raise ValueError('Incomplete source-fact lineage')
    for row in facts.to_dict('records'):
        if row['reported_unit'] not in ('USD','USD_thousands','awards'):
            raise ValueError('Unreviewed fact unit')
        value, state = number(row['value'],row['reported_unit'])
        if state != row['value_state']:
            raise ValueError('Fact missing/zero/value state mismatch')
        if row['metric']=='nih_funding' and row['reported_unit']!='USD':
            raise ValueError('NIH funding unit mismatch')
        if row['metric']=='nih_awards' and row['reported_unit']!='awards':
            raise ValueError('NIH award count unit mismatch')
    # Ambiguous/duplicate facts excluded, never silently chosen by row order.
    f = facts.copy()
    f['eligible_entity'] = ~f.institution_level.isin(['ambiguous_rollup','ambiguous_duplicate_source_rows','unknown'])
    dup = f.duplicated(['source','entity_key','source_fy','metric'],keep=False)
    f.loc[dup,'eligible_entity'] = False
    with connect() as con:
        con.register('targets', targets[PROJECTION]); con.register('matches', matches)
        con.register('facts', f); con.register('affiliations', affiliations)
        con.execute("""CREATE TABLE links AS
            SELECT t.*, 'direct' channel, m.entity_key resource_entity_key, m.source resource_source,
                m.match_method, m.relationship_state affiliation_assumption
            FROM targets t LEFT JOIN matches m ON t.lead_sponsor_name=m.raw_name
                AND m.relationship_state='verified'
                AND t.first_public_date::DATE BETWEEN TRY_CAST(m.valid_from AS DATE) AND TRY_CAST(m.valid_to AS DATE)
            UNION ALL
            SELECT t.*, CASE WHEN a.relationship_state='verified' THEN 'university_family'
                ELSE 'assumed_university_family' END channel, a.family_entity_key resource_entity_key, NULL resource_source,
                'affiliation' match_method, a.relationship_state affiliation_assumption
            FROM targets t JOIN affiliations a ON t.lead_sponsor_name=a.raw_name
                AND (a.relationship_state='assumed' OR (a.relationship_state='verified'
                AND a.evidence_url IS NOT NULL AND a.evidence_sha256 IS NOT NULL
                AND t.first_public_date::DATE BETWEEN TRY_CAST(a.valid_from AS DATE) AND TRY_CAST(a.valid_to AS DATE)))""")
        strict = "f.date_basis='documented_exact_release' AND f.vintage_state='original_vintage_verified' AND l.channel!='assumed_university_family'" if policy=='strict' else "f.date_basis IN ('documented_exact_release','annual_release_policy')"
        result=con.execute(f"""SELECT l.*, f.* EXCLUDE(entity_key,eligible_entity),
                CASE WHEN f.value IS NOT NULL THEN f.value_state
                     WHEN f.entity_key IS NOT NULL THEN 'unknown'
                     WHEN l.resource_entity_key IS NULL THEN 'unmatched'
                     ELSE 'no_eligible_fact' END resource_state,
                year(l.first_public_date)-f.source_fy source_age_years, '{policy}' feature_policy
            FROM links l LEFT JOIN facts f ON l.resource_entity_key=f.entity_key
                AND (l.resource_source IS NULL OR f.source=l.resource_source) AND f.eligible_entity AND {strict}
                AND TRY_CAST(f.available_date AS DATE)<l.first_public_date::DATE
                AND (TRY_CAST(f.source_period_end AS DATE) IS NULL OR TRY_CAST(f.source_period_end AS DATE)<l.first_public_date::DATE)
                AND f.source_fy<year(l.first_public_date)
            QUALIFY row_number() OVER (PARTITION BY l.nct_id,l.channel,l.resource_entity_key,f.source,f.metric
                ORDER BY f.source_fy DESC, TRY_CAST(f.available_date AS DATE) DESC)=1
            ORDER BY l.nct_id,l.channel,f.source,f.metric""").df()
    if set(result.nct_id)!=set(targets.nct_id):
        raise ValueError('Target retention violated')
    return result


def empty_facts() -> pd.DataFrame:
    return pd.DataFrame({c:pd.Series(dtype='float64' if c in ('value','source_fy','available_year') else 'object') for c in FACT_COLUMNS})


def blocked_replay(scoped: Path, cache: Path, out: Path) -> dict:
    """Real key replay only. No numeric source rows invented when acquisition fails."""
    sm=verify(scoped,'B41_scope'); cm=verify(cache,'B41_acquisition')
    if cm['scope_manifest_sha256']!=digest(scoped/'manifest.json'):
        raise ValueError('Wrong acquisition scope')
    if not cm['status'].startswith('BLOCKED'):
        raise ValueError('Blocked replay only accepts evidenced source-access blocker')
    out=fresh(out,'processed')
    targets=pd.read_parquet(scoped/'target_keys.parquet')
    names=pd.read_parquet(scoped/'sponsor_scope.parquet')
    matches=pd.DataFrame(columns=MATCH_COLUMNS)
    affiliations=pd.DataFrame(columns=AFFILIATION_COLUMNS)
    facts=empty_facts()
    facts.to_parquet(out/'nih_entity_year_facts.parquet',index=False)
    facts.to_parquet(out/'herd_entity_year_facts.parquet',index=False)
    matches.to_parquet(out/'identity_matches.parquet',index=False)
    affiliations.to_parquet(out/'affiliations.parquet',index=False)
    names.assign(review_state='access_failed_source_catalog',candidate_entity_key=None).to_parquet(out/'identity_review.parquet',index=False)
    for policy in ('strict','annual_release_policy'):
        features=dated_join(targets,matches,facts,affiliations,policy)
        features['resource_state']='access_failed'  # source failure, never confirmed zero/nonfunded
        features.to_parquet(out/(policy+'_trial_features.parquet'),index=False)
        funnel=features.groupby(['lead_sponsor_class','phase_category','channel','resource_state'],dropna=False).size().reset_index(name='rows')
        funnel.to_parquet(out/(policy+'_coverage_funnel.parquet'),index=False)
        features.assign(prediction_year=pd.to_datetime(features.first_public_date).dt.year,
            match_type='unreviewed_source_access_failed',availability_basis='unverified',affiliation_assumption='unknown').groupby(
            ['prediction_year','lead_sponsor_class','phase_category','match_type','affiliation_assumption','availability_basis','resource_state'],
            dropna=False).size().reset_index(name='rows').to_parquet(out/(policy+'_coverage_funnel_by_year.parquet'),index=False)
    return finish(out,'B41_blocked_key_replay',status='BLOCKED/PARTIAL',target_rows=len(targets),
        numeric_source_feature_rows=0,source_facts=0,identity_verified=0,
        scope_manifest_sha256=digest(scoped/'manifest.json'),raw_manifest_sha256=digest(cache/'manifest.json'),
        baseline_reference={'path':str(TARGET.relative_to(ROOT)),'sha256':digest(TARGET),'inherited_columns_unchanged':True},
        note='Key-only resource sidecars; baseline design/sponsor/labels untouched; not an acquisition or resource-feature pass')



def inspect_cache(cache: Path, out: Path) -> dict:
    """Offline inventory with table attributes/headers and safe ZIP CSV headers."""
    manifest=verify(cache,'B41_acquisition')
    out=fresh(out,'processed'); inventory=[]
    for path in sorted(cache.glob('*.json')):
        if path.name=='manifest.json': continue
        metadata=json.loads(path.read_text())
        if not metadata.get('body_file'): continue
        body=(cache/metadata['body_file']).read_bytes()
        item=dict(cache_key=path.stem,url=metadata['url'],sha256=metadata['sha256'],bytes=len(body))
        if zipfile.is_zipfile(io.BytesIO(body)):
            with zipfile.ZipFile(io.BytesIO(body)) as archive:
                item['members']=[dict(name=i.filename,bytes=i.file_size) for i in archive.infolist()]
                item['csv_headers']={i.filename:archive.open(i).read(65536).decode('utf-8-sig',errors='replace').splitlines()[:2]
                    for i in archive.infolist() if i.filename.lower().endswith('.csv') and i.file_size<=80_000_000}
        else:
            parser=Tables(); parser.feed(body.decode('utf-8-sig',errors='replace'))
            item['tables']=[dict(index=i,attrs=t['attrs'],rows=len(t['rows']),
                headers=[c['text'] for c in t['rows'][0]['cells']] if t['rows'] else [],
                first_row=t['rows'][1] if len(t['rows'])>1 else None) for i,t in enumerate(parser.tables)]
            item['official_links']=[urllib.parse.urljoin(metadata['url'],link) for link in parser.links
                if official(urllib.parse.urljoin(metadata['url'],link))]
        inventory.append(item)
    write_json(out/'source_schema_inventory.json',inventory)
    return finish(out,'B41_cache_inventory',status='SCHEMA_REVIEW_REQUIRED',raw_manifest_sha256=digest(cache/'manifest.json'),
        downloaded_sources=len(inventory),source_facts=0)


def review_evidence(review: dict, cache: Path) -> dict:
    """Authenticate every cited document; a URL/string alone is insufficient."""
    documents={}
    for item in review.get('evidence_documents',[]):
        path=cache/item['body_file']
        if path.resolve().parent!=cache.resolve() or digest(path)!=item['sha256']:
            raise ValueError('Evidence body/path/hash mismatch')
        documents[item['url']]=item['sha256']
    return documents


def clean(cache: Path, reviewfile: Path, out: Path) -> dict:
    """Replay downloaded bytes using prospective, explicit schema/identity review.

    Review JSON records cache_key, NIH table_index/page_evidence or HERD schema,
    optional releases, identity_matches and affiliations. Official evidence body
    hashes must resolve locally. Cleaning does not automatically accept a source.
    """
    cm=verify(cache,'B41_acquisition')
    review=json.loads(reviewfile.read_text())
    if review.get('raw_manifest_sha256')!=digest(cache/'manifest.json') or not review.get('reviewer'):
        raise ValueError('Raw-pinned source review missing')
    docs=review_evidence(review,cache)
    parts=[]
    for item in review.get('sources',[]):
        metadata=json.loads((cache/(item['cache_key']+'.json')).read_text())
        if metadata.get('state')!='downloaded_unvalidated':
            raise ValueError('Source acquisition not successful')
        body=(cache/metadata['body_file']).read_bytes()
        if item['kind']=='nih_frozen_awards':
            part=parse_nih(body,item['source_fy'],metadata['url'],item['table_index'],item['page_evidence'])
        elif item['kind']=='nsf_herd':
            schema=item['schema']
            if docs.get(schema['dictionary_url'])!=schema['dictionary_sha256']:
                raise ValueError('HERD dictionary bytes not authenticated')
            part=parse_herd_zip(body,schema,item['source_fy'],metadata['url'])
        else: raise ValueError('Unknown source kind')
        parts.append(part)
    if not parts: raise ValueError('No real source rows reviewed; cannot clean an empty acquisition')
    facts=pd.concat(parts,ignore_index=True)
    releases=pd.DataFrame(review.get('releases',[]))
    if len(releases):
        for row in releases.to_dict('records'):
            if docs.get(row['availability_evidence_url'])!=row.get('evidence_sha256'):
                raise ValueError('Release evidence bytes not authenticated')
        facts=set_availability(facts,releases)
    # A current historical download NEVER upgrades itself to original vintage.
    matches=pd.DataFrame(review.get('identity_matches',[]),columns=MATCH_COLUMNS)
    validate_matches(matches)
    for row in matches[matches.relationship_state.eq('verified')].to_dict('records'):
        if docs.get(row['evidence_url'])!=row['evidence_sha256']:
            raise ValueError('Identity evidence bytes not authenticated')
        observed=facts[facts.entity_key.eq(row['entity_key']) & facts.source.eq(row['source'])]
        if observed.empty or set(observed.institution_level)-{row['institution_level']}:
            raise ValueError('Reviewed identity not in source catalog or institution level disagrees')
    affiliates=pd.DataFrame(review.get('affiliations',[]),columns=AFFILIATION_COLUMNS)
    for row in affiliates[affiliates.relationship_state.eq('verified')].to_dict('records'):
        if docs.get(row['evidence_url'])!=row['evidence_sha256'] or not row['valid_from'] or not row['valid_to']:
            raise ValueError('Affiliation evidence/validity not authenticated')
    out=fresh(out,'processed')
    for source,filename in [('nih_frozen_awards','nih_entity_year_facts.parquet'),('nsf','herd_entity_year_facts.parquet')]:
        subset=facts[facts.source.eq(source)] if source!='nsf' else facts[facts.source.str.startswith('nsf_')]
        subset.to_parquet(out/filename,index=False)
    entities=facts[['source','entity_key','source_name','canonical_name','institution_level','nih_ipf']].drop_duplicates()
    entities.to_parquet(out/'source_entities.parquet',index=False)
    matches.to_parquet(out/'identity_matches.parquet',index=False)
    affiliates.to_parquet(out/'affiliations.parquet',index=False)
    write_json(out/'review.json',review)
    return finish(out,'B41_clean_facts',status='AWAITING_INDEPENDENT_SOURCE_REVIEW',source_facts=len(facts),
        raw_manifest_sha256=digest(cache/'manifest.json'),scope_manifest_sha256=cm['scope_manifest_sha256'],
        reviewed_schema_sha256=digest(reviewfile),numeric_source_feature_rows=None)


def replay(scoped: Path, factdir: Path, out: Path) -> dict:
    sm=verify(scoped,'B41_scope'); fm=verify(factdir,'B41_clean_facts')
    if fm['scope_manifest_sha256']!=digest(scoped/'manifest.json'):
        raise ValueError('Source fact scope mismatch')
    targets=pd.read_parquet(scoped/'target_keys.parquet')
    names=pd.read_parquet(scoped/'sponsor_scope.parquet')
    matches=pd.read_parquet(factdir/'identity_matches.parquet')
    affiliations=pd.read_parquet(factdir/'affiliations.parquet')
    facts=pd.concat([pd.read_parquet(factdir/name) for name in ['nih_entity_year_facts.parquet','herd_entity_year_facts.parquet']],ignore_index=True)
    entities=pd.read_parquet(factdir/'source_entities.parquet')
    out=fresh(out,'processed')
    candidates(names,entities).to_parquet(out/'identity_review.parquet',index=False)
    counts={}
    for policy in ('strict','annual_release_policy'):
        features=dated_join(targets,matches,facts,affiliations,policy)
        features.to_parquet(out/(policy+'_trial_features.parquet'),index=False)
        observed=features[features.value.notna()]
        counts[policy]=dict(target_rows=features.nct_id.nunique(),numeric_feature_rows=len(observed),
            trials_with_any_numeric_feature=observed.nct_id.nunique(),source_facts=len(facts))
        features.assign(prediction_year=pd.to_datetime(features.first_public_date).dt.year).groupby(
            ['prediction_year','lead_sponsor_class','phase_category','match_method','affiliation_assumption',
            'date_basis','resource_state','channel','source','metric'],dropna=False).agg(
                feature_rows=('nct_id','size'),distinct_trials=('nct_id','nunique')).reset_index().to_parquet(
                    out/(policy+'_coverage_funnel_by_year.parquet'),index=False)
    return finish(out,'B41_resource_replay',status='AWAITING_INDEPENDENT_REVIEW',counts=counts,
        scope_manifest_sha256=digest(scoped/'manifest.json'),fact_manifest_sha256=digest(factdir/'manifest.json'),
        baseline_reference={'path':str(TARGET.relative_to(ROOT)),'sha256':digest(TARGET),'inherited_columns_unchanged':True})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['scope','acquire-pilot','acquire-full','inspect-cache','clean','replay','blocked-replay'])
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--scope',type=Path)
    parser.add_argument('--cache',type=Path)
    parser.add_argument('--gate',type=Path)
    parser.add_argument('--pilot',type=Path)
    parser.add_argument('--access-evidence',type=Path)
    parser.add_argument('--review',type=Path)
    parser.add_argument('--facts',type=Path)
    args=parser.parse_args()
    started=time.monotonic()
    if args.stage=='scope': result=scope(args.out)
    elif args.stage.startswith('acquire'):
        if not args.scope: parser.error('--scope required')
        result=acquire(args.scope,args.out,args.stage=='acquire-full',args.gate,args.pilot,args.access_evidence)
    elif args.stage=='inspect-cache':
        if not args.cache: parser.error('--cache required')
        result=inspect_cache(args.cache,args.out)
    elif args.stage=='clean':
        if not args.cache or not args.review: parser.error('--cache and --review required')
        result=clean(args.cache,args.review,args.out)
    elif args.stage=='replay':
        if not args.scope or not args.facts: parser.error('--scope and --facts required')
        result=replay(args.scope,args.facts,args.out)
    else:
        if not args.scope or not args.cache: parser.error('--scope and --cache required')
        result=blocked_replay(args.scope,args.cache,args.out)
    print(json.dumps({'kind':result['kind'],'status':result['status'],'seconds':time.monotonic()-started,'out':str(args.out)}))
    return 2 if result['status'].startswith('BLOCKED') else 0


if __name__=='__main__':
    raise SystemExit(main())
