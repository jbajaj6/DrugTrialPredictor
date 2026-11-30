import json
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from phase_by_phase import text_examples_b42 as examples


def test_json_cannot_close_script():
    original = {'text': '</script><script>alert("unsafe")</script> & β'}
    serialized = examples.safe_json(original)
    assert '</script>' not in serialized
    assert json.loads(serialized) == original


def test_hash_failure_closed(tmp_path):
    path = tmp_path / 'source.txt'
    path.write_text('original')
    examples.verify(path, examples.digest(path))
    with pytest.raises(ValueError, match='Hash mismatch'):
        examples.verify(path, '0' * 64)


def test_selection_does_not_need_or_read_labels(tmp_path):
    records = []
    for phase in ('PHASE1', 'PHASE2', 'PHASE3'):
        for number in range(4):
            records.append(dict(nct_id=phase+str(number), first_public_nct_version=0,
                                first_public_date=pd.Timestamp('2017-02-15'),
                                phase_category=phase, lead_sponsor_name='Example sponsor'))
    path = tmp_path / 'features.parquet'
    pd.DataFrame(records).to_parquet(path)
    with duckdb.connect() as con:
        selected = examples.choose(con, path)
    assert len(selected) == 6
    assert selected.groupby('phase_category').size().eq(2).all()
    assert not any('label' in column for column in selected.columns)


def test_design_projection_excludes_results_and_status():
    columns = ' '.join(examples.TEXT_FIELDS) + json.dumps(examples.CHILDREN)
    assert not any(term in columns for term in examples.FORBIDDEN)
    assert examples.CHILDREN['intervention_arm_links'][:3] == ['source','parent_ord','item_ord']


def test_template_uses_escaped_text_and_explicit_nonresults_label():
    text = (examples.ROOT / 'visualizations/trial-text-examples-template.html').read_text()
    assert text.count('__EXAMPLE_DATA__') == 1
    assert '.innerHTML' not in text
    assert 'Planned outcome wording' in text
    assert 'No embeddings' in text
