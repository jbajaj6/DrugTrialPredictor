"""Recovery controls: completed immutable cells, exact approval and safe archives."""
import importlib.util
import json
from pathlib import Path

import pytest

PATH = Path(__file__).parents[1] / "harness/resume_b48_checkpoint.py"
spec = importlib.util.spec_from_file_location("resume_b48_checkpoint", PATH)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


def test_inventory_is_sorted_stable_and_content_sensitive(tmp_path):
    (tmp_path / "b").write_text("2")
    (tmp_path / "a").write_text("1")
    before = r.inventory(tmp_path)
    assert list(before) == ["a", "b"]
    assert r.inventory_sha(before) == r.inventory_sha(dict(reversed(list(before.items()))))
    (tmp_path / "a").write_text("3")
    assert r.inventory_sha(before) != r.inventory_sha(r.inventory(tmp_path))


def test_completed_cell_requires_all_outputs_and_rejects_tamper(tmp_path):
    for name in ("model.joblib", "probabilities.npy", "predictions.parquet", "report.json"):
        (tmp_path / name).write_bytes(b"fixture only")
    (tmp_path / "manifest.json").write_text(json.dumps({"freeze_sha256": "freeze", "output_sha256": r.inventory(tmp_path)}))
    r.verify_cell(tmp_path, "freeze")
    with pytest.raises(ValueError, match="different freeze"):
        r.verify_cell(tmp_path, "other")
    (tmp_path / "model.joblib").write_bytes(b"changed")
    with pytest.raises(ValueError, match="inventory mismatch"):
        r.verify_cell(tmp_path, "freeze")


def test_preserve_partial_moves_without_deleting_and_refuses_completed(tmp_path):
    cell, archive = tmp_path / "cell", tmp_path / "archive"
    cell.mkdir(); archive.mkdir()
    (cell / "fit.log").write_text("interrupted")
    r.preserve_partial(cell, archive)
    assert not cell.exists() and (archive / "cell/fit.log").read_text() == "interrupted"
    cell.mkdir(); (cell / "manifest.json").write_text("{}")
    with pytest.raises(ValueError, match="completed"):
        r.preserve_partial(cell, archive)


def test_missing_or_self_recovery_gate_rejected(tmp_path):
    out, data = tmp_path / "out", tmp_path / "data"
    out.mkdir(); data.mkdir()
    for p in (out / "freeze.json", data / "manifest.json", tmp_path / "approval.json"):
        p.write_text("{}")
    gate = tmp_path / "recovery.json"
    gate.write_text(json.dumps({"independent": True, "evaluator": "root", "allow_resume": True}))
    with pytest.raises(ValueError, match="Independent"):
        r.resume_gate(gate, out, data, tmp_path / "approval.json")
