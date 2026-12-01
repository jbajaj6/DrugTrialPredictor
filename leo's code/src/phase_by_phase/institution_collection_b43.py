"""B43 official annual-file acquisition; no trial outcomes or model fitting.

This is the discovered XLS/ZIP route, not a repair of B41's HTML parser.
Immutable cache records and raw rows are retained before reviewed adapters run.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import ssl
import time
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import certifi
import duckdb
import pandas as pd
from bs4 import BeautifulSoup

from .institution_resources_b41 import authenticate, canonical, connect, digest, PROJECTION, TARGET, ROOT, KEYS

CATALOG = 'https://ncses.nsf.gov/explore-data/microdata/higher-education-research-development'
NIH_PAGE = 'https://report.nih.gov/award/index.cfm?ot=&fy={year}&state=&ic=&fm=&orgid=&distr=&rfa=&om=n&pid='
OFFICIAL_DOMAINS=['nih.gov','nsf.gov','mdanderson.org','massgeneralbrigham.org','hopkinsmedicine.org','wustl.edu']


def json_write(path, obj):
    with Path(path).open('x') as f:
        json.dump(obj, f, indent=2, sort_keys=True, default=str, allow_nan=False)
        f.write('\n')


def cache_get(cache: Path, key: str, url: str) -> dict:
    """One identified official request; no retry and no TLS/domain bypass."""
    if not re.fullmatch(r'[a-z0-9_]+', key):
        raise ValueError('unsafe key')
    u = urllib.parse.urlsplit(url)
    if u.scheme != 'https' or not any(u.hostname == d or (u.hostname or '').endswith('.'+d) for d in OFFICIAL_DOMAINS):
        raise ValueError('nonofficial URL')
    cache.mkdir(parents=True, exist_ok=True)
    meta = cache/(key+'.json')
    if meta.exists():
        rec = json.loads(meta.read_text())
        if rec['url'] != url or rec.get('sha256') and digest(cache/rec['body_file']) != rec['sha256']:
            raise ValueError('cache mismatch')
        return rec
    rec = dict(url=url, key=key, requested_utc=datetime.now(timezone.utc).isoformat())
    start = time.monotonic()
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'B43 academic institutional-resource research; one cached request per annual source','Accept':'*/*'})
        with urllib.request.urlopen(req, context=ssl.create_default_context(cafile=certifi.where()), timeout=40) as r:
            final = urllib.parse.urlsplit(r.url)
            if not any(final.hostname == d or (final.hostname or '').endswith('.'+d) for d in OFFICIAL_DOMAINS):
                raise ValueError('nonofficial redirect')
            body = r.read(60_000_001)
            if len(body)>60_000_000:
                raise ValueError('source exceeds bound')
            rec.update(http_status=r.status, final_url=r.url, headers=dict(r.headers), body_file=key+'.body', sha256=hashlib.sha256(body).hexdigest(), bytes=len(body), state='downloaded_unvalidated')
            (cache/rec['body_file']).write_bytes(body)
    except Exception as exc:
        rec.update(state='access_failed', error=repr(exc))
    rec['elapsed_seconds'] = time.monotonic()-start
    json_write(meta, rec)
    return rec


def body(cache, rec):
    if rec['state'] != 'downloaded_unvalidated':
        raise ValueError('failed source '+str(rec))
    data=(cache/rec['body_file']).read_bytes()
    if hashlib.sha256(data).hexdigest()!=rec['sha256']:
        raise ValueError('raw source hash mismatch')
    return data


def links(html, base):
    return sorted(set(urllib.parse.urljoin(base, x) for x in re.findall(r'href\s*=\s*[\"\']([^\"\']+)',html,re.I)))


def exact_name(value):
    """Case and whitespace only; no fuzzy/suffix/parent or punctuation merge."""
    return ' '.join(str(value).casefold().split())


def integer(text):
    if not re.fullmatch(r'\$?-?[0-9,]+', text.strip()):
        raise ValueError('nonnumeric reported total '+repr(text))
    return int(text.strip().replace('$','').replace(',',''))


