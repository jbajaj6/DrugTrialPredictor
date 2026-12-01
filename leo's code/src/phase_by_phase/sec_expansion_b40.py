"""B40: scoped SEC acquisition, dated facts and frozen completion ablations.

Only development inputs are permitted. Identity candidates are never upgraded
by suffix removal. The source gate is an external coordinator decision.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import resource
import ssl
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

for _env in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
             'VECLIB_MAXIMUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_env] = '2'

import certifi
import duckdb
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits
from . import broad_completion_finance_b38 as old
from . import sec_finance_b36 as pilot

b = old.b
ROOT = old.ROOT
BASE = ROOT / 'data/processed/b38_features_2026-11-27_v1'
BASE_MODELS = ROOT / 'data/processed/b38_full_2026-11-27_v1'
KEYS = old.KEYS
CONCEPTS = old.CONCEPTS
COVERAGE = ('sec_mapped',) + tuple('sec_observed_' + c for c in CONCEPTS)
VALUES = tuple('sec_signedlog1p_' + c for c in CONCEPTS) + tuple('sec_age_days_' + c for c in CONCEPTS) + ('sec_cash_assets', 'sec_rd_assets')
GROUPS = {'design+sponsor': b.DESIGN + b.SPONSOR,
          'design+sponsor+seccoverage': b.DESIGN + b.SPONSOR + COVERAGE,
          'design+sponsor+secvalues': b.DESIGN + b.SPONSOR + COVERAGE + VALUES}
MODELS = ('random_forest', 'hist_gradient_boosting')
POLICY = {**old.POLICY, 'experiment': 'B40_expanded_SEC_frozen_development',
          'identity': 'exact_unique_official_names_or_documented_alias_only; no_parent_inference',
          'finance': 'us-gaap_USD; instant_10K_10Q; annual_10K_300_400days; filed_strict_before_checkpoint',
          'ratios': 'positive_assets_same_currency_same_period_end; annual_RD_to_endpoint_assets',
          'comparison': 'B38_exact_baseline_vs_coverage_vs_values_both_RF1000_HGB200',
          'duckdb_memory': '2GiB', 'spill': False,
          'identity_revision': 'B40_coordinator_repair2_dated_windows_reviewed_aliases',
          'candidate_policy': 'exact_suffix_rare_token_acronym_top6; candidates_are_not_proof'}
FACT_COLUMNS = ['cik', 'namespace', 'concept', 'unit', 'start', 'end', 'filed',
                'accn', 'form', 'value', 'duration_days', 'period_kind', 'eligible', 'reason', 'fy', 'fp']
NAME_URL = 'https://www.sec.gov/Archives/edgar/cik-lookup-data.txt'
AGENT = 'LeoSusser-CIS545AcademicResearch lsusser@wharton.upenn.edu'


def dump(path: Path, value) -> None:
    b.write_json(path, value)


def sha(path: Path) -> str:
    return b.digest(path)


def fresh(path: Path, area='processed') -> None:
    if path.resolve().parent != (ROOT / 'data' / area).resolve() or not path.name.startswith('b40_'):
        raise ValueError('Only fresh ignored local b40_* output paths permitted')
    path.mkdir(exist_ok=False)


def connect():
    con = duckdb.connect()
    con.execute("SET memory_limit='2GiB'")
    con.execute('SET threads=2')
    con.execute("SET max_temp_directory_size='0B'")
    return con


def finish(out: Path, kind: str, **meta) -> dict:
    m = {'kind': kind, 'code_sha256': sha(Path(__file__)), 'policy': POLICY, **meta,
         'output_sha256': {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*'))
                           if p.is_file() and p != out / 'manifest.json'}}
    dump(out / 'manifest.json', m)
    return m


def verify(out: Path, kind: str) -> dict:
    m = json.loads((out / 'manifest.json').read_text())
    if m['kind'] != kind or m['policy'] != POLICY or m['code_sha256'] != sha(Path(__file__)):
        raise ValueError('B40 cache kind/code/policy mismatch')
    for name, digest in m['output_sha256'].items():
        old.checked(out / name, digest)
    return m


def authenticate() -> dict:
    """Hash frozen proposal and original B38 lineage before any row reads."""
    pins = json.loads((ROOT / 'harness/NIH_SEC_EXPANSION_2026-11-30.json').read_text())
    hashes = {name: old.checked(ROOT / name, digest) for name, digest in pins['baseline']['sha256'].items()}
    auth = old.authenticate()
    fm = old.verify(BASE, 'B38_features')
    mm = json.loads((BASE_MODELS / 'manifest.json').read_text())
    if fm['authenticated'] != auth or mm['authenticated'] != auth or mm['feature_manifest_sha256'] != sha(BASE / 'manifest.json'):
        raise ValueError('B38 original lineage mismatch')
    old.checked(ROOT / 'src/phase_by_phase/broad_completion_finance_b38.py', fm['code_sha256'])
    for name in ['freeze.json', 'validation_predictions.parquet'] + [
            f'{y}_{model}_design_sponsor/{file}' for y in b.YEARS for model in MODELS
            for file in ('training_keys.parquet', 'predictions.parquet', 'model.joblib')]:
        hashes[str(BASE_MODELS / name)] = old.checked(BASE_MODELS / name, mm['output_sha256'][name])
    return {'baseline': hashes, 'original': auth, 'proposal_sha256': sha(ROOT / 'harness/NIH_SEC_EXPANSION_2026-11-30.json')}


def name_key(value) -> str:
    return ' '.join(value.strip().casefold().split()) if isinstance(value, str) else ''


def candidate_key(value) -> str:
    """Candidate generation ONLY; does not prove identity."""
    value = re.sub(r'[^a-z0-9 ]', ' ', name_key(value))
    words = value.split()
    while words and words[-1] in {'inc', 'incorporated', 'corp', 'corporation', 'ltd', 'limited', 'llc', 'plc', 'co', 'company'}:
        words.pop()
    return ' '.join(words)


def make_scope(targets: pd.DataFrame, con) -> tuple[pd.DataFrame, pd.DataFrame]:
    if targets.duplicated(KEYS).any() or targets.nct_id.duplicated().any() or targets[KEYS].isna().any().any():
        raise ValueError('Target key collision/missing')
    targets = targets.copy()
    targets['normalized_name'] = targets.raw_name.map(name_key)
    con.register('scope_targets', targets)
    scope = con.execute('''SELECT raw_name, normalized_name, count(*) AS trial_count,
        count(*) FILTER (WHERE lead_sponsor_class='INDUSTRY') AS industry_trial_count,
        list(DISTINCT year(first_public_date) ORDER BY year(first_public_date)) AS checkpoint_years,
        min(first_public_date) AS min_checkpoint, max(first_public_date) AS max_checkpoint,
        list(DISTINCT lead_sponsor_class ORDER BY lead_sponsor_class) AS classifier_scope
        FROM scope_targets GROUP BY raw_name, normalized_name ORDER BY trial_count DESC, raw_name''').df()
    needs = con.execute('''SELECT raw_name, normalized_name, year(first_public_date)::INTEGER AS checkpoint_year,
        count(*) AS trial_count, min(first_public_date) AS min_checkpoint, max(first_public_date) AS max_checkpoint
        FROM scope_targets GROUP BY raw_name, normalized_name, checkpoint_year ORDER BY raw_name, checkpoint_year''').df()
    return scope, needs


