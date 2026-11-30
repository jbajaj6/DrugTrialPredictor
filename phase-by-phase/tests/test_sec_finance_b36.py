"""Historical financial availability and bounded acquisition counterexamples."""
from datetime import date
from io import BytesIO
import json
import ssl
from urllib.error import HTTPError

import pytest
import pandas as pd

from phase_by_phase import sec_finance_b36 as b


def fact(**changes):
    return {'end': '2015-12-31', 'filed': '2016-02-15', 'form': '10-K',
            'accn': 'source-1', 'val': 100, **changes}


def company(concept, facts, unit='USD'):
    return {'facts': {'us-gaap': {concept: {'units': {unit: facts}}}}}


def test_filing_availability_not_period_date_and_same_day():
    rows = b.valid_facts(company('Assets', [fact()]), 'Assets')
    assert b.select_fact(rows, date(2016, 1, 1))['value'] is None
    assert b.select_fact(rows, date(2016, 2, 15))['value'] is None
    assert b.select_fact(rows, date(2016, 2, 16))['value'] == 100


def test_later_restatement_does_not_enter_earlier_checkpoint():
    rows = b.valid_facts(company('Assets', [fact(), fact(filed='2017-02-15', val=900)]), 'Assets')
    assert b.select_fact(rows, date(2016, 3, 1))['value'] == 100
    assert b.select_fact(rows, date(2017, 3, 1))['value'] == 900


def test_conflicting_same_period_filing_stays_unknown():
    rows = b.valid_facts(company('Assets', [fact(), fact(val=200, accn='source-2')]), 'Assets')
    selected = b.select_fact(rows, date(2016, 3, 1))
    assert selected['value'] is None and selected['state'].startswith('conflicting')


def test_latest_period_then_latest_filing_and_deduplicated_value():
    rows = b.valid_facts(company('Assets', [fact(), fact(),
        fact(end='2014-12-31', filed='2018-01-01', val=900),
        fact(end='2016-03-31', filed='2016-05-01', form='10-Q', val=300)]), 'Assets')
    assert b.select_fact(rows, date(2018, 2, 1))['value'] == 300


@pytest.mark.parametrize('change', [
    {'filed': '2020-01-01'}, {'end': '2017-01-01'}, {'val': float('nan')},
    {'val': True}, {'form': '8-K'}, {'accn': ''}, {'start': '2015-01-01'},
])
def test_instant_invalid_facts_not_extracted(change):
    assert b.valid_facts(company('Assets', [fact(**change)]), 'Assets') == []


def test_no_currency_mixing_or_quarter_ytd_annual_sum():
    concept = 'ResearchAndDevelopmentExpense'
    annual = fact(start='2015-01-01')
    assert len(b.valid_facts(company(concept, [annual]), concept)) == 1
    for change in ({'start': '2015-10-01'}, {'form': '10-Q'}, {'start': '2013-01-01'}):
        assert not b.valid_facts(company(concept, [{**annual, **change}]), concept)
    assert not b.valid_facts(company(concept, [annual], 'EUR'), concept)


def test_exact_direct_names_no_subsidiary_or_fuzzy_parent():
    assert b.issuer_key(' Pfizer ') in b.ISSUERS
    assert b.issuer_key('Wyeth is now a wholly owned subsidiary of Pfizer') not in b.ISSUERS
    assert b.issuer_key('Janssen Research & Development, LLC') not in b.ISSUERS
    assert b.issuer_key(None) is None


def test_join_date_encoding_reconciled_but_future_version_rejected():
    target = pd.DataFrame({'nct_id': ['SYN1'], 'first_public_nct_version': [0],
                           'first_public_date': pd.to_datetime(['2016-01-01'])})
    design = target.copy()
    design['first_public_date'] = [date(2016, 1, 1)]
    design['lead_sponsor_name'] = ['Pfizer']
    assert b.join_targets(target, design).lead_sponsor_name.tolist() == ['Pfizer']
    design['first_public_nct_version'] = [1]
    with pytest.raises(ValueError, match='Exact first-public'):
        b.join_targets(target, design)


def test_output_refuses_existing_or_broad_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(b, 'ROOT', tmp_path)
    with pytest.raises(ValueError):
        b.fresh(tmp_path, 'processed')
    path = tmp_path / 'data/processed/b36_fixture'
    b.fresh(path, 'processed')
    with pytest.raises(FileExistsError):
        b.fresh(path, 'processed')


def test_mock_acquisition429_stops_and_preserves_unknowns(tmp_path, monkeypatch):
    monkeypatch.setattr(b, 'ROOT', tmp_path)
    monkeypatch.setattr(b.time, 'sleep', lambda _: None)
    calls = []
    def fail(request, timeout, context):
        assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED
        calls.append(request.full_url)
        raise HTTPError(request.full_url, 429, 'rate limited', {}, BytesIO(b'limited'))
    monkeypatch.setattr(b, 'urlopen', fail)
    cache = tmp_path / 'data/raw/b36_fixture'
    result = b.acquire(cache)
    assert len(calls) == 1 and result['downloaded'] == 0
    saved = json.loads((cache / 'manifest.json').read_text())
    assert len(saved['entries']) == 4 and saved['stopped_429']
    assert saved['entries'][1]['status'] == 'not_attempted_after_429'
    first = saved['entries'][0]['attempts'][0]
    assert b.sha(cache / first['file']) == first['sha256']