def parse_nih_table(data: bytes, year: int, meta: dict):
    """Only the complete, ungrouped #orgtable; never #mainorgtable rollups.

    An organization may have multiple source location rows. We retain those
    rows and sum only their identical source-reported entity ID, never families.
    """
    soup=BeautifulSoup(data,'html.parser')
    tables=soup.select('table#orgtable')
    if len(tables)!=1:
        raise ValueError('missing/duplicate direct organization table')
    table=tables[0]
    heads=[x.get_text(' ',strip=True) for x in table.select('thead th')]
    if heads!=['Organization','City','State','Country','Awards','Funding']:
        raise ValueError('unexpected direct table schema')
    selected=soup.select_one('select#fy option[selected]') or soup.select_one('select[name=fy] option[selected]')
    if selected is not None and str(year)!=selected.get('value'):
        raise ValueError('NIH fiscal-year response mismatch')
    text=soup.get_text(' ',strip=True)
    released=re.search(r'Data released on\s+(\d{1,2}/\d{1,2}/\d{4})',text)
    available=datetime.strptime(released[1],'%m/%d/%Y').date().isoformat() if released else None
    frozen=re.search(r'Data frozen as of\s+(\d{1,2}/\d{1,2}/\d{4})',text)
    raw=[]
    for ordinal,tr in enumerate(table.select('tbody > tr'),start=1):
        cells=tr.find_all('td',recursive=False)
        if len(cells)!=6:
            raise ValueError('nonflat NIH row')
        vals=[c.get_text(' ',strip=True) for c in cells]
        link=cells[0].find('a',href=True)
        m=re.fullmatch(r"javascript:goToOrgFM\('([0-9]+)','n'\);",link['href'] if link else '')
        if not m:
            raise ValueError('missing real NIH source organization ID')
        raw.append(dict(entity_key='nih:'+m[1],nih_ipf=m[1],source_name=vals[0],city=vals[1],state=vals[2],country=vals[3],
                        awards=integer(vals[4]),funding=integer(vals[5]),source_fy=year,source_row_key=f'#orgtable:tbody:{ordinal}',raw_row_html=str(tr)))
    rows=pd.DataFrame(raw)
    control=soup.select('#locationsortable tr.sortbottom')
    if len(control)!=1:
        raise ValueError('missing independent location control total')
    cv=[c.get_text(' ',strip=True) for c in control[0].find_all('td',recursive=False)]
    if cv[0]!='Total' or integer(cv[1])!=int(rows.awards.sum()) or integer(cv[2])!=int(rows.funding.sum()):
        raise ValueError(f'NIH organization/location annual total mismatch FY{year}: rows={len(rows)}, awards={int(rows.awards.sum())}, funding={int(rows.funding.sum())}, control={cv}')
    # Source internal cross-tab discrepancy is explicit, never hidden by XLS.
    other=soup.select_one('#fundingtable tr.sortbottom')
    other_values=[c.get_text(' ',strip=True) for c in other.find_all('td',recursive=False)] if other else []
    discrepancy=bool(other_values and integer(other_values[2])!=int(rows.funding.sum()))
    audit=dict(year=year,rows=len(rows),entities=int(rows.entity_key.nunique()),funding=int(rows.funding.sum()),awards=int(rows.awards.sum()),location_control_verified=True,
               other_funding_tab_total=integer(other_values[2]) if other_values else None,other_tab_discrepancy=discrepancy,
               released=available,frozen=frozen[1] if frozen else None)
    facts=[]
    for entity,g in rows.groupby('entity_key',sort=True):
        for metric,col,unit in [('nih_funding_usd','funding','USD'),('nih_awards','awards','awards')]:
            facts.append(dict(source='nih_frozen_awards',entity_key=entity,nih_ipf=g.nih_ipf.iloc[0],source_fy=year,source_name=g.source_name.iloc[0],
                source_names_json=json.dumps(sorted(g.source_name.unique())),metric=metric,value=int(g[col].sum()),reported_unit=unit,
                source_period_start=f'{year-1}-10-01',source_period_end=f'{year}-09-30',source_period_end_upper_bound=f'{year}-09-30',period_end_basis='documented_federal_fiscal_year',available_date=available,date_basis='documented_exact_release' if available else 'unknown',
                availability_evidence_url=meta['url'],availability_evidence_sha256=meta['sha256'],vintage_state='current_historical_download_original_vintage_unproven',
                revision_flag='possible_corrections',imputation_flag='',institution_level='direct_source_organization',funding_source='NIH',field='all_reported',
                mechanism='all_selected',arra_excluded=True,rollup='none',source_url=meta['url'],raw_sha256=meta['sha256'],source_row_key=json.dumps(g.source_row_key.tolist()),
                source_internal_tab_discrepancy=discrepancy,boundary_eligible=True))
    return rows,pd.DataFrame(facts),audit