def scope_stage(out: Path) -> dict:
    started = time.monotonic()
    auth = authenticate()
    fresh(out)
    with connect() as con:
        # Parquet projections and exact-key semijoin: no labels used to scope sources.
        con.execute(f'''CREATE TABLE targets AS SELECT f.nct_id, f.first_public_nct_version,
            f.first_public_date, d.lead_sponsor_name AS raw_name, f.lead_sponsor_class
            FROM read_parquet({b.quote(BASE/'feature_rows.parquet')}) f
            JOIN read_parquet({b.quote(b.B12/'first_public_design_summary.parquet')}) d
            ON f.nct_id=d.nct_id AND f.first_public_nct_version=d.first_public_nct_version
            AND f.first_public_date=d.first_public_date''')
        targets = con.execute('SELECT * FROM targets ORDER BY nct_id').df()
        scope, needs = make_scope(targets, con)
        if len(targets) != 112938 or len(scope) != 12687 or int(scope.industry_trial_count.sum()) != 45957 or int((scope.industry_trial_count > 0).sum()) != 4356:
            raise ValueError('Frozen sponsor scope mismatch')
        targets['normalized_name'] = targets.raw_name.map(name_key)
        targets.to_parquet(out / 'targets.parquet', index=False)
        scope.to_parquet(out / 'sponsor_scope.parquet', index=False)
        needs.to_parquet(out / 'company_year_needed_unresolved.parquet', index=False)
        dump(out / 'query_plan.json', {'scope_projection': con.execute(f"EXPLAIN SELECT nct_id,first_public_date,lead_sponsor_class FROM read_parquet({b.quote(BASE/'feature_rows.parquet')}) WHERE first_public_date<DATE '2020-01-01'").fetchall(), 'memory_limit': '2GiB', 'threads': 2, 'spill_bytes': 0})
    dump(out / 'authenticated_inputs.json', auth)
    return finish(out, 'B40_scope', authenticated=auth, rows=len(targets), names=len(scope), industry_rows=45957,
                  industry_names=4356, seconds=time.monotonic()-started, peak_rss_bytes=peak_rss())


def peak_rss() -> int:
    n = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(n if sys.platform == 'darwin' else n * 1024)


class AccessStopped(RuntimeError):
    pass


