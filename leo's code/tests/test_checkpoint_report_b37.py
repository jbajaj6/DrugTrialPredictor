import hashlib
import json

import pytest

from phase_by_phase.checkpoint_report_b37 import load_metrics, select_pair


def test_pair_preserves_fixed_model_and_matched_support():
    rows = [{'model': 'rf', 'group': g, 'n': 15, 'positive': 5} for g in ('a', 'b')]
    rows.append({'model': 'hgb', 'group': 'b', 'n': 30, 'positive': 10})
    before, after = select_pair(rows, {'model': 'rf'}, 'group', ('a', 'b'), ('n', 'positive'))
    assert before['model'] == after['model'] == 'rf'
    rows[1]['positive'] = 4
    with pytest.raises(ValueError, match='Unmatched'):
        select_pair(rows, {'model': 'rf'}, 'group', ('a', 'b'), ('n', 'positive'))


def test_missing_or_duplicate_estimates_fail_closed():
    with pytest.raises(ValueError, match='Expected one'):
        select_pair([], {}, 'group', ('a', 'b'), ('n',))
    rows = [{'group': g, 'n': 1} for g in ('a', 'a', 'b')]
    with pytest.raises(ValueError, match='Expected one'):
        select_pair(rows, {}, 'group', ('a', 'b'), ('n',))


def test_manifest_and_metric_authentication(tmp_path):
    data = tmp_path / 'metrics.json'
    data.write_text('[{"n": 1}]')
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps({'output_sha256': {'metrics.json': hashlib.sha256(data.read_bytes()).hexdigest()}}))
    pin = hashlib.sha256(manifest.read_bytes()).hexdigest()
    assert load_metrics(tmp_path, pin, 'metrics.json') == [{'n': 1}]
    with pytest.raises(ValueError, match='manifest'):
        load_metrics(tmp_path, 'wrong', 'metrics.json')
    data.write_text('[{"n": 2}]')
    with pytest.raises(ValueError, match='content'):
        load_metrics(tmp_path, pin, 'metrics.json')