def parse_nsf(data: bytes, year: int, meta: dict, guide: dict):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names=[n for n in z.namelist() if n.endswith('.csv')]
        if len(names)!=1 or z.getinfo(names[0]).file_size>150_000_000:
            raise ValueError('unexpected NSF CSV member')
        member=names[0]
        csv_bytes=z.read(member)
        try:
            csv_text=csv_bytes.decode('utf-8-sig');encoding='utf-8-sig'
        except UnicodeDecodeError:
            # Some official historical annuals use Windows smart apostrophes.
            # Strict deterministic decoding, never replacement/lossy errors.
            csv_text=csv_bytes.decode('cp1252');encoding='cp1252'
        raw=pd.read_csv(io.StringIO(csv_text),dtype=str,keep_default_na=False)
    required={'year','inst_name_long','question','row','column','data','status'}
    if not required.issubset(raw.columns) or set(raw.year)!={str(year)}:
        raise ValueError('NSF schema/year mismatch')
    idcol='inst_id' if 'inst_id' in raw else 'fice'
    if idcol not in raw:
        raise ValueError('missing real NSF institution ID')
    raw['source_row_key']=[f'{member}:csv:{i+2}' for i in range(len(raw))]
    raw['metric']=''
    source=(raw.question=='Source') & (raw.row=='Total') & (raw.column=='')
    raw.loc[source,'metric']='nsf_all_rd_thousands' if year>=2010 else 'nsf_se_rd_thousands'
    raw.loc[(raw.question=='Medical school expenditures') & (raw.row=='Total') & (raw.column==''),'metric']='nsf_medical_school_rd_thousands'
    fieldq=raw.question.isin(['Expenditures by field','Expenditures by S&E field'])
    raw.loc[fieldq & (raw.row=='Life sciences, all') & (raw.column=='Total'),'metric']='nsf_life_sciences_rd_thousands'
    raw.loc[fieldq & raw.row.isin(['Life sciences, medical sciences','Life sciences, health sciences']) & (raw.column=='Total'),'metric']='nsf_health_medical_rd_thousands'
    selected=raw[raw.metric!=''].copy()
    if selected.empty or selected.duplicated([idcol,'metric']).any():
        raise ValueError('missing/duplicate NSF exact selected metric')
    # The current correction notice proves a prior-release-year bound only for
    # FY2010–16. It does NOT establish original-vintage values or every old year.
    available='2018-12-31' if 2010<=year<=2016 else None
    facts=[]
    for _,r in selected.iterrows():
        combined=r.get('fice_combined','000000')
        boundary=combined in ['','000000'] and r.get('inst_state_code',r.get('inst_state',''))!='??'
        val=pd.to_numeric(r['data'],errors='coerce')
        facts.append(dict(source='nsf_herd' if year>=2010 else 'nsf_academic_rd',entity_key='nsf:'+r[idcol],nih_ipf=None,source_fy=year,source_name=r.inst_name_long,
            source_names_json=json.dumps([r.inst_name_long]),metric=r.metric,value=float(val) if pd.notna(val) and r.status!='n' else None,reported_unit='USD_thousands',
            source_period_start=None,source_period_end=None,source_period_end_upper_bound=f'{year}-12-31',period_end_basis='conservative_calendar_year_upper_bound_actual_institution_period_unknown',available_date=available,date_basis='documented_prior_release_year_bound' if available else 'unknown',
            availability_evidence_url=CATALOG,availability_evidence_sha256=None,vintage_state='current_revised_historical_series',revision_flag='prior_year_corrections_and_retroimputation_possible',
            imputation_flag=r.status,institution_level='institution_reported_boundary',funding_source='all_sources',field=r['row'],mechanism='R&D_expenditure',arra_excluded=None,
            rollup='combined_or_aggregate_excluded' if not boundary else 'none',source_url=meta['url'],raw_sha256=meta['sha256'],source_row_key=r.source_row_key,
            dictionary_url=guide['url'],dictionary_sha256=guide['sha256'],source_internal_tab_discrepancy=False,boundary_eligible=boundary))
    audit=dict(year=year,raw_rows=len(raw),selected_rows=len(selected),total_rows=int(source.sum()),total_reported=float(pd.to_numeric(raw.loc[source,'data'],errors='coerce').sum()),
               id_column=idcol,cache_key=meta['key'],csv_encoding=encoding,combined_boundary_excluded=int(sum(not f['boundary_eligible'] for f in facts)))
    return raw,pd.DataFrame(facts),audit