class SECClient:
    """Serial identified verified-TLS requests; durable cache, at most 2/sec."""
    def __init__(self, cache: Path):
        if cache.resolve().parent != (ROOT / 'data/raw').resolve() or not cache.name.startswith('b40_'):
            raise ValueError('Require own local b40 raw cache')
        cache.mkdir(exist_ok=True)
        self.cache = cache
        self.last = 0.0
        self.stats = {'requests': 0, 'cache_hits': 0, 'input_bytes': 0, 'output_bytes': 0}
        self.stopped = (cache / 'ACCESS_STOP.json').exists()

    def get(self, url: str) -> tuple[bytes, dict]:
        if urlparse(url).scheme != 'https' or urlparse(url).hostname not in {'www.sec.gov', 'data.sec.gov'}:
            raise ValueError('Only official HTTPS SEC endpoints')
        key = hashlib.sha256(url.encode()).hexdigest()
        dest = self.cache / (key + '.body')
        metadata = self.cache / (key + '.json')
        if metadata.exists():
            m = json.loads(metadata.read_text())
            if dest.exists() and sha(dest) == m['sha256'] and m['url'] == url:
                self.stats['cache_hits'] += 1
                return dest.read_bytes(), m
            raise ValueError('Corrupt SEC cache')
        if self.stopped:
            raise AccessStopped('Source access previously stopped; no automatic retry')
        attempts = []
        for attempt in range(2):
            time.sleep(max(0, .5 - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            self.stats['requests'] += 1
            record = {'url': url, 'attempt': attempt + 1, 'utc': datetime.now(timezone.utc).isoformat()}
            try:
                req = Request(url, headers={'User-Agent': AGENT, 'Accept': 'application/json,text/plain'})
                with urlopen(req, context=ssl.create_default_context(cafile=certifi.where()), timeout=20) as response:
                    if response.geturl() != url:
                        raise ValueError('Unexpected SEC redirect')
                    body = response.read(64 * 1024 * 1024 + 1)
                    if len(body) > 64 * 1024 * 1024:
                        raise ValueError('Bounded SEC response exceeds 64MiB')
                    record['http_status'] = response.status
                dest.write_bytes(body)
                record.update(sha256=sha(dest), bytes=len(body))
                dump(metadata, record)
                self.stats['input_bytes'] += len(body)
                self.stats['output_bytes'] += len(body)
                self.log(record)
                return body, record
            except HTTPError as exc:
                record.update(http_status=exc.code, error=str(exc))
                self.log(record)
                if exc.code in (401, 403, 407, 429):
                    self.stopped = True
                    dump(self.cache / 'ACCESS_STOP.json', record)
                    raise AccessStopped(f'SEC access denied HTTP {exc.code}; stopped') from exc
                if exc.code == 404:
                    raise FileNotFoundError(url) from exc
                attempts.append(record)
            except (URLError, OSError) as exc:
                record.update(error=type(exc).__name__, detail=str(exc)[:500])
                self.log(record)
                # Network/sandbox denials must not trigger evasion or CLI switching.
                self.stopped = True
                dump(self.cache / 'ACCESS_STOP.json', record)
                raise AccessStopped(f'SEC network unavailable: {exc}') from exc
            if attempt == 0:
                time.sleep(2)
        raise RuntimeError(f'SEC bounded retries exhausted: {attempts}')

    def log(self, record):
        with (self.cache / 'requests.jsonl').open('a') as stream:
            stream.write(json.dumps(record) + '\n')


def seed_authenticated_pilot_cache(client: SECClient) -> list[dict]:
    """Reuse accepted full responses without HTTP or modifying B36 artifacts."""
    accepted = json.loads((old.FINANCE / 'manifest.json').read_text())
    cache = ROOT / 'data/raw/b36_sec_four_issuers_2026-11-27_v2'
    old.checked(cache / 'manifest.json', accepted['cache_sha256'])
    manifest = json.loads((cache / 'manifest.json').read_text())
    records = []
    for entry in manifest['entries']:
        if entry['status'] != 'downloaded':
            continue
        origin = cache / entry['file']
        old.checked(origin, entry['sha256'])
        url = entry['url']; key = hashlib.sha256(url.encode()).hexdigest()
        dest = client.cache / (key + '.body'); metadata = client.cache / (key + '.json')
        if not dest.exists() and not metadata.exists():
            body = origin.read_bytes(); dest.write_bytes(body)
            record = {'url': url, 'sha256': entry['sha256'], 'bytes': len(body),
                      'source': str(origin), 'source_manifest_sha256': accepted['cache_sha256'],
                      'state': 'authenticated_B36_cache_reuse_no_HTTP'}
            dump(metadata, record); client.stats['output_bytes'] += len(body)
        records.append({'cik':entry['cik'], 'source':str(origin), 'sha256':entry['sha256']})
    return records


def parse_names(body: bytes) -> pd.DataFrame:
    rows = []
    for line in body.decode('utf-8', errors='replace').splitlines():
        match = re.fullmatch(r'(.*):(\d+):\s*', line)
        if match:
            rows.append({'official_name': match[1].strip(), 'normalized_name': name_key(match[1]),
                         'candidate_name': candidate_key(match[1]), 'cik': int(match[2]), 'evidence_url': NAME_URL})
    if not rows:
        raise ValueError('SEC lookup schema has no names')
    return pd.DataFrame(rows).drop_duplicates(['normalized_name', 'cik'])


def candidate_map(scope: pd.DataFrame, names: pd.DataFrame, con) -> pd.DataFrame:
    scope = scope.copy(); scope['candidate_name'] = scope.raw_name.map(candidate_key)
    # Empty source tables must retain VARCHAR schema after an access stop.
    names=names.copy()
    for col in ('official_name','normalized_name','candidate_name','evidence_url'):
        names[col]=names[col].astype('string')
    names['cik']=names.cik.astype('Int64')
    con.register('names', names); con.register('sponsors', scope)
    # Bounded inverted-name index. No all-sponsor x all-filer similarity scan.
    # Rare informative words and acronyms retrieve research candidates only.
    con.execute('''CREATE OR REPLACE TEMP TABLE name_tokens AS
        SELECT DISTINCT n.cik, n.official_name, n.evidence_url, token
        FROM names n, unnest(string_split(n.candidate_name,' ')) t(token)
        WHERE length(token)>=4 AND token NOT IN ('research','medical','health','national',
          'university','hospital','center','centre','institute','international','therapeutics',
          'pharmaceuticals','pharmaceutical','biopharma','holdings','group','systems')''')
    con.execute('''CREATE OR REPLACE TEMP TABLE rare_tokens AS
        SELECT token FROM name_tokens GROUP BY token HAVING count(DISTINCT cik)<=64''')
    direct = con.execute('''SELECT DISTINCT s.raw_name, n.cik, n.official_name, n.evidence_url,
         CASE WHEN s.normalized_name=n.normalized_name THEN 'exact' ELSE 'suffix_candidate' END AS method
         FROM sponsors s JOIN names n ON s.normalized_name=n.normalized_name
         UNION SELECT DISTINCT s.raw_name, n.cik, n.official_name, n.evidence_url, 'suffix_candidate' AS method
         FROM sponsors s JOIN names n ON s.candidate_name=n.candidate_name
         WHERE s.candidate_name<>'' AND s.normalized_name<>n.normalized_name''').df()
    retrieval = con.execute('''WITH sponsor_tokens AS (
        SELECT DISTINCT raw_name, token FROM sponsors,
        unnest(string_split(candidate_name,' ')) t(token) JOIN rare_tokens USING(token)),
        hits AS (SELECT s.raw_name,n.cik,n.official_name,n.evidence_url,count(*) AS shared
        FROM sponsor_tokens s JOIN name_tokens n USING(token)
        GROUP BY s.raw_name,n.cik,n.official_name,n.evidence_url)
        SELECT raw_name,cik,official_name,evidence_url,'token_research_candidate' AS method
        FROM hits QUALIFY row_number() OVER(PARTITION BY raw_name
        ORDER BY shared DESC,cik,official_name)<=6''').df()
    # Acronym lookup also admits documented shorthand without asserting identity.
    acronym = con.execute('''WITH aliases AS (
        SELECT *, array_to_string(list_transform(string_split(candidate_name,' '),
          w -> left(w,1)),'') AS acronym FROM names)
        SELECT s.raw_name,n.cik,n.official_name,n.evidence_url,'acronym_research_candidate' AS method
        FROM sponsors s JOIN aliases n ON s.candidate_name=n.acronym
        WHERE length(n.acronym) BETWEEN 3 AND 8
        QUALIFY count(DISTINCT n.cik) OVER(PARTITION BY s.raw_name)<=6''').df()
    return pd.concat([direct,retrieval,acronym],ignore_index=True).drop_duplicates()


def resolve_names(scope: pd.DataFrame, candidates: pd.DataFrame, source_available: bool) -> pd.DataFrame:
    records = []
    by_name = {raw: part for raw, part in candidates.groupby('raw_name',sort=False)}
    for row in scope.itertuples():
        c = by_name.get(row.raw_name, candidates.iloc[:0])
        exact = c[c.method.eq('exact')]
        unique = sorted(set(exact.cik))
        records.append({'raw_name': row.raw_name, 'normalized_name': row.normalized_name,
            'cik': unique[0] if len(unique) == 1 else None,
            'mapping_state': 'exact_unique_official_name' if len(unique) == 1 else
                'review_collision' if len(unique) > 1 else 'review_candidate' if len(c) else
                'generated_no_candidate_review_unattempted' if source_available else 'no_source_access',
            'confidence': 'exact_legal_name_not_clinical_or_parent_identity' if len(unique) == 1 else 'unknown',
            'evidence_url': NAME_URL if len(unique) == 1 else None,
            'valid_from': None, 'valid_to': None, 'validity_intervals': '[]',
            'identity_review_state': 'submissions_unattempted' if len(unique)==1 else 'review_unattempted',
            'candidate_generation_state': 'attempted_official_index' if source_available else 'source_blocked',
            'candidate_ciks': json.dumps(sorted(set(map(int, c.cik))))})
    result = pd.DataFrame(records)
    result['cik'] = result.cik.astype('Int64')
    return result


def reconcile_submissions(mapping: pd.DataFrame, submissions: dict) -> pd.DataFrame:
    """Apply known historical bounds even to an already resolved exact name.

    Multiple intervals remain an explicit union, never a min/max envelope.
    Malformed former-name bounds cannot fall back to an unbounded exact match.
    Current names alone do not date a historical subsidiary or parent relation.
    """
    result = mapping.copy()
    for i,row in result.iterrows():
        ciks = set(json.loads(row.candidate_ciks))
        if pd.notna(row.cik): ciks.add(int(row.cik))
        hits=[]; invalid=[]
        for cik in sorted(ciks):
            sub=submissions.get(cik,{})
            raw_former=[f for f in sub.get('formerNames',[]) if name_key(f.get('name'))==row.normalized_name]
            dated=former_matches(row.raw_name,sub)
            if len(dated)!=len(raw_former): invalid.append(cik)
            hits.extend((cik,h) for h in dated)
        hit_ciks={cik for cik,_ in hits}
        if invalid or len(hit_ciks)>1 or (hit_ciks and pd.notna(row.cik) and int(row.cik) not in hit_ciks):
            result.loc[i,['cik','mapping_state','confidence','identity_review_state']]=[
                pd.NA,'review_conflicting_name_validity','unknown','conflicting_or_invalid_official_intervals']
            continue
        if hits:
            cik=next(iter(hit_ciks))
            windows=sorted({(h['valid_from'].date().isoformat(),h['valid_to'].date().isoformat()) for _,h in hits})
            result.loc[i,['cik','mapping_state','confidence','evidence_url','validity_intervals','identity_review_state']]=[
                cik,'documented_former_name' if len(windows)==1 else 'documented_former_name_multiple_intervals',
                'exact_dated_former_name',f'https://data.sec.gov/submissions/CIK{cik:010d}.json',
                json.dumps([{'from':a,'to':z} for a,z in windows]),'official_former_name_intervals_reconciled']
            result.loc[i,['valid_from','valid_to']]=[windows[0][0],windows[0][1]] if len(windows)==1 else [None,None]
        elif pd.notna(row.cik) and int(row.cik) in submissions:
            result.loc[i,'identity_review_state']='submissions_checked_no_former_bounds'
    result['cik']=result.cik.astype('Int64')
    return result


def reviewed_aliases(path: Path | None, scope: pd.DataFrame, client: SECClient) -> tuple[list[dict],list[dict]]:
    """Import explicit human/auditor decisions bound to cached official bytes.

    Entries can seed a disjoint rename's CIK before submissions retrieval. Every
    accepted alias requires historical dates, exact official evidence excerpts,
    a rationale and a named reviewer. It cannot assert a parent relationship.
    No scores/outcomes or contemporary parent-derived features enter this route.
    """
    if path is None: return [],[]
    document=json.loads(path.read_text())
    if document.get('schema')!='B40_reviewed_aliases_v1' or not isinstance(document.get('entries'),list):
        raise ValueError('Reviewed alias schema mismatch')
    raw_names=set(scope.raw_name); accepted=[]; audit=[]; seen=set()
    for entry in document['entries']:
        required=('raw_name','cik','decision','reviewer','rationale','evidence_url','evidence_sha256',
                  'evidence_excerpt','official_name','relationship','valid_from','valid_to')
        if any(k not in entry for k in required) or entry['raw_name'] not in raw_names:
            raise ValueError('Reviewed alias missing fields or outside scoped names')
        if not entry['reviewer'].strip() or not entry['rationale'].strip() or entry['relationship']!='direct_entity_alias':
            raise ValueError('Require named direct-entity identity review; no parent inference')
        if entry['decision'] not in ('accept','reject','unresolved') or isinstance(entry['cik'],bool) or not isinstance(entry['cik'],int) or entry['cik']<=0:
            raise ValueError('Invalid reviewed identity decision/CIK')
        url=urlparse(entry['evidence_url'])
        filing=re.match(r'^/Archives/edgar/data/(\d+)/',url.path)
        registrant_bound=(url.hostname=='www.sec.gov' and filing and int(filing[1])==entry['cik']) or (
            url.hostname=='data.sec.gov' and url.path==f'/submissions/CIK{entry["cik"]:010d}.json')
        if url.scheme!='https' or not registrant_bound:
            raise ValueError('Reviewed alias requires official evidence bound to the declared CIK')
        start=pd.Timestamp(entry['valid_from']); end=pd.Timestamp(entry['valid_to'])
        if pd.isna(start) or pd.isna(end) or start>end or start!=start.normalize() or end!=end.normalize():
            raise ValueError('Reviewed alias requires exact ordered date bounds')
        marker=(entry['raw_name'],entry['cik'],str(start),str(end))
        if marker in seen: raise ValueError('Duplicate reviewed alias interval')
        seen.add(marker)
        body,meta=client.get(entry['evidence_url'])
        if hashlib.sha256(body).hexdigest()!=entry['evidence_sha256']:
            raise ValueError('Reviewed alias evidence hash mismatch')
        excerpt=entry['evidence_excerpt']
        if not isinstance(excerpt,str) or not excerpt.strip() or excerpt not in body.decode('utf-8',errors='replace'):
            raise ValueError('Reviewed alias excerpt not in official evidence')
        # A reviewer must cite the actual names together, not an unrelated filing.
        if name_key(entry['raw_name']) not in name_key(excerpt) or name_key(entry['official_name']) not in name_key(excerpt):
            raise ValueError('Reviewed alias excerpt must identify both names')
        record={**entry,'valid_from':start.date().isoformat(),'valid_to':end.date().isoformat(),
                'review_manifest_sha256':sha(path),'cached_evidence':meta}
        audit.append(record)
        if entry['decision']=='accept': accepted.append(record)
    return accepted,audit


def apply_reviewed_aliases(mapping: pd.DataFrame, accepted: list[dict]) -> pd.DataFrame:
    result=mapping.copy()
    for raw in sorted({e['raw_name'] for e in accepted}):
        entries=[e for e in accepted if e['raw_name']==raw]; ciks={e['cik'] for e in entries}
        i=result.index[result.raw_name.eq(raw)].item(); row=result.loc[i]
        if len(ciks)!=1 or (pd.notna(row.cik) and int(row.cik) not in ciks) or row.mapping_state=='review_conflicting_name_validity':
            result.loc[i,['cik','mapping_state','confidence','identity_review_state']]=[
                pd.NA,'review_conflicting_name_validity','unknown','review_conflicts_with_official_identity']
            continue
        windows=[{'from':e['valid_from'],'to':e['valid_to']} for e in entries]
        # Official former-name windows are an additional constraint; never erase.
        official=json.loads(row.validity_intervals)
        if official:
            windows=[{'from':max(a['from'],z['from']),'to':min(a['to'],z['to'])}
                     for a in windows for z in official if max(a['from'],z['from'])<=min(a['to'],z['to'])]
        if not windows:
            result.loc[i,['cik','mapping_state','confidence','identity_review_state']]=[
                pd.NA,'review_conflicting_name_validity','unknown','review_dates_conflict_with_official_intervals']
            continue
        result.loc[i,['cik','mapping_state','confidence','evidence_url','valid_from','valid_to','validity_intervals','identity_review_state']]=[
            next(iter(ciks)),'documented_reviewed_alias','dated_official_evidence_review',entries[0]['evidence_url'],
            None,None,json.dumps(windows),'reviewed_official_evidence']
    result['cik']=result.cik.astype('Int64')
    return result


def register_mapping(con, table: str, mapping: pd.DataFrame) -> None:
    mapping=mapping.copy()
    if mapping.raw_name.duplicated().any(): raise ValueError('Duplicate identity mapping')
    if 'validity_intervals' not in mapping: mapping['validity_intervals']='[]'
    con.register(table,mapping)


VALID_AT = '''m.cik IS NOT NULL
    AND (m.valid_from IS NULL OR t.first_public_date>=CAST(m.valid_from AS TIMESTAMP))
    AND (m.valid_to IS NULL OR t.first_public_date<=CAST(m.valid_to AS TIMESTAMP))
    AND (json_array_length(m.validity_intervals)=0 OR EXISTS (
        SELECT 1 FROM json_each(m.validity_intervals) w
        WHERE t.first_public_date>=CAST(json_extract_string(w.value,'$.from') AS TIMESTAMP)
        AND t.first_public_date<=CAST(json_extract_string(w.value,'$.to') AS TIMESTAMP)))'''


def former_matches(raw_name: str, submission: dict) -> list[dict]:
    matches = []
    for former in submission.get('formerNames', []):
        if name_key(former.get('name')) == name_key(raw_name):
            try:
                # SEC supplies date or ISO timestamp strings. A missing/coarse
                # date is unknown, not a year-start or unbounded legal identity.
                start = pd.Timestamp(date.fromisoformat(former['from'][:10]))
                end = pd.Timestamp(date.fromisoformat(former['to'][:10]))
                if pd.isna(start) or pd.isna(end) or start > end:
                    continue
            except (ValueError, KeyError, TypeError):
                continue
            matches.append({'valid_from': start, 'valid_to': end, 'official_name': former['name']})
    return matches


def needed_cik_years(targets: pd.DataFrame, mapping: pd.DataFrame, con) -> pd.DataFrame:
    con.register('need_targets', targets); register_mapping(con,'need_mapping', mapping)
    return con.execute(f'''SELECT cik, year(first_public_date)::INTEGER AS checkpoint_year, count(*) AS trial_count,
        min(first_public_date) AS min_checkpoint, max(first_public_date) AS max_checkpoint
        FROM need_targets t JOIN need_mapping m USING(raw_name) WHERE {VALID_AT}
        GROUP BY cik, checkpoint_year ORDER BY cik, checkpoint_year''').df()


def normalize_facts(value: dict, cik: int, max_checkpoint) -> pd.DataFrame:
    """Normalize selected concepts only; retain ineligible units/periods for audit."""
    records = []
    maximum = pd.Timestamp(max_checkpoint).date()
    for namespace in ('us-gaap', 'ifrs-full'):
        for concept in CONCEPTS:
            units = value.get('facts', {}).get(namespace, {}).get(concept, {}).get('units', {})
            for unit, facts in units.items():
                for f in facts:
                    try:
                        filed, end = date.fromisoformat(f['filed']), date.fromisoformat(f['end'])
                        if filed >= maximum or end > filed:
                            continue
                        val = f['val']
                        if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val) or not f.get('accn'):
                            continue
                        start = date.fromisoformat(f['start']) if f.get('start') else None
                        days = (end-start).days if start else None
                        kind = 'instant' if start is None else 'annual' if 300 <= days <= 400 else 'quarterly' if 60 <= days <= 120 else 'YTD_or_other'
                        reason = 'eligible'
                        if namespace != 'us-gaap': reason = 'foreign_taxonomy_not_audited'
                        elif unit != 'USD': reason = 'non_USD_unknown'
                        elif concept in CONCEPTS[:3] and (start is not None or f.get('form') not in ('10-K', '10-K/A', '10-Q', '10-Q/A')): reason = 'invalid_instant_form_or_period'
                        elif concept in CONCEPTS[3:] and (kind != 'annual' or f.get('form') not in ('10-K', '10-K/A')): reason = 'not_annual_10K_300_400days'
                        records.append(dict(cik=cik, namespace=namespace, concept=concept, unit=unit, start=start,
                            end=end, filed=filed, accn=f['accn'], form=f.get('form'), value=val, duration_days=days,
                            period_kind=kind, eligible=reason == 'eligible', reason=reason, fy=f.get('fy'), fp=f.get('fp')))
                    except (KeyError, ValueError, TypeError):
                        continue
    frame = pd.DataFrame(records, columns=FACT_COLUMNS)
    for col in ('start', 'end', 'filed'):
        frame[col] = pd.to_datetime(frame[col])
    frame['cik'] = frame.cik.astype('int64')
    frame['value'] = frame.value.astype(float)
    frame['eligible'] = frame.eligible.astype(bool)
    return frame.drop_duplicates()


def acquisition_stage(scope_dir: Path, cache: Path, out: Path, reviews: Path | None = None) -> dict:
    started = time.monotonic(); sm = verify(scope_dir, 'B40_scope')
    authenticate(); fresh(out)
    scope = pd.read_parquet(scope_dir / 'sponsor_scope.parquet')
    targets = pd.read_parquet(scope_dir / 'targets.parquet')
    client = SECClient(cache); blockers = []; names = pd.DataFrame(columns=['official_name','normalized_name','candidate_name','cik','evidence_url'])
    dump(out / 'inherited_cache_lineage.json', seed_authenticated_pilot_cache(client))
    try:
        body, evidence = client.get(NAME_URL); names = parse_names(body)
        dump(out / 'name_source.json', evidence)
    except (AccessStopped, FileNotFoundError, RuntimeError) as exc:
        blockers.append(str(exc))
    names.to_parquet(out / 'official_names.parquet', index=False)
    accepted_reviews,review_audit=reviewed_aliases(reviews,scope,client)
    dump(out/'reviewed_alias_evidence.json',review_audit)
    with connect() as con:
        candidates = candidate_map(scope, names, con)
        mapping = resolve_names(scope, candidates, len(names) > 0)
        # Seed disjoint renames from evidence-reviewed CIKs, not just suffix matches.
        if accepted_reviews:
            imported=pd.DataFrame([{'raw_name':e['raw_name'],'cik':e['cik'],'official_name':e['official_name'],
                'evidence_url':e['evidence_url'],'method':'reviewed_alias_research_seed'} for e in accepted_reviews])
            candidates=pd.concat([candidates,imported],ignore_index=True).drop_duplicates()
            by_name=candidates.groupby('raw_name').cik.agg(lambda v:json.dumps(sorted(set(map(int,v)))))
            mapping['candidate_ciks']=mapping.raw_name.map(by_name).fillna('[]')
        # Visit high-coverage identities first; unfinished research is explicit.
        con.register('research_candidates',candidates); con.register('research_scope',scope)
        queue=con.execute('''SELECT c.cik,sum(s.trial_count) AS covered
            FROM (SELECT DISTINCT raw_name,cik FROM research_candidates) c
            JOIN research_scope s USING(raw_name) GROUP BY c.cik ORDER BY covered DESC,c.cik''').fetchall()
        submissions = {}; identity_evidence = []
        for cik,_ in queue:
            cik=int(cik)
            if time.monotonic()-started > 3000 or client.stopped:
                break
            url = f'https://data.sec.gov/submissions/CIK{cik:010d}.json'
            try:
                body, meta = client.get(url); sub = json.loads(body)
                if int(sub.get('cik', -1)) != cik: raise ValueError('Submissions CIK mismatch')
                submissions[cik] = sub
                identity_evidence.append({'cik': cik, **meta, 'name': sub.get('name'), 'formerNames': sub.get('formerNames', [])})
            except FileNotFoundError:
                continue
            except (AccessStopped, RuntimeError) as exc:
                blockers.append(str(exc)); break
        # Preserve four already documented direct-name aliases; no merger expansion.
        for raw, info in pilot.ISSUERS.items():
            select = mapping.normalized_name.eq(raw) & mapping.cik.isna() & ~mapping.mapping_state.eq('review_collision')
            mapping.loc[select, ['cik','mapping_state','confidence','evidence_url']] = [info['cik'],'documented_B36_alias','inherited_official_filing_alias',info['evidence']]
        # Reconcile after inherited aliases too, so no path bypasses known dates.
        mapping=reconcile_submissions(mapping,submissions)
        mapping=apply_reviewed_aliases(mapping,accepted_reviews)
        for i,row in mapping.iterrows():
            if pd.isna(row.cik) and row.mapping_state=='review_candidate':
                tried=set(json.loads(row.candidate_ciks)) & submissions.keys()
                mapping.loc[i,'identity_review_state']='candidate_submissions_checked_alias_review_pending' if tried else 'review_unattempted'
        mapping['cik'] = mapping.cik.astype('Int64')
        needs = needed_cik_years(targets, mapping, con)
    mapping.to_parquet(out / 'identity_mapping.parquet', index=False)
    candidates.to_parquet(out / 'identity_candidates.parquet', index=False)
    needs.to_parquet(out / 'company_year_needed.parquet', index=False)
    dump(out / 'identity_evidence.json', identity_evidence)
    # Publish durable identity/source gate before any facts acquisition.
    identity_review_complete=bool(mapping.identity_review_state.isin(['reviewed_official_evidence','official_former_name_intervals_reconciled','submissions_checked_no_former_bounds']).all())
    dump(out / 'source_progress.json', {'identity_states': mapping.mapping_state.value_counts().to_dict(),
        'review_states':mapping.identity_review_state.value_counts().to_dict(),'needed_ciks': int(needs.cik.nunique()),
        'submissions_downloaded':len(submissions),'candidate_ciks':len(queue),'identity_review_complete':identity_review_complete,'blockers': blockers})
    facts = []; source_states = []
    for cik, needed in needs.groupby('cik', sort=True):
        cik = int(cik); url = f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json'
        state = {'cik': cik, 'url': url, 'state': 'not_attempted_time_or_access_block'}
        # Cache reads remain permitted after an access stop; get() never makes
        # another network call once stopped. Missing caches retain blockers.
        if time.monotonic()-started < 3300:
            try:
                body, meta = client.get(url); value = json.loads(body)
                if value.get('cik') != cik or not isinstance(value.get('facts'), dict): raise ValueError('CompanyFacts CIK/schema mismatch')
                part = normalize_facts(value, cik, needed.max_checkpoint.max()); facts.append(part)
                state.update(**meta); state.update(state='downloaded', rows=len(part))
            except FileNotFoundError:
                state['state'] = 'no_companyfacts_404'
            except (AccessStopped, RuntimeError) as exc:
                state.update(state='source_blocked', error=str(exc)); blockers.append(str(exc))
        source_states.append(state)
        dump(out / 'company_source_states.json', source_states)
    allfacts = pd.concat(facts, ignore_index=True) if facts else normalize_facts({}, 0, '2020-01-01')
    allfacts.to_parquet(out / 'company_facts.parquet', index=False)
    dump(out / 'taxonomy_audit.json', {'namespace_forms_units': allfacts.groupby(['namespace','concept','unit','form','period_kind','reason'], dropna=False).size().reset_index(name='rows').to_dict('records'), 'custom_tags': 'not provided by standard CompanyFacts; missing remains unknown', 'foreign': 'IFRS/foreign forms not enabled without separate audit; unknown', 'quarterly_YTD': 'retained separately for audit; not summed or modeled', 'historical_range': 'all eligible prior observations retained for carry-forward; no same-FY requirement'})
    dump(out / 'company_source_states.json', source_states)
    dump(out / 'resource_usage.json', {**client.stats, 'seconds': time.monotonic()-started, 'peak_rss_bytes': peak_rss(), 'duckdb_spill_bytes': 0, 'fact_output_bytes': (out/'company_facts.parquet').stat().st_size})
    return finish(out, 'B40_sources', scope_manifest_sha256=sha(scope_dir/'manifest.json'), authenticated=sm['authenticated'], blockers=blockers,
        source_complete=not blockers and all(s['state'] in ('downloaded','no_companyfacts_404') for s in source_states),
        acquisition_complete=not blockers and all(s['state'] in ('downloaded','no_companyfacts_404') for s in source_states),
        identity_review_complete=identity_review_complete,review_manifest_sha256=sha(reviews) if reviews else None,
        identity_states=mapping.mapping_state.value_counts().to_dict(), candidate_names=int(candidates.raw_name.nunique()), facts=len(allfacts), requested_ciks=len(source_states))


def dated_join(targets: pd.DataFrame, mapping: pd.DataFrame, facts: pd.DataFrame, con) -> tuple[pd.DataFrame, pd.DataFrame]:
    con.register('join_targets', targets); register_mapping(con,'join_mapping', mapping); con.register('join_facts', facts)
    con.execute(f'''CREATE TEMP TABLE mapped AS SELECT t.*, m.cik,
        CASE WHEN {VALID_AT} THEN m.mapping_state
        ELSE CASE WHEN m.cik IS NOT NULL THEN 'outside_identity_validity' ELSE m.mapping_state END END AS mapping_state,
        ({VALID_AT})::INTEGER AS sec_mapped
        FROM join_targets t LEFT JOIN join_mapping m USING(raw_name)''')
    # At most 7 concepts per company/checkpoint. Work per CIK, with bounded equality joins.
    selected = []
    for (cik,) in con.execute('SELECT DISTINCT cik FROM mapped WHERE sec_mapped=1 ORDER BY cik').fetchall():
        part = con.execute('''WITH ranked AS (
            SELECT t.nct_id, t.first_public_date AS checkpoint, f.*,
            dense_rank() OVER (PARTITION BY t.nct_id,f.concept ORDER BY f.end DESC,f.filed DESC) AS r
            FROM mapped t JOIN join_facts f ON t.cik=f.cik
            WHERE t.cik=? AND t.sec_mapped=1 AND f.eligible AND f.filed<t.first_public_date AND f.end<=f.filed),
            best AS (SELECT * FROM ranked WHERE r=1), conflicts AS (
            SELECT nct_id,concept,count(DISTINCT value)>1 AS conflict FROM best GROUP BY nct_id,concept)
            SELECT b.* EXCLUDE(r), c.conflict FROM best b JOIN conflicts c USING(nct_id,concept)
            QUALIFY row_number() OVER(PARTITION BY b.nct_id,b.concept ORDER BY b.accn,b.start NULLS FIRST)=1''', [int(cik)]).df()
        if len(part): selected.append(part)
    long = pd.concat(selected, ignore_index=True) if selected else pd.DataFrame(columns=['nct_id','checkpoint']+FACT_COLUMNS+['conflict'])
    if not long.empty:
        long['state'] = np.where(long.conflict, 'conflicting_same_period_filing_date', 'observed')
        long.loc[long.conflict, 'value'] = np.nan
    wide = con.execute('SELECT * FROM mapped ORDER BY nct_id').df()
    for c in CONCEPTS:
        part = long[long.concept.eq(c)].set_index('nct_id')
        wide['sec_raw_'+c] = wide.nct_id.map(part.value).astype(float)
        wide['sec_observed_'+c] = wide['sec_raw_'+c].notna().astype('int8')
        value = wide['sec_raw_'+c]
        wide['sec_signedlog1p_'+c] = np.sign(value)*np.log1p(np.abs(value))
        wide['sec_age_days_'+c] = (pd.to_datetime(wide.first_public_date)-pd.to_datetime(wide.nct_id.map(part.end))).dt.days.where(value.notna())
    assets = long[long.concept.eq('Assets') & long.value.gt(0)].set_index('nct_id')
    for numerator, dest in [('CashAndCashEquivalentsAtCarryingValue','sec_cash_assets'), ('ResearchAndDevelopmentExpense','sec_rd_assets')]:
        num = long[long.concept.eq(numerator)].set_index('nct_id')
        ratio = num[['value','end','unit']].join(assets[['value','end','unit']], lsuffix='_n', rsuffix='_d')
        valid = ratio.end_n.eq(ratio.end_d) & ratio.unit_n.eq(ratio.unit_d) & ratio.value_d.gt(0)
        # Cash/assets are matched instants; annual R&D uses same fiscal endpoint.
        values = (ratio.value_n/ratio.value_d).where(valid)
        wide[dest] = wide.nct_id.map(values)
    return wide, long


def feature_stage(scope_dir: Path, sources: Path, out: Path) -> dict:
    started = time.monotonic(); auth = authenticate(); verify(scope_dir,'B40_scope'); sm = verify(sources,'B40_sources')
    if sm['scope_manifest_sha256'] != sha(scope_dir/'manifest.json'): raise ValueError('Scope linkage mismatch')
    targets = pd.read_parquet(scope_dir/'targets.parquet'); mapping = pd.read_parquet(sources/'identity_mapping.parquet')
    with connect() as con:
        wide, long = dated_join(targets, mapping, pd.read_parquet(sources/'company_facts.parquet'), con)
        # Explicit allowlist drops every inherited SEC-derived predictor/identity.
        columns = list(dict.fromkeys(KEYS + list(b.LABEL_COLUMNS+b.DESIGN+b.SPONSOR) + ['phase_category','sponsor_key']))
        original = con.execute(f'SELECT {",".join(columns)} FROM read_parquet({b.quote(BASE/"feature_rows.parquet")})').df()
    selected = KEYS + ['cik','mapping_state'] + list(COVERAGE+VALUES) + ['sec_raw_'+c for c in CONCEPTS]
    rows = old.exact_join(original, wide[selected])
    if len(rows)!=112938 or rows.nct_id.duplicated().any(): raise ValueError('Retained cohort mismatch')
    pd.testing.assert_frame_equal(rows[original.columns], original, check_dtype=False)
    fresh(out)
    rows.to_parquet(out/'feature_rows.parquet',index=False); long.to_parquet(out/'selected_facts.parquet',index=False)
    rows[KEYS].to_parquet(out/'input_keys.parquet',index=False)
    counts = {'rows':len(rows),'no_arm':int(rows.arm_rows_missing.sum()),'phase':rows.phase_category.value_counts().to_dict(),
              'mapping':rows.mapping_state.value_counts().to_dict(), 'observed':{c:int(rows['sec_observed_'+c].sum()) for c in CONCEPTS},
              'industry_rows':int(rows.lead_sponsor_class.eq('INDUSTRY').sum()), 'source_complete':sm['source_complete'],
              'unknown_values_preserved':True,'source_blockers':sm['blockers']}
    dump(out/'coverage.json',counts); dump(out/'authenticated_inputs.json',auth)
    return finish(out,'B40_features',source_manifest_sha256=sha(sources/'manifest.json'),scope_manifest_sha256=sha(scope_dir/'manifest.json'),authenticated=auth,counts=counts,seconds=time.monotonic()-started,peak_rss_bytes=peak_rss(),duckdb_spill_bytes=0)


def make_model(name: str, group: str) -> Pipeline:
    if group not in GROUPS or name not in MODELS: raise ValueError('Unfrozen cell')
    model = b.make_model(name, True)
    model.set_params(preprocess=ColumnTransformer([
        ('numeric',Pipeline([('impute',SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True)),('scale',StandardScaler())]),[c for c in GROUPS[group] if c not in b.CAT]),
        ('categorical',Pipeline([('impute',SimpleImputer(strategy='constant',fill_value='__MISSING__',keep_empty_features=True)),('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))]),list(b.CAT))],remainder='drop',sparse_threshold=0))
    return model


def fit_worker(cell: Path, name: str, group: str):
    tr = pd.read_parquet(cell/'training_features.parquet'); va = pd.read_parquet(cell/'validation_features.parquet')
    model = make_model(name,group)
    with threadpool_limits(limits=2):
        model.fit(tr,tr.label.astype(int)); p = model.predict_proba(va)[:,1]
    joblib.dump(model,cell/'model.joblib',compress=3); np.save(cell/'probabilities.npy',p)


def run_fit(tr,va,name,group,cell,out,started):
    tr[list(GROUPS[group])+['label']].to_parquet(cell/'training_features.parquet',index=False)
    va[list(GROUPS[group])].to_parquet(cell/'validation_features.parquet',index=False)
    old.monitor_usage(out)
    cmd = [sys.executable,'-m','phase_by_phase.sec_expansion_b40','fit-worker','--cell',str(cell),'--model',name,'--group',group]
    with (cell/'fit.log').open('w') as log:
        proc = subprocess.Popen(cmd,stdout=log,stderr=log)
        try:
            while True:
                remaining = 3600-(time.monotonic()-started)
                if remaining<=0: raise TimeoutError('B40 3600s model cap')
                try: status = proc.wait(timeout=min(30,remaining))
                except subprocess.TimeoutExpired:
                    old.monitor_usage(out); continue
                if status: raise RuntimeError(f'Fit worker exit {status}: {cell/"fit.log"}')
                old.monitor_usage(out); break
        except BaseException:
            proc.terminate()
            try: proc.wait(timeout=5)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait()
            raise


def check_approval(path: Path, features: Path, sources: Path) -> dict:
    decision = json.loads(path.read_text())
    expected = {'verdict':'PASS_REAL_DATA_CHECKS','task':'B40','source_manifest_sha256':sha(sources/'manifest.json'),
                'feature_manifest_sha256':sha(features/'manifest.json'),'code_sha256':sha(Path(__file__)),
                'full_models_approved':True}
    if any(decision.get(k)!=v for k,v in expected.items()) or not decision.get('evaluator') or decision.get('evaluator')=='builder':
        raise ValueError('Independent coordinator approval must bind exact source/features/code')
    return decision


def evaluate(features: Path, sources: Path, approval: Path, out: Path) -> dict:
    started=time.monotonic(); auth=authenticate(); fm=verify(features,'B40_features'); verify(sources,'B40_sources')
    if fm['source_manifest_sha256'] != sha(sources/'manifest.json'): raise ValueError('Source/feature mismatch')
    decision=check_approval(approval,features,sources)
    rows=pd.read_parquet(features/'feature_rows.parquet'); fresh(out)
    freeze={'policy':POLICY,'code_sha256':sha(Path(__file__)),'features_sha256':sha(features/'manifest.json'),
            'source_sha256':sha(sources/'manifest.json'),'approval_sha256':sha(approval),'decision':decision,
            'years':b.YEARS,'groups':GROUPS,'models':MODELS,'authenticated':auth,
            'validation':'exact 20128 B38 known validation NCTs; B33 fold_rows',
            'prior_exposure':'accepted B38 development results seen; no tuning; sealed holdout'}
    dump(out/'freeze.json',freeze)
    # Authenticate approval and freeze before quota read and before scoring any new cell.
    old.monitor_usage(out)
    baseline=pd.read_parquet(BASE_MODELS/'validation_predictions.parquet')
    baseline=baseline[baseline.feature_set.eq('design+sponsor') & baseline.model.isin(MODELS)].copy()
    predictions=[]; funnels=[]
    for year in b.YEARS:
        train,valid=b.fold_rows(rows,year); tr=train[train.label.notna()].copy(); va=valid[valid.label.notna()].copy()
        for part,frame in [('train',train),('validation',valid)]:
            frame[KEYS+['label','completion_label_date','reversal_date','phase_category','sponsor_key']].to_parquet(out/f'{year}_{part}_keys.parquet',index=False)
        funnels.append({'year':year,'train_known':len(tr),'train_unknown':int(train.label.isna().sum()),'validation_known':len(va),'validation_unknown':int(valid.label.isna().sum()),'estimable':old.support(tr,va)})
        dump(out/'coverage.json',funnels)
        for name in MODELS:
            inherited=baseline[baseline.year.eq(year)&baseline.model.eq(name)].copy()
            expected=va.sort_values('nct_id')[KEYS+['label']].reset_index(drop=True)
            pd.testing.assert_frame_equal(expected,inherited.sort_values('nct_id')[KEYS+['label']].reset_index(drop=True),check_dtype=False)
            oldtr=pd.read_parquet(BASE_MODELS/f'{year}_{name}_design_sponsor/training_keys.parquet')
            pd.testing.assert_frame_equal(tr[KEYS+['label']].reset_index(drop=True),oldtr,check_dtype=False)
            inherited=inherited.drop(columns=['finance_mapped','cik'],errors='ignore').merge(va[['nct_id','cik','mapping_state','sec_mapped']],on='nct_id',validate='one_to_one')
            predictions.append(inherited)
            if not old.support(tr,va): continue
            for group in list(GROUPS)[1:]:
                cell=out/f'{year}_{name}_{group.replace("+","_")}'; cell.mkdir()
                tr[KEYS+['label']].reset_index(drop=True).to_parquet(cell/'training_keys.parquet',index=False)
                run_fit(tr,va,name,group,cell,out,started)
                p=va[KEYS+['label','phase_category','sponsor_key','sponsor_missing','arm_rows_missing','cik','mapping_state','sec_mapped']].copy()
                p['year']=year; p['model']=name; p['feature_set']=group; p['probability']=np.load(cell/'probabilities.npy')
                p.to_parquet(cell/'predictions.parquet',index=False); dump(cell/'metrics.json',old.metrics(p))
                finish(cell,'B40_cell',freeze_sha256=sha(out/'freeze.json'),training_keys_sha256=sha(cell/'training_keys.parquet'))
                predictions.append(p)
                print(json.dumps({'completed_cell':cell.name,'seconds':time.monotonic()-started}),flush=True)
    p=pd.concat(predictions,ignore_index=True)
    if any(g.nct_id.nunique()!=20128 for _,g in p.groupby(['model','feature_set'])): raise ValueError('Not exact 20128 validation NCTs')
    p.to_parquet(out/'validation_predictions.parquet',index=False)
    aggregate=[];subgroups=[];intervals=[]
    for (name,group),f in p.groupby(['model','feature_set']): aggregate.append({'model':name,'feature_set':group,**old.metrics(f)})
    for scope,frame in [('aggregate',p)]+[(str(y),p[p.year.eq(y)]) for y in b.YEARS]:
        for col in ('phase_category','mapping_state','sec_mapped','sponsor_missing','arm_rows_missing'):
            for (name,group,value),f in frame.groupby(['model','feature_set',col],dropna=False):
                subgroups.append({'scope':scope,'model':name,'feature_set':group,'subgroup':col,'value':str(value),**old.metrics(f)})
        for name in MODELS:
            subset=frame[frame.model.eq(name)]
            for ref,cmp in [(list(GROUPS)[0],list(GROUPS)[1]),(list(GROUPS)[1],list(GROUPS)[2]),(list(GROUPS)[0],list(GROUPS)[2])]:
                intervals.extend({'scope':scope,'model':name,'reference':ref,'comparison':cmp,**i} for i in old.paired(subset[subset.feature_set.eq(ref)],subset[subset.feature_set.eq(cmp)]))
    dump(out/'aggregate_metrics.json',aggregate);dump(out/'subgroups.json',subgroups);dump(out/'paired_intervals.json',intervals)
    return finish(out,'B40_models',freeze_sha256=sha(out/'freeze.json'),seconds=time.monotonic()-started,status='completed_pending_independent_evaluation')


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='stage',required=True)
    s=sub.add_parser('scope');s.add_argument('--out',type=Path,required=True)
    a=sub.add_parser('acquire');a.add_argument('--scope',type=Path,required=True);a.add_argument('--cache',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--reviews',type=Path)
    f=sub.add_parser('features');f.add_argument('--scope',type=Path,required=True);f.add_argument('--sources',type=Path,required=True);f.add_argument('--out',type=Path,required=True)
    m=sub.add_parser('models');m.add_argument('--features',type=Path,required=True);m.add_argument('--sources',type=Path,required=True);m.add_argument('--approval',type=Path,required=True);m.add_argument('--out',type=Path,required=True)
    w=sub.add_parser('fit-worker');w.add_argument('--cell',type=Path,required=True);w.add_argument('--model',required=True);w.add_argument('--group',required=True)
    args=p.parse_args()
    if args.stage=='fit-worker': fit_worker(args.cell,args.model,args.group);return
    if args.stage=='scope': result=scope_stage(args.out)
    elif args.stage=='acquire': result=acquisition_stage(args.scope,args.cache,args.out,args.reviews)
    elif args.stage=='features': result=feature_stage(args.scope,args.sources,args.out)
    else: result=evaluate(args.features,args.sources,args.approval,args.out)
    print(json.dumps({k:v for k,v in result.items() if k not in ('output_sha256','authenticated','policy')},default=str),flush=True)


if __name__=='__main__': main()
