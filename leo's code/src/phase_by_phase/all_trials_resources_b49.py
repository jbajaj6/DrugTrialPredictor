"""B49: retrospective exact/probable resource crosswalk; no outcomes or fits.

Fresh architecture under the B48–B50 amendment, never an edit of B40/B43.
plan is cache-only; acquire downloads only missing accepted CompanyFacts;
features retains every authenticated B38 key and separate provenance tables.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from difflib import SequenceMatcher
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import time
import unicodedata

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup

from . import sec_expansion_b40 as sec

ROOT = sec.ROOT
KEYS = sec.KEYS
SCOPE = ROOT / 'data/processed/b40_scope_identity_repair3_2026-11-30_v2'
OLD_SEC = ROOT / 'data/processed/b40_sources_staged_2026-11-30_v2'
OLD_CACHE = ROOT / 'data/raw/b40_sec_root_identity_repair3_2026-11-30_v1'
INST = ROOT / 'data/processed/b43institutionprocessed_assembly_2026-11-30_v1'
INST_CACHE = ROOT / 'data/raw/b43institutionraw_2026-11-30_v1'
BASE_KEYS = sec.BASE / 'input_keys.parquet'
SECTOR_GENERIC = frozenset('biotech biotechnologies biotechnology bioscience biosciences diagnostics diagnostic therapeutics therapeutic pharmaceutical pharmaceuticals pharma pharmaceutics biopharma biologics biologic biomedical biomedicine medtech lifesciences medicine medicines device devices'.split())
DIRECTIONS = {'east':'east','eastern':'east','west':'west','western':'west',
    'north':'north','northern':'north','south':'south','southern':'south',
    'northeast':'northeast','northeastern':'northeast','northwest':'northwest','northwestern':'northwest',
    'southeast':'southeast','southeastern':'southeast','southwest':'southwest','southwestern':'southwest',
    'central':'central'}
GENERIC = frozenset('the of and for at in a an inc incorporated corp corporation ltd limited llc plc co company research medical health national university hospital center centre institute international therapeutics pharmaceutical pharmaceuticals biopharma holdings group systems school college foundation clinical science sciences laboratory laboratories department general cancer children childrens services association state united campus branch'.split()) | SECTOR_GENERIC | frozenset(DIRECTIONS)
SUFFIX = frozenset('inc incorporated corp corporation ltd limited llc plc co company'.split())
ORGANIZATION_MARKERS = frozenset(('inc incorporated corp corporation ltd limited llc plc co company lp llp sa ag gmbh bv nv pte sarl '
    'university univ hospital hosp institute institution foundation association center centre school college department '
    'laboratories laboratory therapeutics pharmaceutical pharmaceuticals biopharma biotechnology biosciences biologics '
    'medical medicine diagnostics technology technologies healthcare health research cancer system systems holdings '
    'partners group trust clinic clinics network society').split())
POLICY = dict(experiment='B49_all_trials_resources', identity_retrospective=True,
    exact='case_whitespace_unique_recorded_name_or_previously_documented_alias_not_historical_legal_identity',
    probable='canonical_equivalence_or_sequence_ratio_ge_0.94; unique_best_margin_ge_0.08; distinctive_shared_token_len_ge4_entity_df_le16',
    minimum_similarity=.94, minimum_margin=.08, maximum_token_entity_frequency=16,
    generic_tokens=sorted(GENERIC), suffix_tokens=sorted(SUFFIX),
    canonical='unicode_NFKD_ascii_casefold_punctuation_space; univ_to_university_ctr_to_center_centre_to_center; trailing_legal_suffixes_only',
    organizational_context='B49_repair1_both_exact_probable_require_official_same_entity_label_marker_or_documented_organization_alias; no_person_filer_promotion_from_spelling',
    organization_markers=sorted(ORGANIZATION_MARKERS),
    qualifier_controls='B49_repair3_explicit_directional_conflicts_or_differing_campus_branch_qualifiers_unknown; nonconflicting_same_entity_official_alias_may_support; no_geographic_parent_inference',
    directional_normalization=DIRECTIONS, sector_non_distinctive=sorted(SECTOR_GENERIC),
    affiliations='none_without_separate_official_relationship_evidence; no_name_based_parent_inference',
    institution_boundaries='unique_source_FY_entity; exclude_combined_aggregate; no_parent_child_sum',
    finance='unchanged_B40_normalize_facts_and_dated_join; filed_strict_before_checkpoint',
    decimal_string_cik='ASCII_decimal_only_1to10digits_positive_int_exact_requested_agreement; preserve_raw',
    institutional_policy_only=True, original_vintage_approved=False,
    acquisition_lineage='B49_repair2_immutable_inherited_fresh_request_snapshots; each404_bound_to_actual_record; success_body_metadata_paths_hashes',
    reviewed_institution_exceptions='coordinator_B49_prospective_MDAnderson_direct_alias_WashU_school_university_proxy_MGH_NSF_Harvard_teaching_proxy; no_competing_entity; no_Harvard_NIH; no_Orlando',
    memory='DuckDB2GiB_2threads_zero_spill', max_seconds=3600, additional_spend_usd=0)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    with Path(path).open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True, default=str, allow_nan=False)
        stream.write('\n')


def fresh(out, area='processed'):
    if out.resolve().parent != (ROOT/'data'/area).resolve() or not out.name.startswith('b49_'):
        raise ValueError('Require fresh ignored local b49_* path')
    out.mkdir(exist_ok=False)


def finish(out, kind, **meta):
    result=dict(kind=kind, policy=POLICY, code_sha256=sha(__file__), **meta,
        output_sha256={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()})
    write(out/'manifest.json',result)
    return result


def verify(out, kind):
    m=json.loads((out/'manifest.json').read_text())
    if m['kind']!=kind or m['policy']!=POLICY or m['code_sha256']!=sha(__file__):
        raise ValueError('B49 kind/policy/code mismatch')
    for name,digest in m['output_sha256'].items():
        if sha(out/name)!=digest:
            raise ValueError('B49 output hash mismatch: '+name)
    return m


def verify_parent(out, kind):
    m=json.loads((out/'manifest.json').read_text())
    if m['kind']!=kind:
        raise ValueError('Parent kind mismatch')
    for name,digest in m['output_sha256'].items():
        if sha(out/name)!=digest:
            raise ValueError('Parent hash mismatch: '+str(out/name))
    return m


def key(value):
    return ' '.join(str(value).casefold().split()) if isinstance(value,str) else ''


def canonical(value):
    text=unicodedata.normalize('NFKD',key(value)).encode('ascii','ignore').decode()
    words=re.sub('[^a-z0-9 ]',' ',text).split()
    words=[{'univ':'university','ctr':'center','centre':'center'}.get(w,w) for w in words]
    while words and words[-1] in SUFFIX:
        words.pop()
    return ' '.join(words)


def organizational_label(value):
    """Organizational context, not verified business/clinical/legal identity."""
    text=unicodedata.normalize('NFKD',key(value)).encode('ascii','ignore').decode()
    return bool(set(re.sub('[^a-z0-9 ]',' ',text).split()) & ORGANIZATION_MARKERS)


def one_character_typo(left,right):
    """Conservative spelling allowance, not a geographic identity rule."""
    if left==right: return True
    if len(left)==len(right): return sum(a!=b for a,b in zip(left,right))==1
    if abs(len(left)-len(right))!=1: return False
    short,long=(left,right) if len(left)<len(right) else (right,left)
    return any(long[:i]+long[i+1:]==short for i in range(len(long)))


def qualifier_conflict(left,right):
    """Explicit contradictory geography is not a sensible spelling variant.

    Applies to labels, not a blacklist of named universities/companies. Exact
    documented aliases for the same ID remain separate nonconflicting rows.
    Institution shared-stem tails distinguish campuses/branches, while a
    one-character single-token spelling variant remains eligible for the
    unchanged similarity/margin tests.
    """
    a=canonical(left).split();b=canonical(right).split()
    da={DIRECTIONS[t] for t in a if t in DIRECTIONS};db={DIRECTIONS[t] for t in b if t in DIRECTIONS}
    if da and db and da!=db: return 'explicit_directional_qualifier_conflict'
    institution={'university','college','hospital','institute'}
    if not (set(a)&institution and set(b)&institution): return None
    prefix=0
    for x,y in zip(a,b):
        if x!=y: break
        prefix+=1
    # Explicit "at"/"campus" suffixes, or a shared institution stem, identify
    # branch qualifiers. Never infer a location from an arbitrary bare word.
    def campus_tail(words):
        for marker in ('campus','at'):
            if marker in words:
                return [w for w in words[words.index(marker)+1:] if w not in GENERIC]
        return []
    left_tail=campus_tail(a);right_tail=campus_tail(b)
    if not (left_tail and right_tail) and prefix>=3 and set(a[:prefix])&institution:
        left_tail=[w for w in a[prefix:] if w not in GENERIC]
        right_tail=[w for w in b[prefix:] if w not in GENERIC]
    if left_tail and right_tail and left_tail!=right_tail:
        different=[(x,y) for x,y in zip(left_tail,right_tail) if x!=y]
        typo=len(left_tail)==len(right_tail) and len(different)==1 and one_character_typo(*different[0])
        if not typo: return 'explicit_institution_campus_or_branch_qualifier_conflict'
    return None


def checked_cik(value, requested):
    """New adapter decision; the old rejected body/manifests stay unchanged."""
    if isinstance(value,bool):
        raise ValueError('Boolean CIK')
    if isinstance(value,int):
        normalized=value;method='integer_identity'
    elif isinstance(value,str) and re.fullmatch(r'[0-9]{1,10}',value):
        normalized=int(value);method='exact_decimal_string_identity'
    else:
        raise ValueError('CIK must be integer or ASCII decimal string')
    if normalized<=0 or normalized!=int(requested):
        raise ValueError('Requested/reported CIK disagreement')
    return normalized,method


def match_catalog(scope, catalog):
    """Bounded inverted-index retrieval; all retrieved alternatives retained.

    Entity counts and margins collapse multiple official aliases for one ID.
    A top score is not a calibrated identity probability. No parent inference.
    Catalog partitions isolate SEC and each institution source/fiscal year.
    """
    required=['partition','entity_key','source_name','evidence_url','evidence_sha256','name_basis']
    if not set(required).issubset(catalog):
        raise ValueError('Missing catalog provenance')
    catalog=catalog[required].drop_duplicates().copy()
    catalog['name_key']=catalog.source_name.map(key)
    catalog['canonical']=catalog.source_name.map(canonical)
    catalog['label_has_organization_marker']=catalog.source_name.map(organizational_label)
    sponsors=scope[['raw_name']].drop_duplicates().copy()
    sponsors['name_key']=sponsors.raw_name.map(key)
    sponsors['canonical']=sponsors.raw_name.map(canonical)
    candidates=[];decisions=[]
    # DuckDB bounds the large official index and token-frequency joins. Only
    # retrieved rows, not a sponsor x million-filer product, enter Python.
    with sec.connect() as con:
        con.register('catalog_input',catalog);con.register('sponsor_input',sponsors)
        con.register('generic',pd.DataFrame({'token':sorted(GENERIC)}))
        con.execute('''CREATE TEMP TABLE tokens AS SELECT DISTINCT partition,entity_key,token
            FROM catalog_input,unnest(string_split(canonical,' ')) t(token)
            WHERE length(token)>=4 AND token NOT IN (SELECT token FROM generic)''')
        con.execute('''CREATE TEMP TABLE distinctive AS SELECT partition,token,count(DISTINCT entity_key) AS df
            FROM tokens GROUP BY partition,token HAVING count(DISTINCT entity_key)<=16''')
        con.execute('''CREATE TEMP TABLE organization_context AS SELECT partition,entity_key,
            bool_or(label_has_organization_marker) AS entity_has_organization_context,
            min(source_name) FILTER(WHERE label_has_organization_marker) AS organization_context_label,
            arg_min(evidence_url,source_name) FILTER(WHERE label_has_organization_marker) AS organization_context_evidence_url,
            arg_min(evidence_sha256,source_name) FILTER(WHERE label_has_organization_marker) AS organization_context_evidence_sha256
            FROM catalog_input GROUP BY partition,entity_key''')
        retrieval_sql='''WITH hits AS (
            SELECT DISTINCT s.raw_name,c.partition,c.entity_key FROM sponsor_input s
            JOIN catalog_input c ON s.name_key=c.name_key
            UNION SELECT DISTINCT s.raw_name,c.partition,c.entity_key FROM sponsor_input s
            JOIN catalog_input c ON s.canonical=c.canonical WHERE s.canonical<>''
            UNION SELECT DISTINCT s.raw_name,t.partition,t.entity_key FROM sponsor_input s,
            unnest(string_split(s.canonical,' ')) q(token)
            JOIN distinctive d USING(token) JOIN tokens t ON d.partition=t.partition AND d.token=t.token)
            SELECT h.raw_name,c.*,d.shared,o.entity_has_organization_context,o.organization_context_label,
            o.organization_context_evidence_url,o.organization_context_evidence_sha256
            FROM hits h JOIN catalog_input c USING(partition,entity_key)
            JOIN organization_context o USING(partition,entity_key)
            LEFT JOIN (SELECT s.raw_name,t.partition,t.entity_key,list(DISTINCT t.token) AS shared
              FROM sponsor_input s,unnest(string_split(s.canonical,' ')) q(token)
              JOIN distinctive x USING(token) JOIN tokens t ON x.partition=t.partition AND x.token=t.token
              GROUP BY s.raw_name,t.partition,t.entity_key) d USING(raw_name,partition,entity_key)
            ORDER BY h.raw_name,c.partition,c.entity_key,c.source_name'''
        explain='\n'.join(str(r) for r in con.execute('EXPLAIN '+retrieval_sql).fetchall())
        if 'BLOCKWISE_NL_JOIN' in explain:
            raise RuntimeError('Unbounded matcher join plan')
        retrieved=con.execute(retrieval_sql).df()
    by={(raw,part):g for (raw,part),g in retrieved.groupby(['raw_name','partition'],sort=False)}
    partitions=sorted(catalog.partition.unique())
    for row in sponsors.itertuples():
        for partition in partitions:
            part=by.get((row.raw_name,partition))
            if part is None:
                decisions.append(dict(raw_name=row.raw_name,partition=partition,entity_key=None,association='unknown',reason='no_retrieved_candidate',score=None,margin=None))
                continue
            rows=[]
            for c in part.to_dict('records'):
                score=1.0 if row.canonical==c['canonical'] and row.canonical else SequenceMatcher(None,row.canonical,c['canonical'],autojunk=False).ratio()
                shared=[] if c['shared'] is None else list(c['shared'])
                exact=row.name_key==c['name_key']
                conflict=qualifier_conflict(row.raw_name,c['source_name'])
                rows.append({**c,'score':score,'exact':exact,'distinctive_tokens_json':json.dumps(shared),
                    'canonical_equal':row.canonical==c['canonical'],'distinctive':bool(shared),
                    'qualifier_conflict':conflict,
                    'generic_only':not any(len(w)>=4 and w not in GENERIC for w in row.canonical.split())})
            entities={}
            for r in rows:
                previous=entities.get(r['entity_key'])
                if previous is None or (not bool(r['qualifier_conflict']),r['exact'],r['score'],r['source_name'])>(not bool(previous['qualifier_conflict']),previous['exact'],previous['score'],previous['source_name']):
                    entities[r['entity_key']]=r
            ranked=sorted(entities.values(),key=lambda r:(-int(r['exact']),-r['score'],r['entity_key']))
            top=ranked[0];second=max((r['score'] for r in ranked[1:]),default=0.0)
            margin=top['score']-second
            exact_ids={r['entity_key'] for r in rows if r['exact']}
            if top['qualifier_conflict']:
                accepted=False;association='unknown';reason=top['qualifier_conflict']
            elif not top['entity_has_organization_context']:
                accepted=False;association='unknown';reason='no_official_organizational_context_person_or_noncorporate_unknown'
            elif top['generic_only']:
                accepted=False;association='unknown';reason='generic_control_excluded'
            elif len(exact_ids)==1:
                accepted=True;association='exact';reason='unique_recorded_name_agreement'
            elif len(exact_ids)>1:
                accepted=False;association='unknown';reason='conflicting_exact_entities'
            elif top['score']>=POLICY['minimum_similarity'] and margin>=POLICY['minimum_margin'] and top['distinctive']:
                accepted=True;association='probable';reason='frozen_similarity_margin_distinctive_pass'
            else:
                accepted=False;association='unknown';reason='insufficient_similarity_margin_or_distinctive_evidence'
            decisions.append(dict(raw_name=row.raw_name,partition=partition,entity_key=top['entity_key'] if accepted else None,
                association=association,reason=reason,score=top['score'],margin=margin,
                source_name=top['source_name'],evidence_url=top['evidence_url'],evidence_sha256=top['evidence_sha256'],
                name_basis=top['name_basis'],distinctive_tokens_json=top['distinctive_tokens_json'],
                relationship='recorded_entity_association_not_parent_proxy',identity_retrospective=True,
                qualifier_conflict=top['qualifier_conflict'],
                entity_has_organization_context=bool(top['entity_has_organization_context']),
                organization_context_label=top['organization_context_label'],
                organization_context_evidence_url=top['organization_context_evidence_url'],
                organization_context_evidence_sha256=top['organization_context_evidence_sha256'],
                association_risk='recorded_name_only_unverified_company_context_and_cross_domain_collision_possible'))
            for r in rows:
                r.pop('shared',None)
                candidates.append({**r,'accepted_entity':bool(accepted and r['entity_key']==top['entity_key']),
                    'decision_reason':reason,'best_margin':margin})
    result=pd.DataFrame(decisions);candidate_result=pd.DataFrame(candidates)
    result.attrs['retrieval_explain']=explain
    return result,candidate_result


def old_cache_index(cache):
    """No network; check denial state before allowing a new cache/client."""
    if (cache/'ACCESS_STOP.json').exists():
        raise sec.AccessStopped('Inherited cache has access stop; no new acquisition')
    journal=cache/'requests.jsonl'
    records=[json.loads(line) for line in journal.read_text().splitlines() if line.strip()] if journal.exists() else []
    if any(r.get('http_status') in (401,403,407,429) for r in records):
        raise sec.AccessStopped('Inherited SEC journal denial; no alternate cache retry')
    result={}
    for p in sorted(cache.glob('*.json')):
        if not re.fullmatch('[0-9a-f]{64}\\.json',p.name):
            continue
        meta=json.loads(p.read_text());url=meta['url']
        if hashlib.sha256(url.encode()).hexdigest()!=p.stem:
            raise ValueError('Cache URL/key mismatch')
        result[url]=(p,p.with_suffix('.body'),meta)
    return result,{r['url'] for r in records if r.get('http_status')==404},sha(journal) if journal.exists() else None


def cached_body(entry):
    metadata,body,meta=entry
    if sha(body)!=meta['sha256']:
        raise ValueError('Cached SEC body hash mismatch')
    return body.read_bytes(),dict(**meta,body_file=str(body),metadata_file=str(metadata),metadata_sha256=sha(metadata))


def bind_success(cache,url,data,meta):
    """Bind actual successful bytes and on-disk client metadata, without HTTP."""
    keyname=hashlib.sha256(url.encode()).hexdigest()
    metadata=cache/(keyname+'.json');body=cache/(keyname+'.body')
    actual=json.loads(metadata.read_text())
    digest=hashlib.sha256(data).hexdigest()
    if actual.get('url')!=url or meta.get('url')!=url or actual.get('sha256')!=digest or meta.get('sha256')!=digest or sha(body)!=digest:
        raise ValueError('Fresh source body/metadata/URL hash mismatch')
    return dict(**meta,body_file=str(body),metadata_file=str(metadata),metadata_sha256=sha(metadata))


def bind_404_states(states,snapshots):
    """Every claimed 404 must have an exact request record in pinned bytes.

    snapshots is a sequence of (snapshot-relative-name, raw-byte-string).
    It never invents a response for a not-attempted or schema-unknown source.
    """
    evidence={}
    for name,data in snapshots:
        digest=hashlib.sha256(data).hexdigest()
        for ordinal,line in enumerate(data.splitlines(),start=1):
            if not line.strip(): continue
            record=json.loads(line)
            if record.get('http_status')==404:
                evidence[record['url']]=dict(evidence_journal_file=name,evidence_journal_sha256=digest,
                    evidence_journal_line=ordinal,evidence_request_record_sha256=hashlib.sha256(line).hexdigest(),http_status=404)
    result=[]
    for original in states:
        state=dict(original)
        if state['state']=='source404_unknown':
            if state['url'] not in evidence:
                raise ValueError('404 state lacks immutable matching request evidence')
            state.update(evidence[state['url']])
        result.append(state)
    return result


def institution_evidence(facts):
    """Authenticate reused annual and availability bodies, without HTTP."""
    required=set(facts.source_url)|set(facts.availability_evidence_url.dropna())
    if 'dictionary_url' in facts:
        required|=set(facts.dictionary_url.dropna())
    inventory=[]
    for p in sorted(INST_CACHE.glob('*.json')):
        try: meta=json.loads(p.read_text())
        except json.JSONDecodeError: continue
        if not isinstance(meta,dict) or meta.get('url') not in required:
            continue
        if meta.get('state')!='downloaded_unvalidated' or not meta.get('body_file'):
            raise ValueError('Required institutional source not acquired')
        body=INST_CACHE/meta['body_file']
        if sha(body)!=meta['sha256']:
            raise ValueError('Institutional raw hash mismatch')
        inventory.append(dict(url=meta['url'],body_file=str(body),body_sha256=meta['sha256'],metadata_file=str(p),metadata_sha256=sha(p)))
    if required-{r['url'] for r in inventory}:
        raise ValueError('Missing raw institutional provenance')
    source_hashes={r['url']:r['body_sha256'] for r in inventory}
    if any(source_hashes[r.source_url]!=r.raw_sha256 for r in facts[['source_url','raw_sha256']].drop_duplicates().itertuples()):
        raise ValueError('Annual fact/source hash disagreement')
    return inventory


def reviewed_institution_exceptions(decisions,candidates,facts):
    """Three prospective, source-supported exceptions, never name inference.

    All remain probable. Proxies describe resources associated with a broader
    institution, not school/hospital spending or identical legal entities.
    They replace no exact/direct association and never add two same-metric
    parent/child amounts. An annual source boundary must exist independently.
    """
    definitions=[
        dict(raw_name='M.D. Anderson Cancer Center',file='identity_mdanderson',
            expected_sha256='f2eb751cc28e6a5430ebac62cf9552775bd5dab13540b711a9644cfc0de3dfe1',
            excerpt='1988: Name changed to The University of Texas M. D. Anderson Cancer Center',
            entities={'nih_frozen_awards':'nih:578407','nsf_academic_rd':'nsf:003657','nsf_herd':'nsf:003657'},
            relationship='official_supported_abbreviated_direct_institution_alias'),
        dict(raw_name='Washington University School of Medicine',file='identity_washu',
            expected_sha256='3eddf06c1a2ce086928ada634ad88eb0cba7d356a7b3183dd2799a17bcb71b75',
            excerpt='When the two were united as the Medical Department of Washington University',
            entities={'nih_frozen_awards':'nih:9083901','nsf_academic_rd':'nsf:002520','nsf_herd':'nsf:002520'},
            relationship='current_school_to_university_resource_proxy_not_entity_identity'),
        dict(raw_name='Massachusetts General Hospital',file='identity_mgh',
            expected_sha256='d93aebff8cf96f458b167df41964c829e41524d9afee7dc54dedaf8fbc4274a5',
            excerpt='is a teaching hospital of Harvard Medical School',
            entities={'nsf_academic_rd':'nsf:002155','nsf_herd':'nsf:002155'},
            relationship='current_teaching_affiliation_university_resource_proxy_not_hospital_spending')]
    result=decisions.copy();extra=[];reviews=[]
    for definition in definitions:
        meta=json.loads((INST_CACHE/(definition['file']+'.json')).read_text())
        body=INST_CACHE/meta['body_file']
        if sha(body)!=definition['expected_sha256'] or meta['sha256']!=definition['expected_sha256']:
            raise ValueError('Reviewed institutional evidence hash mismatch')
        text=BeautifulSoup(body.read_bytes(),'html.parser').get_text(' ',strip=True)
        if definition['excerpt'] not in text:
            raise ValueError('Reviewed institutional evidence excerpt missing')
        for i,row in result[result.raw_name.eq(definition['raw_name'])].iterrows():
            source,year=row.partition.rsplit(':',1);entity=definition['entities'].get(source)
            if entity is None: continue
            boundary=facts[facts.source.eq(source) & facts.source_fy.eq(int(year)) & facts.entity_key.eq(entity) & facts.boundary_eligible]
            record=dict(**{k:v for k,v in definition.items() if k!='entities'},source=source,source_fy=int(year),entity_key=entity,
                evidence_url=meta['url'],evidence_sha256=meta['sha256'],evidence_metadata_sha256=sha(INST_CACHE/(definition['file']+'.json')),
                identity_retrospective=True,association='probable',reviewer='coordinator_prospective_B49_protocol; independent_B50_pending')
            if boundary.empty:
                record['decision']='unknown_annual_boundary_unavailable'
            elif row.association in ('exact','probable'):
                record['decision']='existing_same_entity_retained' if row.entity_key==entity else 'not_applied_competing_accepted_entity'
            elif row.reason=='conflicting_exact_entities':
                record['decision']='not_applied_exact_collision'
            else:
                updates=dict(entity_key=entity,association='probable',reason='prospective_official_evidence_exception',
                    source_name=boundary.source_name.iloc[0],evidence_url=meta['url'],evidence_sha256=meta['sha256'],
                    name_basis='reviewed_official_alias_or_affiliation_exception',relationship=definition['relationship'],score=None,margin=None,
                    distinctive_tokens_json='[]',identity_retrospective=True,entity_has_organization_context=True,
                    organization_context_label=boundary.source_name.iloc[0],organization_context_evidence_url=boundary.source_url.iloc[0],
                    organization_context_evidence_sha256=boundary.raw_sha256.iloc[0],association_risk='source_supported_direct_alias_or_current_affiliation_proxy_not_historical_legal_identity')
                for column,value in updates.items(): result.loc[i,column]=value
                extra.append(dict(raw_name=row.raw_name,partition=row.partition,**updates,accepted_entity=True,
                    decision_reason='prospective_official_evidence_exception',boundary_source_url=boundary.source_url.iloc[0],boundary_sha256=boundary.raw_sha256.iloc[0]))
                record['decision']='accepted_probable_evidence_exception'
            reviews.append(record)
    return result,pd.concat([candidates,pd.DataFrame(extra)],ignore_index=True),reviews


def plan(out):
    started=time.monotonic();auth=sec.authenticate()
    sm=sec.verify(SCOPE,'B40_scope');old=sec.verify(OLD_SEC,'B40_sources')
    im=verify_parent(INST,'B43_actual_annual_facts')
    if sm['authenticated']!=auth:
        raise ValueError('Scope authentication mismatch')
    fresh(out);targets=pd.read_parquet(SCOPE/'targets.parquet')
    sec.old.monitor_usage(out)
    if shutil.disk_usage(ROOT).free<8*1024**3:
        raise RuntimeError('B49 plan disk below8GiB')
    if len(targets)!=112938 or targets.duplicated(KEYS).any() or targets.nct_id.duplicated().any():
        raise ValueError('All target keys required')
    targets.to_parquet(out/'targets.parquet',index=False)
    scope=targets[['raw_name']].drop_duplicates()
    index,known404,journal_sha=old_cache_index(OLD_CACHE)
    used=[];aliases=[]
    # The million-name official index stays a separately pinned input. All
    # cached submissions are official alias evidence, not a blanket new crawl.
    name_meta=json.loads((OLD_SEC/'name_source.json').read_text())
    _,directory_evidence=cached_body(index[sec.NAME_URL]);used.append(directory_evidence)
    names=pd.read_parquet(OLD_SEC/'official_names.parquet')
    catalog=names.rename(columns={'official_name':'source_name'})[['cik','source_name','evidence_url']].copy()
    catalog['partition']='sec';catalog['entity_key']='sec:'+catalog.cik.astype(str)
    catalog['evidence_sha256']=name_meta['sha256'];catalog['name_basis']='current_official_directory'
    del names
    for url,entry in index.items():
        match=re.fullmatch(r'https://data\.sec\.gov/submissions/CIK([0-9]{10})\.json',url)
        if not match:
            continue
        data,meta=cached_body(entry);value=json.loads(data);cik=int(match[1])
        checked_cik(value.get('cik'),cik)
        used.append(meta)
        for name,basis in [(value.get('name'),'current_official_submissions')]+[(f.get('name'),'official_former_name_retrospective') for f in value.get('formerNames',[])]:
            if name:
                aliases.append(dict(partition='sec',entity_key=f'sec:{cik}',source_name=name,evidence_url=url,evidence_sha256=meta['sha256'],name_basis=basis))
    # Previously independently documented aliases are evidence, not a guess.
    oldmap=pd.read_parquet(OLD_SEC/'identity_mapping.parquet')
    for r in oldmap[oldmap.cik.notna() & oldmap.mapping_state.isin(['documented_B36_alias','documented_reviewed_alias'])].itertuples():
        aliases.append(dict(partition='sec',entity_key=f'sec:{int(r.cik)}',source_name=r.raw_name,evidence_url=r.evidence_url,
            evidence_sha256=sha(OLD_SEC/'identity_mapping.parquet'),name_basis='previously_documented_alias_retrospective'))
    catalog=pd.concat([catalog.drop(columns='cik'),pd.DataFrame(aliases)],ignore_index=True).drop_duplicates()
    decisions,candidates=match_catalog(scope,catalog)
    (out/'sec_retrieval_explain.txt').write_text(decisions.attrs['retrieval_explain'])
    decisions.to_parquet(out/'sec_decisions.parquet',index=False)
    candidates.to_parquet(out/'sec_candidates.parquet',index=False)
    del catalog
    institution=pd.read_parquet(INST/'resource_facts.parquet')
    write(out/'institution_raw_inventory.json',institution_evidence(institution))
    icatalog=[]
    for r in institution[['source','entity_key','source_fy','source_names_json','source_url','raw_sha256','boundary_eligible']].drop_duplicates().itertuples():
        if r.boundary_eligible:
            for name in json.loads(r.source_names_json):
                icatalog.append(dict(partition=f'{r.source}:{r.source_fy}',entity_key=r.entity_key,source_name=name,evidence_url=r.source_url,evidence_sha256=r.raw_sha256,name_basis='annual_direct_reported_boundary'))
    idecisions,icandidates=match_catalog(scope,pd.DataFrame(icatalog))
    (out/'institution_retrieval_explain.txt').write_text(idecisions.attrs['retrieval_explain'])
    idecisions,icandidates,relation_reviews=reviewed_institution_exceptions(idecisions,icandidates,institution)
    write(out/'institution_relationship_reviews.json',relation_reviews)
    idecisions.to_parquet(out/'institution_decisions.parquet',index=False)
    icandidates.to_parquet(out/'institution_candidates.parquet',index=False)
    accepted=decisions[decisions.association.isin(['exact','probable'])].copy()
    accepted['cik']=accepted.entity_key.str.removeprefix('sec:').astype('int64')
    needed=targets.merge(accepted[['raw_name','cik','association']],on='raw_name',validate='many_to_one')
    needs=needed.groupby('cik',as_index=False).agg(trial_count=('nct_id','size'),max_checkpoint=('first_public_date','max'),min_checkpoint=('first_public_date','min'))
    needs['cached_body']=needs.cik.map(lambda c:f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json' in index)
    needs['known404']=needs.cik.map(lambda c:f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json' in known404)
    needs.to_parquet(out/'company_needs.parquet',index=False)
    write(out/'used_submissions_inventory.json',used)
    write(out/'source_lineage.json',dict(scope_manifest_sha256=sha(SCOPE/'manifest.json'),old_sources_manifest_sha256=sha(OLD_SEC/'manifest.json'),institution_manifest_sha256=sha(INST/'manifest.json'),
        official_directory_sha256=name_meta['sha256'],old_cache_journal_sha256=journal_sha,
        frozen_modules={str(Path(sec.__file__)):sha(sec.__file__)},original_sec_eligible_ciks=158,original_sec_numeric_trials=4252,
        current_identity_retrospective=True,old_strict_temporal_rejection_preserved=True))
    counts=dict(target_rows=len(targets),sec_associations=decisions.association.value_counts().to_dict(),institution_annual_associations=idecisions.association.value_counts().to_dict(),
        needed_ciks=len(needs),cached_company_bodies=int(needs.cached_body.sum()),known404=int(needs.known404.sum()),new_company_requests_needed=int((~needs.cached_body & ~needs.known404).sum()),cached_submissions=len(used)-1)
    write(out/'counts.json',counts)
    return finish(out,'B49_plan',authentication=auth,input_keys_sha256=sha(BASE_KEYS),counts=counts,seconds=time.monotonic()-started)


class B49Client(sec.SECClient):
    """Reuse reviewed TLS/UA/rate/stop implementation in a fresh B49 cache."""
    def __init__(self,cache):
        if cache.resolve().parent!=(ROOT/'data/raw').resolve() or not cache.name.startswith('b49_'):
            raise ValueError('Require own local b49 raw cache')
        cache.mkdir(exist_ok=True);self.cache=cache;self.last=0.0
        self.stats={'requests':0,'cache_hits':0,'input_bytes':0,'output_bytes':0}
        self.stopped=(cache/'ACCESS_STOP.json').exists()


def acquire(plan_dir,out,cache,max_new_downloads=None):
    started=time.monotonic();pm=verify(plan_dir,'B49_plan');fresh(out)
    old_index,old404,journal_sha=old_cache_index(OLD_CACHE)
    client=B49Client(cache);new_index,new404,new_journal_sha=old_cache_index(cache)
    inherited_journal=(OLD_CACHE/'requests.jsonl').read_bytes() if (OLD_CACHE/'requests.jsonl').exists() else b''
    fresh_journal_before=(cache/'requests.jsonl').read_bytes() if (cache/'requests.jsonl').exists() else b''
    (out/'inherited_requests.jsonl').write_bytes(inherited_journal)
    (out/'fresh_requests_before.jsonl').write_bytes(fresh_journal_before)
    needs=pd.read_parquet(plan_dir/'company_needs.parquet')
    states=[];facts=[];used=[];last_quota=0.;new=0
    def guard():
        nonlocal last_quota
        if time.monotonic()-started>=3600:
            raise TimeoutError('B49 acquisition wall cap')
        if shutil.disk_usage(ROOT).free<8*1024**3:
            raise RuntimeError('B49 disk below8GiB')
        if client.stopped or (cache/'ACCESS_STOP.json').exists() or (OLD_CACHE/'ACCESS_STOP.json').exists():
            raise sec.AccessStopped('B49 source access stop')
        if time.monotonic()-last_quota>=60:
            sec.old.monitor_usage(out);last_quota=time.monotonic()
    guard()
    for needed in needs.sort_values(['trial_count','cik'],ascending=[False,True]).itertuples():
        guard();cik=int(needed.cik);url=f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json'
        state=dict(cik=cik,url=url,needed_trial_count=int(needed.trial_count),state='not_attempted_pilot_limit')
        if url in old404|new404 and url not in old_index and url not in new_index:
            state.update(state='source404_unknown',evidence_journal_sha256=journal_sha if url in old404 else new_journal_sha)
        elif url not in old_index and url not in new_index and max_new_downloads is not None and new>=max_new_downloads:
            pass
        else:
            try:
                if url in old_index:
                    data,meta=cached_body(old_index[url]);state['cache_origin']='inherited_verified'
                elif url in new_index:
                    data,meta=cached_body(new_index[url]);state['cache_origin']='fresh_b49_reused'
                else:
                    new+=1;data,meta=client.get(url)
                    meta=bind_success(cache,url,data,meta);state['cache_origin']='fresh_b49'
                used.append(meta);value=json.loads(data)
                try:
                    _,method=checked_cik(value.get('cik'),cik)
                    if not isinstance(value.get('facts'),dict):
                        raise ValueError('Facts must be dictionary')
                except ValueError as exc:
                    state.update(state='schema_rejected_unknown',reason=str(exc),raw_sha256=meta['sha256'])
                else:
                    normalized=sec.normalize_facts(value,cik,needed.max_checkpoint);facts.append(normalized)
                    state.update(state='compatible',raw_sha256=meta['sha256'],reported_cik=value.get('cik'),reported_cik_type=type(value.get('cik')).__name__,normalization=method,fact_rows=len(normalized),max_checkpoint=str(needed.max_checkpoint))
            except FileNotFoundError:
                state.update(state='source404_unknown')
        states.append(state)
        write(out/f'progress_{cik:010d}.json',state)
        if len(states)%25==0:
            print(json.dumps(dict(stage='B49_acquire',completed=len(states),needed=len(needs),new_requests=new)),flush=True)
    fresh_journal_after=(cache/'requests.jsonl').read_bytes() if (cache/'requests.jsonl').exists() else b''
    (out/'fresh_requests_after.jsonl').write_bytes(fresh_journal_after)
    if not fresh_journal_after.startswith(fresh_journal_before):
        raise ValueError('Fresh request journal mutated instead of append-only')
    if (OLD_CACHE/'requests.jsonl').read_bytes()!=inherited_journal:
        raise ValueError('Inherited SEC journal changed during isolated B49 execution')
    states=bind_404_states(states,[('inherited_requests.jsonl',inherited_journal),('fresh_requests_after.jsonl',fresh_journal_after)])
    for state in states:
        write(out/f'source_{state["cik"]:010d}.json',state)
    allfacts=pd.concat(facts,ignore_index=True) if facts else sec.normalize_facts({},0,'2020-01-01')
    allfacts.to_parquet(out/'company_facts.parquet',index=False)
    write(out/'source_states.json',states);write(out/'used_source_inventory.json',used)
    counts=dict(needed_ciks=len(needs),states=pd.Series([s['state'] for s in states]).value_counts().to_dict(),facts=len(allfacts),eligible_facts=int(allfacts.eligible.sum()),
        fact_bearing_ciks=int(allfacts.cik.nunique()),eligible_ciks=int(allfacts.loc[allfacts.eligible,'cik'].nunique()),new_requests=new,
        recovered_decimal_string_sources=sum(s.get('normalization')=='exact_decimal_string_identity' for s in states))
    write(out/'counts.json',counts);write(out/'resource_usage.json',dict(**client.stats,seconds=time.monotonic()-started,peak_rss_bytes=sec.peak_rss(),duckdb_spill_bytes=0,free_disk_bytes=shutil.disk_usage(ROOT).free))
    return finish(out,'B49_sources',plan_manifest_sha256=sha(plan_dir/'manifest.json'),counts=counts,
        acquisition_complete=all(s['state'] in ['compatible','source404_unknown'] for s in states),identity_review_complete=False,
        inherited_journal_sha256=journal_sha,fresh_requests_before_sha256=hashlib.sha256(fresh_journal_before).hexdigest(),
        fresh_requests_after_sha256=hashlib.sha256(fresh_journal_after).hexdigest(),client_get_implementation_sha256=sha(sec.__file__))


def sec_features(targets,decisions,facts,include_probable):
    accepted=decisions[decisions.association.isin(['exact','probable'] if include_probable else ['exact'])]
    mapping=targets[['raw_name']].drop_duplicates().merge(accepted[['raw_name','entity_key','association']],on='raw_name',how='left',validate='one_to_one')
    mapping['cik']=pd.to_numeric(mapping.entity_key.str.removeprefix('sec:'),errors='coerce').astype('Int64')
    mapping['mapping_state']=mapping.association.fillna('unknown')
    mapping['valid_from']=None;mapping['valid_to']=None;mapping['validity_intervals']='[]'
    with sec.connect() as con:
        wide,long=sec.dated_join(targets,mapping,facts,con)
    columns=list(sec.COVERAGE+sec.VALUES)
    result=wide[KEYS+columns].rename(columns={c:'b49_'+c for c in columns})
    return result,long


def institution_features(targets,decisions,facts,include_probable):
    accepted=decisions[decisions.association.isin(['exact','probable'] if include_probable else ['exact'])].copy()
    accepted['source']=accepted.partition.str.rsplit(':',n=1).str[0]
    accepted['source_fy']=accepted.partition.str.rsplit(':',n=1).str[1].astype(int)
    metrics=sorted(facts.metric.unique())
    with sec.connect() as con:
        con.register('t',targets);con.register('m',accepted);con.register('f',facts)
        selected=con.execute('''SELECT t.nct_id,t.first_public_date,m.association,m.score,m.margin,
            f.*,year(t.first_public_date)-f.source_fy AS source_age_years
            FROM t JOIN m USING(raw_name) JOIN f USING(source,source_fy,entity_key)
            WHERE f.boundary_eligible AND f.value IS NOT NULL AND f.available_date IS NOT NULL
              AND CAST(f.available_date AS DATE)<CAST(t.first_public_date AS DATE)
              AND f.source_fy<year(t.first_public_date)
              AND CAST(f.source_period_end_upper_bound AS DATE)<CAST(t.first_public_date AS DATE)
            QUALIFY row_number() OVER(PARTITION BY t.nct_id,f.metric
              ORDER BY f.source_fy DESC,CAST(f.available_date AS DATE) DESC,f.entity_key)=1''').df()
    wide=targets[KEYS].copy()
    for metric in metrics:
        values=selected[selected.metric.eq(metric)].set_index('nct_id')
        prefix='b49_inst_'+metric
        v=wide.nct_id.map(values.value).astype(float)
        wide[prefix+'_observed']=v.notna().astype('int8')
        # Preserve units in source facts; signedlog stabilizes heavy-tailed USD
        # and separately named USD-thousands quantities, never add them.
        wide[prefix+'_signedlog1p']=np.sign(v)*np.log1p(np.abs(v))
        wide[prefix+'_age_years']=wide.nct_id.map(values.source_age_years).astype(float)
    return wide,selected


def features(plan_dir,sources,out):
    started=time.monotonic();pm=verify(plan_dir,'B49_plan');sm=verify(sources,'B49_sources')
    if sm['plan_manifest_sha256']!=sha(plan_dir/'manifest.json'):
        raise ValueError('B49 source/plan lineage mismatch')
    sec.authenticate();verify_parent(INST,'B43_actual_annual_facts');fresh(out)
    targets=pd.read_parquet(plan_dir/'targets.parquet')
    facts=pd.read_parquet(sources/'company_facts.parquet')
    sf=pd.read_parquet(plan_dir/'sec_decisions.parquet');idf=pd.read_parquet(plan_dir/'institution_decisions.parquet')
    institution=pd.read_parquet(INST/'resource_facts.parquet')
    groups={};counts={};coverage=[]
    expected=pd.read_parquet(BASE_KEYS).sort_values(KEYS).reset_index(drop=True)
    for branch,probable in [('exact',False),('exact_probable',True)]:
        sw,sl=sec_features(targets,sf,facts,probable);iw,il=institution_features(targets,idf,institution,probable)
        wide=sw.merge(iw,on=KEYS,how='outer',validate='one_to_one')
        pd.testing.assert_frame_equal(wide[KEYS].sort_values(KEYS).reset_index(drop=True),expected,check_dtype=False)
        if len(wide)!=112938 or wide.nct_id.duplicated().any():
            raise ValueError('B49 exact all112938keys required')
        columns=[c for c in wide if c not in KEYS]
        if any(not pd.api.types.is_numeric_dtype(wide[c]) for c in columns):
            raise ValueError('B49 nonnumeric predictor')
        if len(sl) and ((pd.to_datetime(sl.filed)>=pd.to_datetime(sl.checkpoint)) | (pd.to_datetime(sl.end)>pd.to_datetime(sl.filed))).any():
            raise ValueError('Future financial value')
        wide.to_parquet(out/(branch+'_features.parquet'),index=False)
        sl.to_parquet(out/(branch+'_selected_sec_facts.parquet'),index=False)
        il.to_parquet(out/(branch+'_selected_institution_facts.parquet'),index=False)
        groups[branch]=columns
        seccols=['b49_sec_observed_'+c for c in sec.CONCEPTS]
        instcols=[c for c in columns if c.startswith('b49_inst_') and c.endswith('_observed')]
        counts[branch]=dict(rows=len(wide),mapped_sec_trials=int(wide.b49_sec_mapped.sum()),
            sec_numeric_trials=int(wide[seccols].max(axis=1).sum()),institution_numeric_trials=int(wide[instcols].max(axis=1).sum()),
            any_numeric_trials=int(pd.concat([wide[seccols],wide[instcols]],axis=1).max(axis=1).sum()),
            selected_sec_rows=len(sl),selected_institution_rows=len(il),eligible_financial_ciks=int(sl.loc[sl.value.notna(),'cik'].nunique()),
            sec_observed={c:int(wide['b49_sec_observed_'+c].sum()) for c in sec.CONCEPTS})
        c=targets[KEYS+['lead_sponsor_class']].merge(wide[KEYS+seccols+instcols],on=KEYS,validate='one_to_one')
        c['branch']=branch;c['sec_numeric']=c[seccols].max(axis=1);c['institution_numeric']=c[instcols].max(axis=1)
        c=c.drop(columns=seccols+instcols)
        coverage.append(c)
    pd.concat(coverage,ignore_index=True).to_parquet(out/'coverage_by_target.parquet',index=False)
    counts['original_sec_numeric_trials']=4252;counts['original_sec_eligible_ciks']=158
    counts['new_exact_probable_numeric_trials']=counts['exact_probable']['sec_numeric_trials']-4252
    write(out/'counts.json',counts)
    return finish(out,'B49_resources',input_keys_sha256=sha(BASE_KEYS),plan_manifest_sha256=sha(plan_dir/'manifest.json'),source_manifest_sha256=sha(sources/'manifest.json'),
        institution_manifest_sha256=sha(INST/'manifest.json'),feature_groups=groups,identity_retrospective=True,institutional_policy_only=True,original_vintage_approved=False,
        counts=counts,acquisition_complete=sm['acquisition_complete'],identity_review_complete=False,seconds=time.monotonic()-started,
        feature_files={'exact':'exact_features.parquet','exact_probable':'exact_probable_features.parquet'})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['plan','acquire','features'])
    p.add_argument('--out',type=Path,required=True);p.add_argument('--plan',type=Path);p.add_argument('--sources',type=Path)
    p.add_argument('--cache',type=Path);p.add_argument('--max-new-downloads',type=int)
    a=p.parse_args()
    if a.stage=='plan': result=plan(a.out)
    elif a.stage=='acquire': result=acquire(a.plan,a.out,a.cache,a.max_new_downloads)
    else: result=features(a.plan,a.sources,a.out)
    print(json.dumps(dict(manifest=str(a.out/'manifest.json'),counts=result.get('counts',{})),default=str))


if __name__=='__main__':
    main()