def finish(out: Path, kind, **kwargs):
    manifest=dict(kind=kind,code_sha256=digest(Path(__file__)),duckdb_memory_limit='2GiB',duckdb_threads=2,spill_allowed_bytes=0,
                  output_sha256={p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file()},**kwargs)
    json_write(out/'manifest.json',manifest)
    return manifest


def identity_research(cache: Path):
    """Official high-coverage research queue, never automatic family identity."""
    items=[
        ('mdanderson','M.D. Anderson Cancer Center','https://www.mdanderson.org/about-md-anderson/facts-history/who-was-md-anderson.html',
         'Official history dates full institutional name to1988; plausible abbreviated alias, pending source-year IPF/reporting-boundary verification.'),
        ('mgh','Massachusetts General Hospital','https://www.massgeneralbrigham.org/en/about/massachusetts-general-hospital',
         'Teaching affiliation with Harvard is not identity; retain hospital direct NIH entity separately, do not sum Harvard.'),
        ('kimmel','Sidney Kimmel Comprehensive Cancer Center at Johns Hopkins','https://www.hopkinsmedicine.org/kimmel-cancer-center/about-us',
         'Official history names center after2001gift and university relationship; component not whole-university identity, family mapping unapproved.'),
        ('washu','Washington University School of Medicine','https://cardiology.wustl.edu/about/washington-university-school-medicine/',
         'Official school history dates formation1891; medical-school component is not automatic university-wide spending identity.')]
    result=[]
    for key,name,url,note in items:
        rec=cache_get(cache,'identity_'+key,url)
        result.append(dict(raw_name=name,note=note,evidence=rec,match_state='research_candidate_only_not_feature_eligible'))
    path=cache/'identity_research.json'
    if not path.exists():
        json_write(path,result)
    return result


def clean(cache: Path, out: Path, years: list[int]):
    auth=authenticate()
    out.mkdir(exist_ok=False,parents=True)
    guide=json.loads((cache/'nsf_guide.json').read_text())
    if digest(cache/guide['body_file'])!=guide['sha256']:
        raise ValueError('guide mutated')
    faq=cache_get(cache,'nih_faq','https://report.nih.gov/faqs')
    faq_text=BeautifulSoup(body(cache,faq),'html.parser').get_text(' ',strip=True)
    if "prior fiscal year's data are typically posted to RePORT by the end of December" not in faq_text:
        raise ValueError('NIH annual release policy evidence absent')
    facts=[];audits=[]
    for year in years:
        meta=json.loads((cache/f'nih_page_{year}.json').read_text())
        try:
            raw,f,a=parse_nih_table(body(cache,meta),year,meta)
        except ValueError as exc:
            if 'annual total mismatch' not in str(exc):
                raise
            # A failed annual reconciliation invalidates that annual only.
            # Keep the acquired page and explicit failure; never synthesize zero.
            audits.append(dict(source='nih',year=year,state='excluded_annual_source_control_mismatch',error=str(exc),raw_sha256=meta['sha256']))
        else:
            missing=f.available_date.isna()
            f.loc[missing,'available_date']=f'{year}-12-31'
            f.loc[missing,'date_basis']='annual_release_policy_FY_Dec31_assumption'
            f.loc[missing,'availability_evidence_url']=faq['url']
            f.loc[missing,'availability_evidence_sha256']=faq['sha256']
            raw.to_parquet(out/f'nih_raw_rows_{year}.parquet',index=False); facts.append(f);audits.append(dict(source='nih',state='annual_control_verified',**a))
        for path in sorted(cache.glob(f'nsf_annual_{year}*.json')):
            meta=json.loads(path.read_text());raw,f,a=parse_nsf(body(cache,meta),year,meta,guide)
            raw.to_parquet(out/(meta['key']+'_raw_rows.parquet'),index=False);facts.append(f);audits.append(dict(source='nsf',**a))
    facts=pd.concat(facts,ignore_index=True)
    catalog=json.loads((cache/'nsf_catalog.json').read_text())
    facts.loc[facts.source.str.startswith('nsf'),'availability_evidence_sha256']=catalog['sha256']
    facts.to_parquet(out/'resource_facts.parquet',index=False)
    json_write(out/'source_audit.json',audits)
    return finish(out,'B43_actual_annual_facts',authentication=auth,raw_cache=str(cache.resolve()),raw_cache_metadata_sha256={p.name:digest(p) for p in cache.glob('*.json')},
                  fact_rows=len(facts),numeric_fact_rows=int(facts.value.notna().sum()),years=years,strict_original_vintage_proven=False)


