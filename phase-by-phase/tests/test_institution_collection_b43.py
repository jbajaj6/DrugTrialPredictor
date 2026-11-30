import io
import zipfile

import pandas as pd
import pytest

from phase_by_phase import institution_collection_b43 as b


def page(funding=120, awards=2, control=120, grouped=999):
    return f'''<select id="fy"><option value="2018" selected>2018</option></select>
    Data frozen as of 10/12/2018. Data released on 12/31/2018
    <table id="orgtable"><thead><tr>{''.join('<th>'+x+'</th>' for x in ['Organization','City','State','Country','Awards','Funding'])}</tr></thead>
    <tbody><tr><td><a href="javascript:goToOrgFM('1234567','n');">Hospital</a></td><td>City</td><td>NY</td><td>US</td><td>{awards}</td><td>${funding}</td></tr></tbody></table>
    <table id="mainorgtable"><tr><td>${grouped}</td></tr></table>
    <table id="locationsortable"><tr class="sortbottom"><td>Total</td><td>{awards}</td><td>${control}</td></tr></table>'''.encode()


META=dict(url='https://report.nih.gov/award/index.cfm?fy=2018',sha256='a'*64,key='test')


def test_only_direct_source_table_not_parent_rollup():
    raw,facts,a=b.parse_nih_table(page(),2018,META)
    assert len(raw)==1 and a['funding']==120
    assert facts.loc[facts.metric=='nih_funding_usd','value'].iloc[0]==120
    assert set(facts.entity_key)=={'nih:1234567'}
    assert set(facts.available_date)=={'2018-12-31'}
    assert set(facts.vintage_state)=={'current_historical_download_original_vintage_unproven'}


def test_source_total_mismatch_fails_not_zero():
    with pytest.raises(ValueError,match='annual total mismatch'):
        b.parse_nih_table(page(control=121),2018,META)


def test_source_fiscal_year_mismatch_fails():
    with pytest.raises(ValueError,match='fiscal-year'):
        b.parse_nih_table(page(),2017,META)


def test_unknown_is_not_zero_and_punctuation_is_not_identity():
    assert b.exact_name(' HOSPITAL  A ')==b.exact_name('hospital a')
    assert b.exact_name('Hospital-A')!=b.exact_name('Hospital A')
    with pytest.raises(ValueError):
        b.integer('unknown')
    assert b.integer('$0')==0


def nsf_zip(rows):
    f=io.BytesIO()
    with zipfile.ZipFile(f,'w') as z:
        z.writestr('herd.csv',pd.DataFrame(rows).to_csv(index=False))
    return f.getvalue()


def row(**kw):
    return dict(inst_id='000123',year='2018',inst_name_long='University A',inst_state_code='NY',question='Source',row='Total',column='',data='150',status='',**kw)


def test_nsf_exact_question_selector_and_no_unit_rescale():
    r=row();other={**r,'question':'Equipment','data':'900'}
    raw,facts,a=b.parse_nsf(nsf_zip([r,other]),2018,META,dict(url='https://ncses.nsf.gov/guide',sha256='b'*64))
    assert len(raw)==2 and len(facts)==1
    assert facts.value.iloc[0]==150 and facts.reported_unit.iloc[0]=='USD_thousands'
    assert facts.available_date.iloc[0] is None


def test_nsf_missing_flag_preserves_unknown_not_reported_zero():
    r={**row(),'status':'n','data':'0'}
    _,facts,_=b.parse_nsf(nsf_zip([r]),2018,META,dict(url='https://ncses.nsf.gov/guide',sha256='b'*64))
    assert facts.value.iloc[0] is None


def test_legacy_boundary_and_science_only_separate():
    r={**row(),'year':'2006','fice':'000123','fice_combined':'000999'}
    del r['inst_id']
    _,facts,_=b.parse_nsf(nsf_zip([r]),2006,META,dict(url='https://ncses.nsf.gov/guide',sha256='b'*64))
    assert facts.metric.iloc[0]=='nsf_se_rd_thousands'
    assert not facts.boundary_eligible.iloc[0]


def test_nsf_duplicate_selected_institution_metric_fails():
    with pytest.raises(ValueError,match='duplicate NSF'):
        b.parse_nsf(nsf_zip([row(),row()]),2018,META,dict(url='https://ncses.nsf.gov/guide',sha256='b'*64))


def test_historical_windows_encoding_and_unknown_actual_fiscal_end():
    stream=io.BytesIO()
    r={**row(),'inst_name_long':'University’s Campus'}
    with zipfile.ZipFile(stream,'w') as z:
        z.writestr('herd.csv',pd.DataFrame([r]).to_csv(index=False).encode('cp1252'))
    raw,facts,a=b.parse_nsf(stream.getvalue(),2018,META,dict(url='https://ncses.nsf.gov/guide',sha256='b'*64))
    assert raw.inst_name_long.iloc[0]=='University’s Campus'
    assert a['csv_encoding']=='cp1252'
    assert facts.source_period_end.iloc[0] is None
    assert facts.source_period_end_upper_bound.iloc[0]=='2018-12-31'
