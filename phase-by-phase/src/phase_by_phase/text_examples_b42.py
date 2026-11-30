"""Read-only, exact-version historical design-text gallery; no model or labels."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

import duckdb

from . import completion_sponsor_b33 as base

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'data/processed/b38_features_2026-11-27_v1'
CLEAN = ROOT / 'data/processed/anamnesis_full_b11a_repair2_2026-11-25'
TEXT_FIELDS = ('brief_title', 'official_title', 'brief_summary',
               'detailed_description', 'eligibility_criteria',
               'intervention_model_description', 'masking_description')
CHILDREN = {
    'arm_groups': ['ord', 'arm_label', 'arm_type', 'description'],
    'interventions': ['ord', 'intervention_name', 'intervention_type', 'description'],
    'intervention_arm_links': ['source', 'parent_ord', 'item_ord',
                              'intervention_ord', 'arm_group_ord', 'raw_label'],
    'primary_outcomes': ['ord', 'measure', 'description', 'time_frame'],
    'conditions': ['ord', 'condition'],
}
FORBIDDEN = ('completion_label', 'overall_status', 'why_stopped',
             'results_outcome', 'p_value', 'completion_date')


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify(path: Path, expected: str) -> None:
    if digest(path) != expected:
        raise ValueError('Hash mismatch: ' + str(path))


def safe_json(value) -> str:
    """JSON script payload cannot terminate its containing HTML element."""
    return json.dumps(value, ensure_ascii=False, indent=2, default=str,
                      allow_nan=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')


def choose(con, path: Path):
    """Selection sees exact keys and metadata only, never target labels."""
    return con.execute("""SELECT nct_id, first_public_nct_version, first_public_date,
        phase_category, lead_sponsor_name FROM read_parquet(?)
        WHERE phase_category IN ('PHASE1','PHASE2','PHASE3')
        AND first_public_date>=DATE '2016-01-01' AND first_public_date<DATE '2019-01-01'
        QUALIFY row_number() OVER(PARTITION BY phase_category ORDER BY hash(nct_id))<=2
        ORDER BY phase_category,nct_id""", [str(path)]).df()


def records(con, query: str, parameters=None) -> list[dict]:
    result = con.execute(query, parameters or [])
    names = [col[0] for col in result.description]
    return [dict(zip(names, row)) for row in result.fetchall()]


def extract(out: Path, html_out: Path) -> dict:
    if out.resolve().parent != (ROOT / 'data/processed').resolve() or not out.name.startswith('b42_'):
        raise ValueError('Fresh local b42 output required')
    if html_out.resolve().parent != (ROOT / 'visualizations').resolve() or not re.fullmatch(r'trial-text-examples(?:-v[1-9][0-9]*)?\.html', html_out.name):
        raise ValueError('Only dedicated viewer output allowed')
    if out.exists() or html_out.exists():
        raise FileExistsError('B42 preserves previous outputs')
    auth, core_files = base.authenticate_inputs()
    proposal = json.loads((ROOT / 'harness/NIH_SEC_EXPANSION_2026-11-30.json').read_text())
    for name, expected in proposal['baseline']['sha256'].items():
        verify(ROOT / name, expected)
    inventory = json.loads(base.INVENTORY.read_text())
    raw = Path(inventory['source_root'])
    clean_manifest = json.loads((CLEAN / 'manifest.json').read_text())
    input_hashes = dict(auth['sha256'])
    input_hashes[str(BASE / 'feature_rows.parquet')] = digest(BASE / 'feature_rows.parquet')
    input_hashes[str(CLEAN / 'manifest.json')] = digest(CLEAN / 'manifest.json')
    # Authenticate each used raw partition before reading any of its row values.
    for table in CHILDREN:
        for part in inventory['tables'][table]['files']:
            verify(raw / part['relative_path'], part['sha256'])
            input_hashes[part['relative_path']] = part['sha256']
    for name in ('arms_clean.parquet', 'interventions_clean.parquet'):
        verify(CLEAN / name, clean_manifest['output_files_sha256'][name])
        input_hashes[str(CLEAN / name)] = digest(CLEAN / name)
    con = duckdb.connect(config={'memory_limit': '1GiB', 'threads': '1',
                                 'max_temp_directory_size': '0B'})
    selected = choose(con, BASE / 'feature_rows.parquet')
    if len(selected) != 6 or selected.nct_id.nunique() != 6:
        raise ValueError('Expected six distinct development examples')
    con.register('selected', selected)
    core_columns = ','.join('c.' + col for col in TEXT_FIELDS)
    trials = records(con, f"""SELECT s.*,c.ct_gov_version,{core_columns}
        FROM selected s JOIN read_parquet(?) c ON s.nct_id=c.nct_id
        AND s.first_public_nct_version=c.nct_version ORDER BY s.phase_category,s.nct_id""",
        [[str(path) for path in core_files]])
    if len(trials) != 6:
        raise ValueError('Core exact-version join changed example count')
    all_children = {}
    for table, cols in CHILDREN.items():
        projection = ','.join('c.' + col for col in cols)
        files = [str(raw / part['relative_path']) for part in inventory['tables'][table]['files']]
        all_children[table] = records(con, f"""SELECT c.nct_id,c.nct_version,{projection},
            c.is_obsolete,filename AS source_file
            FROM read_parquet(?,filename=true) c JOIN selected s
            ON c.nct_id=s.nct_id AND c.nct_version=s.first_public_nct_version
            ORDER BY c.nct_id,c.nct_version""", [files])
    # Real raw-versus-clean equality checks, restricted to the selected versions.
    checks = {}
    for table, clean_name in [('arm_groups', 'arms_clean'), ('interventions', 'interventions_clean')]:
        cols = ['nct_id', 'nct_version'] + CHILDREN[table]
        clean_rows = records(con, f"""SELECT {','.join('c.'+x for x in cols)}
            FROM read_parquet(?) c JOIN selected s ON c.nct_id=s.nct_id
            AND c.nct_version=s.first_public_nct_version""", [str(CLEAN / (clean_name + '.parquet'))])
        raw_rows = [{key: row[key] for key in cols} for row in all_children[table]]
        canonical = lambda rows: sorted(json.dumps(row, sort_keys=True, default=str) for row in rows)
        if canonical(clean_rows) != canonical(raw_rows):
            raise ValueError('Raw-clean exact text mismatch: ' + table)
        checks[table] = {'rows': len(raw_rows), 'raw_clean_exact_equality': True}
    for trial in trials:
        trial['source_commit'] = inventory['source_commit']
        trial['public_date'] = trial['first_public_date'].date().isoformat()
        # Stored zero is not a verified mapping to the website's display number.
        trial['history_url'] = 'https://clinicaltrials.gov/study/' + trial['nct_id'] + '?tab=history'
        for table, rows in all_children.items():
            trial[table] = [row for row in rows if row['nct_id'] == trial['nct_id']]
    payload = {
        'kind': 'B42_historical_design_text_examples_no_labels_no_models',
        'selection': 'two hash-ordered NCTs per pure phase, first-public2016–18; illustrative not representative',
        'timing': 'Exact inherited first-public version only; child ordinals are version-specific',
        'citation': 'ClinicalTrials.gov records; Anamnesis Data clinical_trials_history, CC BY-NC4.0',
        'trials': trials,
    }
    queries = json.dumps({'core': TEXT_FIELDS, 'children': CHILDREN})
    if any(term in queries for term in FORBIDDEN):
        raise ValueError('Forbidden projection')
    template_path = ROOT / 'visualizations/trial-text-examples-template.html'
    template = template_path.read_text()
    if template.count('__EXAMPLE_DATA__') != 1:
        raise ValueError('Expected one escaped data placeholder')
    out.mkdir()
    (out / 'examples.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + '\n')
    html_out.write_text(template.replace('__EXAMPLE_DATA__', safe_json(payload)))
    manifest = {
        'kind': payload['kind'], 'source_commit': inventory['source_commit'],
        'input_sha256': input_hashes, 'code_sha256': digest(Path(__file__)),
        'template_sha256': digest(template_path), 'selected_ncts': selected.nct_id.tolist(),
        'counts': {table: len(rows) for table, rows in all_children.items()},
        'raw_clean_checks': checks, 'no_outcomes_projected': True,
        'models_or_embeddings_run': False, 'duckdb_spill_allowed_bytes': 0,
        'output_sha256': {'examples.json': digest(out / 'examples.json'), str(html_out): digest(html_out)},
    }
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    con.close()
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--html-out', type=Path, default=ROOT / 'visualizations/trial-text-examples.html')
    args = parser.parse_args()
    result = extract(args.out, args.html_out)
    print(json.dumps({key: value for key, value in result.items() if key != 'input_sha256'}, indent=2))


if __name__ == '__main__':
    main()