def features(facts_dir: Path, out: Path):
    auth=authenticate()
    out.mkdir(exist_ok=False,parents=True)
    with connect() as con:
        targets=con.from_parquet(str(TARGET)).project(','.join(PROJECTION)).df()
    facts=pd.read_parquet(facts_dir/'resource_facts.parquet')
    names=[]
    for _,r in facts[['source','entity_key','source_fy','source_names_json','source_url','raw_sha256','boundary_eligible']].drop_duplicates().iterrows():
        if r.boundary_eligible:
            for name in json.loads(r.source_names_json):
                names.append(dict(source=r.source,entity_key=r.entity_key,source_fy=r.source_fy,source_name=name,name_key=exact_name(name),evidence_url=r.source_url,evidence_sha256=r.raw_sha256))
    catalog=pd.DataFrame(names).drop_duplicates()
    sponsors=targets[['lead_sponsor_name']].drop_duplicates().copy();sponsors['name_key']=sponsors.lead_sponsor_name.map(exact_name)
    candidate=sponsors.merge(catalog,on='name_key',how='inner')
    # Unique within source/FY; same spelling under multiple source IDs is unknown.
    n=candidate.groupby(['lead_sponsor_name','source','source_fy']).entity_key.transform('nunique')
    ambiguous=candidate[n!=1].copy();matches=candidate[n==1].drop_duplicates(['lead_sponsor_name','source','source_fy','entity_key'])
    matches['match_method']='exact_case_whitespace_unique_annual_source_name'
    matches['relationship_state']='direct_source_entity_no_family_merge'
    matches.to_parquet(out/'identity_matches.parquet',index=False);ambiguous.to_parquet(out/'ambiguous_matches.parquet',index=False)
    targets['target_ordinal']=range(len(targets))
    metrics=sorted(facts.metric.unique());wide=targets[KEYS].copy();groups={k:[] for k in ['strict_coverage','strict_values','policy_coverage','policy_values']}
    selected=[]
    with connect() as con:
        con.register('targets',targets);con.register('matches',matches);con.register('facts',facts)
        for policy in ['strict','policy']:
            original=" AND f.vintage_state='original_vintage_verified'" if policy=='strict' else ''
            rows=con.execute("""SELECT t.target_ordinal,t.nct_id,t.first_public_nct_version,t.first_public_date,
                f.*,m.match_method,year(t.first_public_date)-f.source_fy AS source_age_years
                FROM targets t JOIN matches m ON t.lead_sponsor_name=m.lead_sponsor_name
                JOIN facts f ON m.source=f.source AND m.entity_key=f.entity_key AND m.source_fy=f.source_fy
                WHERE f.boundary_eligible AND f.value IS NOT NULL AND f.available_date IS NOT NULL
                AND CAST(f.available_date AS DATE)<CAST(t.first_public_date AS DATE)
                AND f.source_fy<year(t.first_public_date) AND CAST(f.source_period_end_upper_bound AS DATE)<CAST(t.first_public_date AS DATE)"""+original+"""
                QUALIFY row_number() OVER(PARTITION BY t.target_ordinal,f.metric ORDER BY f.source_fy DESC,CAST(f.available_date AS DATE) DESC)=1
                """).df()
            rows['feature_policy']=policy;selected.append(rows)
            for metric in metrics:
                vals=rows[rows.metric==metric].set_index('target_ordinal')
                cov=f'b43_{policy}_{metric}_observed';value=f'b43_{policy}_{metric}_value';age=f'b43_{policy}_{metric}_age_years'
                wide[cov]=wide.index.isin(vals.index).astype('int8')
                wide[value]=wide.index.map(vals.value);wide[age]=wide.index.map(vals.source_age_years)
                groups[policy+'_coverage'].append(cov);groups[policy+'_values'] += [value,age]
    if len(wide)!=auth['expected_rows'] or wide.duplicated(KEYS).any():
        raise ValueError('wide exact key mismatch')
    for columns in groups.values():
        if any(not pd.api.types.is_numeric_dtype(wide[c]) for c in columns):
            raise ValueError('nonnumeric allowlist')
    wide.to_parquet(out/'institution_wide.parquet',index=False)
    long=pd.concat(selected,ignore_index=True);long.to_parquet(out/'selected_resource_facts.parquet',index=False)
    coverage=targets[['target_ordinal','lead_sponsor_class','phase_category','first_public_date']].copy()
    coverage['prediction_year']=pd.to_datetime(coverage.first_public_date).dt.year
    for policy in ['strict','policy']:
        coverage[policy+'_any_observed']=wide[groups[policy+'_coverage']].max(axis=1).astype('int8')
    funnel=coverage.groupby(['prediction_year','lead_sponsor_class','phase_category']).agg(target_rows=('target_ordinal','size'),strict_observed=('strict_any_observed','sum'),policy_observed=('policy_any_observed','sum')).reset_index()
    funnel.to_parquet(out/'coverage_funnel.parquet',index=False)
    counts=dict(target_rows=len(wide),unique_nct=int(wide.nct_id.nunique()),source_fact_rows=len(facts),annual_identity_matches=len(matches),matched_sponsor_names=int(matches.lead_sponsor_name.nunique()),
                strict_observed=int(coverage.strict_any_observed.sum()),policy_observed=int(coverage.policy_any_observed.sum()),selected_fact_rows=len(long),
                per_metric_policy_observed={metric:int(wide[f'b43_policy_{metric}_observed'].sum()) for metric in metrics})
    json_write(out/'coverage_counts.json',counts)
    return finish(out,'B43_institution_wide',authentication=auth,wide_file='institution_wide.parquet',feature_groups=groups,facts_manifest_sha256=digest(facts_dir/'manifest.json'),
                  exact_key_source_sha256=digest(TARGET),counts=counts,strict_status='noninformative_original_vintage_unproven',policy_status='current_historical_revision_sensitivity_not_original_asof',
                  gaps=['pre2003carry_not_acquired','no_fuzzy_or_family_alias_autoacceptance','NSF_release_bounds_onlyFY2010to2016_from_catalog_correction_notice','source_period_end_NSF_conservative_calendar_year_bound'])


