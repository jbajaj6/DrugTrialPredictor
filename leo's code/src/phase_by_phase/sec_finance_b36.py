"""Bounded, free SEC issuer-finance pilot; no clinical labels or model fitting."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import ssl
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pandas as pd
import certifi

ROOT = Path(__file__).resolve().parents[2]
B15 = ROOT / 'data/processed/anamnesis_rolling_b15_full_v1_2026-11-25'
B12 = ROOT / 'data/processed/anamnesis_first_public_design_full_b12_guidefix_2026-11-25'
PINS = {
    B15 / 'manifest.json': '11aa4e90dc5c4a0abc4cf469078c82078cf1c3b69520b6371061f5ff40fe1ca2',
    B15 / 'development_rows.parquet': '91c5bdc96a9f4fee6d53cd2d884338c614962f1b9ce1a698ad6ba9b883fe2912',
    B12 / 'manifest.json': 'd5372be530387be471b5a70704ee68c0b7926b987ac12b28ec6bcb662ee17b68',
    B12 / 'first_public_design_summary.parquet': '8e5e716d9d8dbe0386ef541feb93af6a25a4e53bb14aad62ebd9adc80d3b0a7a',
}
ISSUERS = {
    'pfizer': {'cik': 78003, 'evidence': 'https://www.sec.gov/Archives/edgar/data/78003/000007800316000077/pfe-12312015x10kshell.htm'},
    'eli lilly and company': {'cik': 59478, 'evidence': 'https://www.sec.gov/Archives/edgar/data/59478/000005947816000321/lly-20151231x10k.htm'},
    'amgen': {'cik': 318154, 'evidence': 'https://www.sec.gov/Archives/edgar/data/318154/000031815416000031/amgn-12312015x10k.htm'},
    'gilead sciences': {'cik': 882095, 'evidence': 'https://www.sec.gov/Archives/edgar/data/882095/000088209516000039/a2015form10-k.htm'},
}
CONCEPTS = {
    'CashAndCashEquivalentsAtCarryingValue': 'instant', 'Assets': 'instant',
    'Liabilities': 'instant', 'ResearchAndDevelopmentExpense': 'annual',
    'NetCashProvidedByUsedInOperatingActivities': 'annual',
    'Revenues': 'annual', 'RevenueFromContractWithCustomerExcludingAssessedTax': 'annual',
}
MAX_BYTES = 12 * 1024 * 1024


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def dump(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n')


def fresh(path: Path, area: str) -> Path:
    path = path.resolve()
    if path.parent != (ROOT / 'data' / area).resolve() or not path.name.startswith('b36_'):
        raise ValueError('Require a fresh local data/raw|processed/b36_* directory')
    if path.exists():
        raise FileExistsError(path)
    path.mkdir(parents=True)
    return path


def issuer_key(value) -> str | None:
    return value.strip().casefold() if isinstance(value, str) and value.strip() else None


def acquire(cache: Path) -> dict:
    cache = fresh(cache, 'raw')
    entries, stopped = [], False
    for sponsor, info in ISSUERS.items():
        cik = info['cik']
        url = f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json'
        entry = {'sponsor': sponsor, **info, 'url': url, 'attempts': [], 'status': 'not_attempted_after_429'}
        if not stopped:
            entry['status'] = 'source_unavailable'
            for attempt in range(1, 3):
                time.sleep(.4)
                response = {'attempt': attempt, 'retrieved_utc': datetime.now(timezone.utc).isoformat()}
                try:
                    request = Request(url, headers={'User-Agent': 'LeoSusser-CIS545AcademicResearch lsusser@wharton.upenn.edu', 'Accept': 'application/json'})
                    context = ssl.create_default_context(cafile=certifi.where())
                    with urlopen(request, timeout=15, context=context) as stream:
                        if stream.geturl() != url:
                            raise ValueError('Unexpected redirected SEC endpoint')
                        body = stream.read(MAX_BYTES + 1)
                        response['http_status'] = stream.status
                    if len(body) > MAX_BYTES:
                        raise ValueError('Response exceeds byte cap')
                    filename = f'{cik}_{attempt}.json'
                    (cache / filename).write_bytes(body)
                    response.update(file=filename, sha256=sha(cache / filename), bytes=len(body))
                    value = json.loads(body)
                    if value.get('cik') != cik or not isinstance(value.get('facts'), dict):
                        raise ValueError('SEC issuer/schema mismatch')
                    entry.update(status='downloaded', file=filename, sha256=response['sha256'])
                except HTTPError as exc:
                    body = exc.read(MAX_BYTES)
                    filename = f'{cik}_{attempt}.http_error'
                    (cache / filename).write_bytes(body)
                    response.update(http_status=exc.code, error=type(exc).__name__, file=filename,
                                    sha256=sha(cache / filename), bytes=len(body))
                    stopped = exc.code == 429
                except (OSError, URLError, ValueError) as exc:
                    response.update(error=type(exc).__name__, detail=str(exc)[:300])
                entry['attempts'].append(response)
                if entry['status'] == 'downloaded' or stopped:
                    break
        entries.append(entry)
        # Durable per-issuer acquisition checkpoint, no invented success on interruption.
        dump(cache / 'progress.json', {'entries': entries, 'stopped_429': stopped})
    manifest = {'kind': 'B36_SEC_companyfacts_pilot', 'code_sha256': sha(Path(__file__)),
                'crosswalk': ISSUERS, 'entries': entries, 'stopped_429': stopped,
                'limit': {'issuers': 4, 'attempts_per_issuer': 2, 'timeout_seconds': 15, 'bytes_per_body': MAX_BYTES}}
    dump(cache / 'manifest.json', manifest)
    return {'cache_manifest_sha256': sha(cache / 'manifest.json'),
            'downloaded': sum(e['status'] == 'downloaded' for e in entries), 'issuers': len(entries)}


def valid_facts(value: dict, concept: str) -> list[dict]:
    """Keep filing-specific USD facts; future filing dates never enter extraction."""
    out = []
    facts = value.get('facts', {}).get('us-gaap', {}).get(concept, {}).get('units', {}).get('USD', [])
    for fact in facts:
        try:
            filed, end = date.fromisoformat(fact['filed']), date.fromisoformat(fact['end'])
            number = fact['val']
            if isinstance(number, bool) or not isinstance(number, (int, float)):
                continue
            import math
            if not math.isfinite(number) or filed >= date(2020, 1, 1) or end > filed or not fact.get('accn'):
                continue
            if fact.get('form') not in ('10-K', '10-K/A', '10-Q', '10-Q/A'):
                continue
            duration = None
            if CONCEPTS[concept] == 'annual':
                if fact['form'] not in ('10-K', '10-K/A'):
                    continue
                duration = (end - date.fromisoformat(fact['start'])).days
                if not 300 <= duration <= 400:
                    continue
            elif fact.get('start'):
                # Instant concepts must not smuggle duration measures into balance-sheet features.
                continue
            out.append({k: fact.get(k) for k in ('start', 'end', 'filed', 'accn', 'form', 'val')} | {'duration_days': duration})
        except (KeyError, TypeError, ValueError):
            continue
    return out


def select_fact(facts: list[dict], checkpoint: date) -> dict:
    eligible = [f for f in facts if date.fromisoformat(f['filed']) < checkpoint]
    if not eligible:
        return {'state': 'no_known_eligible_fact', 'value': None}
    latest_end = max(f['end'] for f in eligible)
    eligible = [f for f in eligible if f['end'] == latest_end]
    latest_filing = max(f['filed'] for f in eligible)
    eligible = [f for f in eligible if f['filed'] == latest_filing]
    if len({f['val'] for f in eligible}) != 1:
        return {'state': 'conflicting_same_period_filing_date', 'value': None}
    selected = sorted(eligible, key=lambda f: (f['accn'], f.get('start') or ''))[0]
    return {'state': 'observed', 'value': selected['val'], **selected}


def join_targets(trials: pd.DataFrame, design: pd.DataFrame) -> pd.DataFrame:
    """Reconcile date encodings without weakening exact historical keys."""
    trials, design = trials.copy(), design.copy()
    for frame in (trials, design):
        frame['first_public_date'] = pd.to_datetime(frame.first_public_date, errors='raise')
        if frame.first_public_date.isna().any():
            raise ValueError('Missing first-public date')
    joined = trials.merge(design, on=['nct_id', 'first_public_nct_version', 'first_public_date'],
                          how='left', validate='one_to_one', indicator=True)
    if (joined['_merge'] != 'both').any():
        raise ValueError('Exact first-public sponsor metadata missing')
    return joined.drop(columns='_merge')


def build(cache: Path, cache_sha: str, out: Path) -> dict:
    if sha(cache / 'manifest.json') != cache_sha:
        raise ValueError('Acquisition manifest pin mismatch')
    manifest = json.loads((cache / 'manifest.json').read_text())
    if manifest['crosswalk'] != ISSUERS or len(manifest['entries']) != 4:
        raise ValueError('Crosswalk/acquisition accounting mismatch')
    for entry in manifest['entries']:
        for attempt in entry['attempts']:
            if 'file' in attempt and sha(cache / attempt['file']) != attempt['sha256']:
                raise ValueError('Cached response changed')
    for path, expected in PINS.items():
        if sha(path) != expected:
            raise ValueError(f'Target input pin mismatch: {path.name}')
    trials = pd.read_parquet(B15 / 'development_rows.parquet', columns=['nct_id', 'first_public_nct_version', 'first_public_date'])
    design = pd.read_parquet(B12 / 'first_public_design_summary.parquet', columns=['nct_id', 'first_public_nct_version', 'first_public_date', 'lead_sponsor_name'])
    trials = join_targets(trials, design)
    if len(trials) != 112938 or trials.nct_id.duplicated().any():
        raise ValueError('Frozen target count/key mismatch')
    trials['sponsor_key'] = trials.lead_sponsor_name.map(issuer_key)
    issuer_facts, issuer_states = {}, {}
    for entry in manifest['entries']:
        sponsor = entry['sponsor']
        issuer_states[sponsor] = entry['status']
        if entry['status'] == 'downloaded':
            value = json.loads((cache / entry['file']).read_text())
            if value.get('cik') != ISSUERS[sponsor]['cik']:
                raise ValueError('Cached issuer mismatch')
            issuer_facts[sponsor] = {concept: valid_facts(value, concept) for concept in CONCEPTS}
    long_rows, wide_rows = [], []
    for trial in trials.itertuples(index=False):
        sponsor = trial.sponsor_key
        row = {'nct_id': trial.nct_id, 'first_public_nct_version': trial.first_public_nct_version,
               'first_public_date': trial.first_public_date, 'sponsor_key': sponsor,
               'cik': ISSUERS.get(sponsor, {}).get('cik'),
               'mapping_state': 'direct_name_candidate' if sponsor in ISSUERS else 'unmapped_sponsor'}
        checkpoint = pd.Timestamp(trial.first_public_date).date()
        for concept in CONCEPTS:
            state = 'unmapped_sponsor' if sponsor not in ISSUERS else 'source_unavailable'
            selected = select_fact(issuer_facts[sponsor][concept], checkpoint) if sponsor in issuer_facts else {'state': state, 'value': None}
            row[concept], row[concept + '_state'] = selected['value'], selected['state']
            if sponsor in ISSUERS:
                long_rows.append({'nct_id': trial.nct_id, 'checkpoint': str(checkpoint), 'sponsor_key': sponsor,
                                  'cik': ISSUERS[sponsor]['cik'], 'concept': concept, 'unit': 'USD', **selected})
        wide_rows.append(row)
    out = fresh(out, 'processed')
    wide, long = pd.DataFrame(wide_rows), pd.DataFrame(long_rows)
    wide.to_parquet(out / 'financial_features.parquet', index=False)
    long.to_parquet(out / 'financial_facts.parquet', index=False)
    report = {'target_rows': len(wide), 'mapped_target_rows': int(wide.cik.notna().sum()),
              'downloaded_issuers': len(issuer_facts), 'issuer_states': issuer_states,
              'concept_states': {c: wide[c + '_state'].value_counts().to_dict() for c in CONCEPTS},
              'boundary': 'Four direct-name issuer candidates; consolidated finance, not trial budgets. No model or financial-value zero imputation.'}
    dump(out / 'report.json', report)
    dump(out / 'manifest.json', {'cache_sha256': cache_sha, 'code_sha256': sha(Path(__file__)),
         'target_input_sha256': {str(p.relative_to(ROOT)): h for p, h in PINS.items()},
         'output_sha256': {p.name: sha(p) for p in sorted(out.iterdir())}})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='stage', required=True)
    acq = sub.add_parser('acquire'); acq.add_argument('--cache', type=Path, required=True)
    extract = sub.add_parser('build'); extract.add_argument('--cache', type=Path, required=True)
    extract.add_argument('--cache-sha256', required=True); extract.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = acquire(args.cache) if args.stage == 'acquire' else build(args.cache, args.cache_sha256, args.out)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
