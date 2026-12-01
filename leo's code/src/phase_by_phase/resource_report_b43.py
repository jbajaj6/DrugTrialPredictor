"""Render measured source coverage and fixed-model results; never train or infer matches."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from html import escape
import json
import os
from pathlib import Path
from urllib.parse import quote

import duckdb

from . import completion_sponsor_b33 as base

ROOT = base.ROOT
TOTAL = 112938


def load(directory: Path, member: str):
    manifest = json.loads((directory / 'manifest.json').read_text())
    expected = manifest.get('output_sha256', {}).get(member)
    if not expected or base.digest(directory / member) != expected:
        raise ValueError('Unauthenticated report input: ' + str(directory / member))
    return json.loads((directory / member).read_text())


def table(headers, rows):
    return '<div class="table-wrap"><table><thead><tr>' + ''.join('<th>'+escape(str(x))+'</th>' for x in headers) + '</tr></thead><tbody>' + ''.join('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows) + '</tbody></table></div>'


def number(value):
    return 'Not available' if value is None else f'{value:,}'


def score(value):
    return 'Not estimable' if value is None else f'{value:.4f}'


def inspect_models(directory, kind, sec_sources, sec_features, institution, sec_approved=None):
    """Bind fitted results to these exact source artifacts before displaying scores."""
    manifest = json.loads((directory/'manifest.json').read_text())
    freeze = load(directory, 'freeze.json')
    if manifest.get('freeze_sha256') != base.digest(directory/'freeze.json'):
        raise ValueError('Model freeze binding mismatch')
    if kind == 'sec':
        if (freeze.get('features_sha256') != base.digest(sec_features/'manifest.json') or
                freeze.get('source_sha256') != base.digest(sec_sources/'manifest.json')):
            raise ValueError('SEC model lineage binding mismatch')
    else:
        if freeze.get('institution_manifest_sha256') != base.digest(institution/'manifest.json'):
            raise ValueError('Institution model lineage binding mismatch')
        if freeze.get('sec_feature_manifest') is not None:
            if sec_approved is False:
                raise ValueError('Cannot display unapproved combined SEC model scores')
            decision = freeze.get('decision', {})
            for key, path in [('sec_feature_manifest_sha256',sec_features),
                              ('sec_source_manifest_sha256',sec_sources)]:
                if decision.get(key) != base.digest(path/'manifest.json'):
                    raise ValueError('Combined model lineage binding mismatch')
    metrics = load(directory, 'aggregate_metrics.json')
    if any(row.get('n') != 20128 for row in metrics):
        raise ValueError('Model validation cohort must contain 20,128 rows')
    return metrics


def inspect_sec(sources: Path, features: Path):
    source = json.loads((sources/'manifest.json').read_text())
    feature = json.loads((features/'manifest.json').read_text())
    if feature['source_manifest_sha256'] != base.digest(sources/'manifest.json'):
        raise ValueError('SEC report lineage mismatch')
    coverage = load(features, 'coverage.json')
    usage = load(sources, 'resource_usage.json')
    states = load(sources, 'company_source_states.json')
    with duckdb.connect(config={'memory_limit':'1GiB','threads':'1','max_temp_directory_size':'0B'}) as con:
        path = str(features/'feature_rows.parquet')
        base_hash = feature['output_sha256']['feature_rows.parquet']
        if base.digest(Path(path)) != base_hash:
            raise ValueError('SEC feature hash mismatch')
        cols = [r[0] for r in con.execute('DESCRIBE SELECT * FROM read_parquet(?)',[path]).fetchall()]
        observed = [x for x in cols if x.startswith('sec_observed_')]
        expression = ' OR '.join(x+'=1' for x in observed)
        n, mapped, usable, companies = con.execute('SELECT count(*),sum(sec_mapped),count(*) FILTER(WHERE '+expression+'),count(DISTINCT cik) FILTER(WHERE '+expression+') FROM read_parquet(?)',[path]).fetchone()
        if n != TOTAL:
            raise ValueError('SEC report cohort mismatch')
        top = con.execute('SELECT cik,count(*) trial_rows,count(*) FILTER(WHERE '+expression+') observed_rows FROM read_parquet(?) WHERE sec_mapped=1 GROUP BY cik ORDER BY observed_rows DESC,trial_rows DESC LIMIT 25',[path]).fetchall()
    return {'coverage':coverage,'usage':usage,'source_complete':source.get('source_complete'),
            'identity_review_complete':source.get('identity_review_complete'),
            'source_states':{s:sum(r['state']==s for r in states) for s in sorted({r['state'] for r in states})},
            'downloaded_companies':sum(r['state']=='downloaded' for r in states),
            'normalized_facts':source.get('facts'), 'mapped_trials':int(mapped or 0),
            'usable_trials':usable,'companies_with_eligible_values':companies,'top_ciks':top}


def inspect_institution(directory: Path):
    manifest = json.loads((directory/'manifest.json').read_text())
    member = manifest['wide_file']
    if manifest['output_sha256'].get(member) != base.digest(directory/member):
        raise ValueError('Institution wide table hash mismatch')
    counts = {}
    with duckdb.connect(config={'memory_limit':'1GiB','threads':'1','max_temp_directory_size':'0B'}) as con:
        n = con.execute('SELECT count(*) FROM read_parquet(?)',[str(directory/member)]).fetchone()[0]
        if n != TOTAL:
            raise ValueError('Institution report cohort mismatch')
        for branch in ('strict','policy'):
            columns = manifest['feature_groups'][branch+'_values']
            expression = ' OR '.join('"'+x.replace('"','""')+'" IS NOT NULL' for x in columns) or 'FALSE'
            counts[branch] = con.execute('SELECT count(*) FILTER(WHERE '+expression+') FROM read_parquet(?)',[str(directory/member)]).fetchone()[0]
    return {'counts':counts,'manifest':manifest}


def build(sec_sources: Path, sec_features: Path, institution: Path,
          sec_models: Path | None, institution_models: Path | None, out: Path,
          institution_facts: Path | None = None, audit_evidence: Path | None = None):
    if (out.resolve().parent != (ROOT/'visualizations').resolve() or
            not out.name.startswith('resource-expansion-') or out.exists() or out.with_suffix('.json').exists()):
        raise ValueError('Fresh dedicated resource report required')
    sec = inspect_sec(sec_sources, sec_features)
    inst = inspect_institution(institution)
    if institution_facts is not None:
        if inst['manifest'].get('facts_manifest_sha256') != base.digest(institution_facts/'manifest.json'):
            raise ValueError('Institution facts lineage binding mismatch')
        inst['collection'] = load(institution_facts,'collection_counts.json')
    audit = None
    if audit_evidence is not None:
        audit = json.loads(audit_evidence.read_text())
        if (audit.get('sec_source_manifest_sha256') != base.digest(sec_sources/'manifest.json') or
                audit.get('sec_feature_manifest_sha256') != base.digest(sec_features/'manifest.json')):
            raise ValueError('Report audit/source lineage binding mismatch')
        if sec_models is not None and audit.get('sec_models_approved') is not True:
            raise ValueError('Cannot display unapproved SEC model scores')
    model_rows = []
    model_status = []
    for title, directory in [('Expanded SEC',sec_models),('Institution / combined',institution_models)]:
        if directory is None:
            model_status.append(title+': no completed model artifact supplied')
            continue
        metrics = inspect_models(directory, 'sec' if title == 'Expanded SEC' else 'institution',
                                 sec_sources, sec_features, institution,
                                 sec_approved=False if audit is not None and audit.get('sec_models_approved') is not True else None)
        for row in metrics:
            model_rows.append([title,row.get('model'),row.get('feature_set',row.get('group')),
                               score(row.get('auc_completion')),score(row.get('ap_stopping')),
                               score(row.get('brier')),row.get('n',row.get('rows','See saved keys'))])
        model_status.append(title+': completed development artifact; final independent evaluation reported separately')
    report = {'created_utc':datetime.now(timezone.utc).isoformat(),'rows':TOTAL,'sec':sec,
              'institution':inst,'models':model_rows,'model_status':model_status,
              'input_manifest_sha256':{str(p):base.digest(p/'manifest.json') for p in
                  [sec_sources,sec_features,institution]+[p for p in (sec_models,institution_models,institution_facts) if p is not None]}}
    if audit is not None:
        report['audit'] = audit
        report['input_evidence_sha256'] = {str(audit_evidence):base.digest(audit_evidence)}
    panels = []
    if audit is not None:
        panels.append('<section><h2>Safety gate and remaining blockers</h2><p><strong>'+escape(str(audit.get('summary','See bound audit evidence')))+
                      '</strong></p><details><summary>Exact audit status and evidence</summary><pre>'+escape(json.dumps(audit,indent=2))+'</pre></details></section>')
    if sec['source_complete'] is not True:
        panels.append('<section><h2>SEC acquisition is not fully accepted</h2><p>Compatible sources have been retained, but at least one required source is rejected, blocked or incomplete. These counts are not a claim of complete historical coverage or permission to fit the expanded SEC model.</p></section>')
    panels.append('<section><h2>What changed from the four-company pilot?</h2>'+table(
        ['Measure','Original SEC pilot','Expanded run'],[
            ['Compatible Company Facts responses',4,sec['downloaded_companies']],
            ['Trials mapped to a company',4127,sec['mapped_trials']],
            ['Trials with eligible assets data',2636,number(sec['coverage']['observed']['Assets'])],
            ['Trials with any eligible financial value','See original per-field coverage',sec['usable_trials']],
            ['Trials retained',TOTAL,TOTAL]])+'<p>Names, mapped companies and companies with usable historical numbers are different counts. Missing financial data does not remove a trial.</p></section>')
    fields = sec['coverage']['observed']
    bars = ''
    for name,count in fields.items():
        if count is not None and (not isinstance(count,(int,float)) or not 0 <= count <= TOTAL):
            raise ValueError('Invalid coverage count')
        track = ('<span>Coverage not measured</span>' if count is None else
                 '<div class="track"><div style="width:'+str(100*count/TOTAL)+'%"></div></div>')
        bars += ('<div class="coverage"><span>'+escape(name)+'</span><strong>'+number(count)+
                 ' / '+number(TOTAL)+'</strong>'+track+'</div>')
    panels.append('<section><h2>SEC: what can enter a prediction?</h2><p>Cash, assets, liabilities, annual R&amp;D expense, operating cash flow and revenue. Raw full Company Facts responses are cached; only the seven audited concepts and derived features enter this experiment.</p>'+bars+'<p>Company finances are not the budget of an individual trial. Foreign taxonomies, non-USD amounts, custom tags and unsupported forms are not silently treated as comparable numbers.</p></section>')
    panels.append('<section><h2>NIH and university research spending</h2>'+table(
        ['View','Trials with at least one resource value','Interpretation'],[
            ['Strict historical view',inst['counts']['strict'],'Requires verified availability and eligible vintage'],
            ['Annual-release-policy sensitivity',inst['counts']['policy'],'Explicit release/vintage assumptions; not equivalent to strict historical evidence']])+
        '<p><strong>NIH awards received ≠ university R&amp;D expenditure.</strong> NIH funding and NSF HERD / earlier Academic R&amp;D spending remain separate features. Medical-school and life-science spending retain their own meanings. Source-year, release date, units and revision flags are preserved. If strict coverage is zero, that branch is non-informative and no new strict model is fitted; policy scores are not strict historical validation.</p>'+
        '<details><summary>Full institution acquisition, matching and feature manifest</summary><pre>'+escape(json.dumps(inst['manifest'],indent=2))+'</pre></details></section>')
    metric_counts = inst['manifest'].get('counts',{}).get('per_metric_policy_observed',{})
    if metric_counts:
        panels.append('<section><h2>Institutional columns: exactly what was added</h2>'+table(
            ['Measure','Trials with a policy-eligible value','Units'],[
                [name,number(count),'USD thousands' if name.endswith('_thousands') else 'USD' if name.endswith('_usd') else 'Award count']
                for name,count in metric_counts.items()])+
            '<p>Each measure has its own observed/missing flag, value and age in years. A reported zero is retained; unavailable amounts stay null. Source IDs, dates, matched names and original units remain in separate audit tables, not model predictors.</p></section>')
    if 'collection' in inst:
        c = inst['collection']
        panels.append('<section><h2>Annual downloads and source gaps</h2>'+table(
            ['Measure','Actual amount'],[[key,number(c[key])] for key in
                ['downloaded_annual_bytes','downloaded_nih_years','downloaded_nsf_files','downloaded_nsf_years','fact_rows']])+
            '<p>NIH years accepted: '+escape(', '.join(map(str,c['nih_accepted_years'])))+
            '. NIH years rejected: '+escape(', '.join(map(str,c['nih_rejected_years'])))+
            '. NSF years retained: '+escape(', '.join(map(str,c['nsf_accepted_years'])))+
            '.</p><p>Rejected source years are not silently repaired or treated as zero. A prior eligible year may carry forward with its age shown.</p></section>')
    panels.append('<section><h2>How the tables connect</h2><div class="flow">Trial + first-public version + prediction date → sponsor identity → separate company / institution-year facts → only information eligible under the declared timing branch → one trial-level feature row</div><p>Future SEC filings and uncertain parent-company backfills are excluded. Strict historical institutional features require verified vintage; the separate policy sensitivity may use revised annual files under documented release assumptions and therefore cannot eliminate revision leakage. Hospital and university totals must not be added twice. Unknown, unmatched and reported zero remain distinct.</p></section>')
    panels.append('<section><h2>Full random forest and gradient-boosting comparisons</h2><p>Fixed 1,000-tree forest and 200-iteration histogram gradient boosting. Rolling 2016–19 validation, identical 20,128 known validation trials, training-only preprocessing, no tuning on these scores, final holdout sealed.</p>'+table(
        ['Experiment','Model','Inputs','Completion ROC-AUC ↑','Stopping AP ↑','Brier ↓','Validation rows'],model_rows)+
        '<p>'+escape('; '.join(model_status))+'</p><p><strong>AUC is ranking—not percentage guessed correctly.</strong> A higher AUC and a lower Brier score are desirable. These are development-adaptive comparisons, not a fresh final test or causal proof that funding makes a trial succeed.</p></section>')
    panels.append('<section><h2>What remains unknown?</h2><ul><li>Unverified aliases and historical ownership relationships stay unresolved.</li><li>Private or nonreporting companies may have no usable SEC numbers.</li><li>Today’s historical institutional files may contain revisions; strict and policy results are kept separate.</li><li>Dose schedules, treatment mechanisms and report wording are not new features in these resource models.</li><li>No missing result is reclassified as a failed trial.</li></ul><details><summary>Download and source-state accounting</summary><pre>'+escape(json.dumps(sec,indent=2))+'</pre></details></section>')
    links=[]
    for label,path in [('SEC source tables',sec_sources),('SEC prediction table',sec_features),('Institution tables',institution)]+[(label,p) for label,p in [('SEC fitted models',sec_models),('Institution fitted models',institution_models)] if p]:
        relative=quote(os.path.relpath(path/'manifest.json',out.parent),safe='/')
        links.append('<li><a href="'+relative+'">'+escape(label)+' manifest</a></li>')
    panels.append('<section><h2>Reproduce and inspect</h2><ul>'+''.join(links)+'</ul><p>Underlying trial records: ClinicalTrials.gov; historical archive: Anamnesis Data, CC BY-NC 4.0. External institutional and SEC sources are cited in their immutable cache records.</p><details><summary>Report input hashes</summary><pre>'+escape(json.dumps(report['input_manifest_sha256'],indent=2))+'</pre></details></section>')
    style='''body{margin:0;background:#f6fafc;color:#18394c;font:17px/1.6 Arial,sans-serif}main{max-width:1250px;margin:auto;padding:40px 30px 70px}h1{font-size:38px;line-height:1.15;margin:0 0 18px}h2{font-size:26px;line-height:1.3;margin:0 0 18px}p{max-width:82ch}section{background:white;padding:28px;margin-top:28px;border:1px solid #d2dfe6;border-radius:9px}.intro{font-size:20px;max-width:75ch}.status{padding:14px 18px;background:#e5f3ef;color:#165e50}.table-wrap{overflow:auto}table{width:100%;border-collapse:collapse;font-size:15px}th,td{text-align:left;padding:13px 10px;border-bottom:1px solid #d2dfe6;vertical-align:top;overflow-wrap:anywhere}th{background:#eef5f9}.coverage{display:grid;grid-template-columns:minmax(100px,1fr) auto;gap:5px 20px;margin:18px 0;font-size:15px;overflow-wrap:anywhere}.track{grid-column:1/-1;height:12px;background:#e6edf1}.track>div{height:12px;background:#177a70}.flow{padding:20px;background:#eef5f9;font-size:19px;font-weight:bold}details{margin-top:20px}summary,a{color:#155f8b}summary{cursor:pointer}pre{font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere}a:focus-visible,summary:focus-visible{outline:3px solid #155f8b;outline-offset:3px}@media(max-width:650px){main{padding:25px 14px}section{padding:20px}h1{font-size:31px}h2{font-size:23px}}'''
    page='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Resource expansion: coverage and predictions</title><style>'+style+'</style></head><body><main><h1>What we added to the trial predictions</h1><p class="intro">A measured account of company finances, NIH funding and university research spending: what was downloaded, what matched, what was available then and what the models actually used.</p><p class="status">'+number(TOTAL)+' trial rows retained. No final-holdout evaluation. Text examples and screenshots unchanged.</p>'+''.join(panels)+'<p>Generated '+escape(report['created_utc'])+'</p></main></body></html>'
    out.write_text(page)
    out.with_suffix('.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    return {'page':str(out),'sha256':base.digest(out),'rows':TOTAL,'model_rows':len(model_rows)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('sec-sources','sec-features','institution','out'):
        p.add_argument('--'+name,type=Path,required=True)
    for name in ('sec-models','institution-models'):
        p.add_argument('--'+name,type=Path)
    p.add_argument('--institution-facts',type=Path)
    p.add_argument('--audit-evidence',type=Path)
    args=p.parse_args()
    print(json.dumps(build(args.sec_sources,args.sec_features,args.institution,args.sec_models,args.institution_models,args.out,args.institution_facts,args.audit_evidence)))


if __name__=='__main__':main()