def discover(cache: Path, years: list[int], pilot: bool = False):
    auth = authenticate()
    with connect() as con:
        targets = con.from_parquet(str(TARGET)).project(','.join(PROJECTION)).df()
    if len(targets)!=112938 or targets.nct_id.nunique()!=112938:
        raise ValueError('target key mismatch')
    catalog = cache_get(cache, 'nsf_catalog', CATALOG)
    catalog_links = links(body(cache,catalog).decode(), CATALOG)
    records = []
    for year in years:
        page = cache_get(cache, f'nih_page_{year}', NIH_PAGE.format(year=year))
        found = [u for u in links(body(cache,page).decode(),page['url']) if re.search(r'/Worldwide'+str(year)+r'\.xls$',u,re.I)]
        if len(found)!=1:
            raise ValueError(f'NIH official workbook link ambiguous {year}: {found}')
        records.append(dict(source='nih_page',year=year,metadata=page,discovery_key=page['key']))
        if pilot:
            annual = cache_get(cache,f'nih_annual_{year}',found[0])
            records.append(dict(source='nih',year=year,metadata=annual,discovery_key=page['key']))
        # The official export dialog identifies its annual organization-table
        # export endpoint. No project sums or HTML pagination are reconstructed.
        if pilot:
            dialog_url=urllib.parse.urljoin(page['url'],'export_dialog.cfm?'+urllib.parse.urlencode(dict(ot='',fy=year,state='',ic='',fm='',orgid='',distr='',rfa='',om='n',pid='',myg='',exporting='org')))
            dialog=cache_get(cache,f'nih_dialog_{year}',dialog_url)
            export_urls=re.findall(r"export\.cfm\?[^'\"\]\s]+",body(cache,dialog).decode())
            export_urls=sorted(set(urllib.parse.urljoin(page['url'],u) for u in export_urls))
            if len(export_urls)!=1:
                raise ValueError('organization export endpoint absent or ambiguous')
            exported=cache_get(cache,f'nih_export_{year}',export_urls[0])
            xls=[u for u in links(body(cache,exported).decode(),exported['url']) if '/awardExcel/' in u and u.endswith('.xls')]
            if len(xls)!=1:
                raise ValueError('organization workbook absent or ambiguous')
            org=cache_get(cache,f'nih_org_{year}',xls[0])
            records.append(dict(source='nih_organization',year=year,metadata=org,discovery_key=exported['key']))
        candidates = [u for u in catalog_links if re.search(r'higher_education_r_and_d_'+str(year)+r'(?:_short)?\.zip$',u)]
        if not candidates:
            raise ValueError('NSF year absent from official catalog '+str(year))
        for u in candidates:
            key=f'nsf_annual_{year}'+('_short' if '_short.zip' in u else '')
            annual=cache_get(cache,key,u)
            records.append(dict(source='nsf',year=year,metadata=annual,discovery_key=catalog['key']))
    inventory=[]
    for r in records:
        entry={k:v for k,v in r.items() if k!='metadata'}
        entry.update(cache_key=r['metadata']['key'],url=r['metadata']['url'],sha256=r['metadata'].get('sha256'),state=r['metadata']['state'])
        if r['metadata']['state']!='downloaded_unvalidated':
            entry['error']=r['metadata']['error']
            inventory.append(entry)
            continue
        b=body(cache,r['metadata'])
        if r['source']=='nsf':
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                entry['members']=[dict(name=i.filename,bytes=i.file_size) for i in z.infolist()]
                entry['text_previews']={n:z.read(n)[:4000].decode('utf-8',errors='replace') for n in z.namelist() if n.lower().endswith(('.csv','.txt','.sas'))}
        else:
            if b.lstrip().startswith((b'<',b'\xef\xbb\xbf<')):
                entry['html_preview']=BeautifulSoup(b,'html.parser').get_text(' ',strip=True)[:3000]
            else:
                book=pd.ExcelFile(io.BytesIO(b))
                entry['sheets']={n:pd.read_excel(book,sheet_name=n,header=None).head(12).fillna('').values.tolist() for n in book.sheet_names}
        inventory.append(entry)
    result=dict(stage='discovered_actual_annual_files',authentication=auth,years=years,target_rows=len(targets),sponsor_names=int(targets.lead_sponsor_name.nunique()),inventory=inventory,code_sha256=digest(Path(__file__)))
    path=cache/('discovery_'+('pilot_' if pilot else '')+('_'.join(map(str,years)))+'.json')
    if not path.exists():
        json_write(path,result)
    print(json.dumps(dict(path=str(path),years=years,annual_files=len(records),downloaded_bytes=sum(r['metadata'].get('bytes',0) for r in records))))
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['discover','clean','features','identity-research'])
    p.add_argument('--cache',type=Path)
    p.add_argument('--years',type=int,nargs='+')
    p.add_argument('--out',type=Path)
    p.add_argument('--facts',type=Path)
    p.add_argument('--pilot',action='store_true')
    a=p.parse_args()
    if a.stage=='discover':
        discover(a.cache,a.years,a.pilot)
    elif a.stage=='clean':
        print(json.dumps(clean(a.cache,a.out,a.years),default=str))
    elif a.stage=='features':
        print(json.dumps(features(a.facts,a.out),default=str))
    else:
        print(json.dumps(identity_research(a.cache),default=str))


if __name__=='__main__':
    main()
