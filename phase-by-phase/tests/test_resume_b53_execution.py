"""Synthetic execution recovery only: no estimator fits or production data."""
import importlib.util
import json
from pathlib import Path
import subprocess
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

SPEC = importlib.util.spec_from_file_location("resume_b53_execution", Path(__file__).parents[1] / "harness/resume_b53_execution.py")
r = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(r)


@pytest.fixture
def checkpoint(tmp_path, monkeypatch):
    original, out = tmp_path / "b53_original", tmp_path / "b53_resume"
    original.mkdir()
    monkeypatch.setattr(r.b, "PROCESSED", tmp_path)
    clock = {"wall": 2000.0, "mono": 1100.0}
    monkeypatch.setattr(r.time, "time", lambda: clock["wall"])
    monkeypatch.setattr(r.time, "monotonic", lambda: clock["mono"])
    monkeypatch.setattr(r.b, "check_worker_cohort", Mock())
    monkeypatch.setattr(r.b, "metrics", lambda y, p, outcome: {"n": len(y), "positive": int(y.sum()), "outcome": outcome})
    monkeypatch.setattr(r.b, "sponsor_intervals", lambda _: {"synthetic": True})
    monkeypatch.setattr(r.b, "diagnostics", lambda _: [])
    guard = Mock()
    monkeypatch.setattr(r.b, "resource_guard", guard)
    data, resources = tmp_path / "data", tmp_path / "resources"
    data.mkdir()
    resources.mkdir()
    r.b.dump(data / "manifest.json", {"synthetic": "data"})
    r.b.dump(resources / "manifest.json", {"synthetic": "resources"})
    approval = tmp_path / "approval.json"
    decision = {"synthetic": "original fixed approval"}
    r.b.dump(approval, decision)
    approval_gate = Mock(return_value=decision)
    monkeypatch.setattr(r.p, "approval_gate", approval_gate)
    keys = pd.DataFrame({"nct_id": ["SYNTHETIC0", "SYNTHETIC1"], "label": [0, 1]})
    f = {"code_sha256": r.B53_SHA, "test_code_sha256": r.B53_TEST_SHA, "policy": r.p.POLICY,
         "scope": "resource_baseline", "years": list(r.b.YEARS), "outcome": "unknown_zero", "outcomes": ["unknown_zero"],
         "model_cohort": "pure123", "selected_groups": r.p.SCOPES["resource_baseline"], "model_settings": r.b.MODEL_SETTINGS,
         "feature_groups": {g: ["x"] for g in r.p.SCOPES["resource_baseline"]}, "cells": {},
         "cohort_folds": {str(y): {"support": {"estimable": True}} for y in r.b.YEARS},
         "approval": decision, "approval_sha256": r.b.sha(approval), "data_manifest_sha256": r.b.sha(data / "manifest.json"),
         "paths": {"approval": str(approval), "base_data": str(data), "resources": str(resources),
                   "prior_data": None, "baseline_models": None, "baseline_review": None}}
    for year in r.b.YEARS:
        for part in ("training", "validation"):
            keys.to_parquet(original / f"{year}_{part}_keys.parquet", index=False)
        for group in r.p.SCOPES["resource_baseline"]:
            for model in r.b.MODELS:
                name = f"{year}_unknown_zero_{model}_{group.replace('+', '_')}"
                cell = original / name
                cell.mkdir()
                keys.to_parquet(cell / "training_keys.parquet", index=False)
                keys.to_parquet(cell / "validation_keys.parquet", index=False)
                pd.DataFrame({"x": [0., 1.], "label": [0, 1]}).to_parquet(cell / "training_features.parquet", index=False)
                pd.DataFrame({"x": [0., 1.]}).to_parquet(cell / "validation_features.parquet", index=False)
                f["cells"][name] = {"model": model, "year": year, "group": group, "columns": ["x"],
                                     "input_sha256": r.inventory(cell)}
    r.b.dump(original / "freeze.json", f)
    freeze_sha = r.b.sha(original / "freeze.json")
    completed = list(f["cells"])[:16]
    for name in completed:
        cell, plan = original / name, f["cells"][name]
        (cell / "model.joblib").write_bytes(b"synthetic completed model bytes")
        (cell / "fit.log").write_text("synthetic fit log\n")
        np.save(cell / "probabilities.npy", [.2, .8])
        pred = r.validated_prediction(cell, plan, f)
        pred.to_parquet(cell / "predictions.parquet", index=False)
        r.b.dump(cell / "report.json", r.cell_report(pred, plan, f))
        r.b.dump(cell / "manifest.json", {"freeze_sha256": freeze_sha, "output_sha256": r.inventory(cell)})
    unfinished = list(f["cells"])[16]
    # Even a plausible model/probability pair without its manifest is unfinished.
    (original / unfinished / "model.joblib").write_bytes(b"NEVER COPY unfinished model")
    np.save(original / unfinished / "probabilities.npy", [.99, .01])
    (original / unfinished / "fit.log").write_text("unfinished\n")
    gate_path = tmp_path / "recovery.json"
    gate = {"task": "B53_EXECUTION_RESUME", "decision": "PASS_EXECUTION_RECOVERY", "allow_resume": True,
            "independent": True, "evaluator": "independent_execution_reviewer", "resume_code_sha256": r.b.sha(Path(r.__file__)),
            "resume_test_sha256": r.b.sha(Path(__file__)), "model_code_sha256": r.B53_SHA, "model_test_sha256": r.B53_TEST_SHA,
            "original_directory": str(original.resolve()), "recovery_directory": str(out.resolve()), "freeze_sha256": freeze_sha,
            "partial_inventory_sha256": r.inventory_sha(r.inventory(original)), "completed_cell_names": sorted(completed),
            "completed_cells": 16, "original_approval_sha256": f["approval_sha256"], "data_manifest_sha256": f["data_manifest_sha256"],
            "original_started_at": 1000.0, "original_deadline": 4600.0, "original_attempt_id": 13}
    r.b.dump(gate_path, gate)
    workers = []

    def worker(root, cell, digest, model, started):
        assert r.b.sha(root / "freeze.json") == digest == freeze_sha
        assert cell.name not in completed
        assert set(p.name for p in cell.iterdir()) == r.INPUTS
        assert model == f["cells"][cell.name]["model"]
        assert started == 100.0  # 1000 elapsed seconds are never reset.
        workers.append(cell.name)
        (cell / "model.joblib").write_bytes(b"synthetic new model")
        (cell / "fit.log").write_text("synthetic worker\n")
        np.save(cell / "probabilities.npy", [.2, .8])

    worker_mock = Mock(side_effect=worker)
    monkeypatch.setattr(r.p, "run_worker", worker_mock)
    return types_namespace(original=original, out=out, gate=gate, gate_path=gate_path, f=f, completed=completed,
                           unfinished=unfinished, clock=clock, workers=workers, worker=worker_mock, guard=guard,
                           approval_gate=approval_gate)


def types_namespace(**kwargs):
    from types import SimpleNamespace
    return SimpleNamespace(**kwargs)


@pytest.fixture(params=["core_prior", "resource_prior"])
def prior_checkpoint(checkpoint, request, monkeypatch):
    """Native prior freeze/writer schema, not a renamed resource-baseline fixture."""
    c, scope = checkpoint, request.param
    original, out = c.original.parent / "b53_prior_original", c.original.parent / "b53_prior_resume"
    original.mkdir()
    prior, baseline = original.parent / "prior", original.parent / "baseline"
    prior.mkdir()
    baseline.mkdir()
    r.b.dump(prior / "manifest.json", {"synthetic": "prior"})
    r.b.dump(baseline / "manifest.json", {"synthetic": "baseline models"})
    r.b.dump(baseline / "freeze.json", {"synthetic": "baseline freeze"})
    (baseline / "validation_predictions.parquet").write_bytes(b"synthetic already accepted baseline bytes")
    review = original.parent / "baseline_review.json"
    r.b.dump(review, {"synthetic": "named numerical reuse"})
    f = {k: v for k, v in c.f.items() if k not in ("cells", "scope", "outcomes", "selected_groups", "feature_groups", "data_manifest_sha256", "paths")}
    f.update({"scope": scope, "base_data_manifest_sha256": c.f["data_manifest_sha256"], "prior_data_manifest_sha256": r.b.sha(prior / "manifest.json"),
              "feature_columns": ["x"], "feature_group": r.p.SCOPES[scope] + "+prior", "cells": {},
              "paths": {**c.f["paths"], "prior_data": str(prior), "baseline_models": str(baseline), "baseline_review": str(review)},
              "baseline": {"path": str(baseline.resolve()), "manifest_sha256": r.b.sha(baseline / "manifest.json"),
                           "freeze_sha256": r.b.sha(baseline / "freeze.json"), "review_path": str(review.resolve()), "review_sha256": r.b.sha(review),
                           "baseline_group": r.p.SCOPES[scope], "used_output_sha256": {name: r.b.sha(baseline / name) for name in ("freeze.json", "validation_predictions.parquet")}}})
    if scope == "core_prior":
        f["paths"]["resources"] = None
    keys = pd.DataFrame({"nct_id": ["SYNTHETIC0", "SYNTHETIC1"], "first_public_nct_version": [0, 0],
                         "first_public_date": ["2010-01-01", "2010-01-02"], "label": [0, 1], "has_prior_candidate_evidence": [False, True]})

    def paired_report(pred):
        assert "baseline_probability" in pred and "has_prior_candidate_evidence" in pred
        return {"metrics": r.b.metrics(pred.label, pred.probability, f["outcome"]),
                "baseline_metrics": r.b.metrics(pred.label, pred.baseline_probability, f["outcome"]),
                "differences_new_minus_baseline": {}, "uncertainty": {"synthetic": True},
                "paired_uncertainty": {"synthetic": "paired"}, "diagnostics": [], "paired_diagnostics": []}

    monkeypatch.setattr(r.p, "report", paired_report)
    for year in r.b.YEARS:
        for model in r.b.MODELS:
            name = f"{year}_{model}_{scope}_prior"
            cell = original / name
            cell.mkdir()
            keys.to_parquet(cell / "training_keys.parquet", index=False)
            keys.to_parquet(cell / "validation_keys.parquet", index=False)
            pd.DataFrame({"x": [0., 1.], "label": [0, 1]}).to_parquet(cell / "training_features.parquet", index=False)
            pd.DataFrame({"x": [0., 1.]}).to_parquet(cell / "validation_features.parquet", index=False)
            keys[r.b.KEYS].assign(baseline_probability=[.3, .7]).to_parquet(cell / "baseline_predictions.parquet", index=False)
            f["cells"][name] = {"model": model, "year": year, "group": f["feature_group"], "columns": ["x"], "input_sha256": r.inventory(cell)}
    r.b.dump(original / "freeze.json", f)
    digest = r.b.sha(original / "freeze.json")
    completed = list(f["cells"])[:4]
    for name in completed:
        cell, plan = original / name, f["cells"][name]
        (cell / "model.joblib").write_bytes(b"synthetic completed prior model")
        (cell / "fit.log").write_text("synthetic completed prior\n")
        np.save(cell / "probabilities.npy", [.2, .8])
        pred = r.validated_prediction(cell, plan, f)
        pred.to_parquet(cell / "predictions.parquet", index=False)
        r.b.dump(cell / "report.json", r.cell_report(pred, plan, f))
        r.b.dump(cell / "manifest.json", {"freeze_sha256": digest, "output_sha256": r.inventory(cell)})
    unfinished = list(f["cells"])[4]
    (original / unfinished / "model.joblib").write_bytes(b"unfinished prior model must not copy")
    gate = {**c.gate, "original_directory": str(original.resolve()), "recovery_directory": str(out.resolve()), "freeze_sha256": digest,
            "partial_inventory_sha256": r.inventory_sha(r.inventory(original)), "completed_cell_names": sorted(completed), "completed_cells": 4,
            "prior_data_manifest_sha256": f["prior_data_manifest_sha256"], "baseline_manifest_sha256": f["baseline"]["manifest_sha256"],
            "baseline_review_sha256": f["baseline"]["review_sha256"], "original_attempt_id": 21, "original_exit_code": 1}
    gate_path = original.parent / "prior_recovery.json"
    r.b.dump(gate_path, gate)
    workers = []

    def worker(root, cell, freeze_sha, model, started):
        assert freeze_sha == digest and r.b.sha(root / "freeze.json") == digest
        assert set(path.name for path in cell.iterdir()) == r.inputs(scope)
        assert cell.name not in completed and started == 100
        workers.append(cell.name)
        (cell / "model.joblib").write_bytes(b"synthetic new prior model")
        (cell / "fit.log").write_text("synthetic worker\n")
        np.save(cell / "probabilities.npy", [.2, .8])

    worker_mock = Mock(side_effect=worker)
    monkeypatch.setattr(r.p, "run_worker", worker_mock)
    return types_namespace(original=original, out=out, gate_path=gate_path, gate=gate, f=f, completed=completed, worker=worker_mock,
                           workers=workers, clock=c.clock, unfinished=unfinished, baseline=baseline)


def test_prior_recovery_uses_native_paired_schema_and_observed_failed_exit(prior_checkpoint):
    c = prior_checkpoint
    before = r.inventory(c.original)
    result = r.resume(c.original, c.gate_path, c.out)
    assert r.inventory(c.original) == before
    assert result["actual_fits"] == 12 and result["reused_complete_fits"] == 4 and result["new_fits"] == 8
    assert result["kind"] == "B53_models" and result["scope"] == c.f["scope"]
    assert result["original_exit_code"] == 1 and result["seconds"] == 1000
    assert len(c.workers) == 8 and not set(c.completed).intersection(c.workers)
    assert not (c.out / "validation_predictions.parquet").exists()
    predictions = pd.read_parquet(c.out / "paired_validation_predictions.parquet")
    assert len(predictions) == 24 and predictions.baseline_probability.tolist() == [.3, .7] * 12
    reports = json.loads((c.out / "reports.json").read_text())
    aggregates = json.loads((c.out / "aggregate_metrics.json").read_text())
    assert len(reports) == 12 and len(aggregates) == 3
    assert all(x["cohort"] == "pure123" and "paired_uncertainty" in x and "baseline_metrics" in x for x in reports + aggregates)
    for name in c.completed:
        assert r.inventory(c.original / name) == r.inventory(c.out / name)
    provenance = json.loads((c.out / "execution_recovery.json").read_text())
    assert provenance["original_exit_code"] == 1 and provenance["original_attempt_id"] == 21


def test_prior_fifth_input_tamper_rejected_before_worker(prior_checkpoint):
    c = prior_checkpoint
    (c.original / c.unfinished / "baseline_predictions.parquet").write_bytes(b"tampered baseline")
    c.gate["partial_inventory_sha256"] = r.inventory_sha(r.inventory(c.original))
    r.b.dump(c.gate_path, c.gate)
    with pytest.raises(ValueError, match="input hash"):
        r.resume(c.original, c.gate_path, c.out)
    c.worker.assert_not_called()
    assert not c.out.exists()


def test_prior_lineage_change_rejected_without_baseline_refits(prior_checkpoint):
    c = prior_checkpoint
    (c.baseline / "validation_predictions.parquet").write_bytes(b"changed saved baseline")
    with pytest.raises(ValueError, match="Frozen baseline prediction"):
        r.resume(c.original, c.gate_path, c.out)
    c.worker.assert_not_called()


@pytest.mark.parametrize("value", [True, 0, "1"])
def test_observed_original_exit_cannot_be_boolean_success_or_string(checkpoint, value):
    c = checkpoint
    c.gate["original_exit_code"] = value
    r.b.dump(c.gate_path, c.gate)
    with pytest.raises(ValueError, match="Original exit"):
        r.resume(c.original, c.gate_path, c.out)
    c.worker.assert_not_called()


def test_preserves_all_original_bytes_reuses16_and_fits_only8(checkpoint):
    c = checkpoint
    before = r.inventory(c.original)
    result = r.resume(c.original, c.gate_path, c.out)
    assert r.inventory(c.original) == before
    assert result["actual_fits"] == 24
    assert result["reused_complete_fits"] == 16 and result["new_fits"] == 8
    assert len(c.workers) == 8 and not set(c.workers).intersection(c.completed)
    assert result["original_exit_code"] is None and result["seconds"] == 1000.0
    for name in c.completed:
        assert r.inventory(c.original / name) == r.inventory(c.out / name)
    assert (c.out / c.unfinished / "model.joblib").read_bytes() == b"synthetic new model"
    assert (c.original / c.unfinished / "model.joblib").read_bytes() == b"NEVER COPY unfinished model"
    recovery = json.loads((c.out / "execution_recovery.json").read_text())
    assert recovery["original_deadline"] == 4600 and recovery["elapsed_before_recovery"] == 1000
    assert recovery["original_attempt_id"] == 13 and recovery["original_exit_code"] is None
    assert all(call.args[1] == 100 for call in c.guard.call_args_list)
    assert len(pd.read_parquet(c.out / "validation_predictions.parquet")) == 48
    assert len(json.loads((c.out / "reports.json").read_text())) == 24
    assert len(json.loads((c.out / "aggregate_metrics.json").read_text())) == 6


@pytest.mark.parametrize("filename", ["model.joblib", "probabilities.npy", "predictions.parquet", "report.json", "training_features.parquet"])
def test_completed_tamper_rejected_before_copy_or_worker(checkpoint, filename):
    c = checkpoint
    with (c.original / c.completed[0] / filename).open("ab") as stream:
        stream.write(b"tamper")
    with pytest.raises(ValueError):
        r.resume(c.original, c.gate_path, c.out)
    assert not c.out.exists()
    c.worker.assert_not_called()


def test_frozen_input_tamper_rejected_even_if_partial_inventory_reapproved(checkpoint):
    c = checkpoint
    (c.original / c.unfinished / "training_features.parquet").write_bytes(b"tamper")
    c.gate["partial_inventory_sha256"] = r.inventory_sha(r.inventory(c.original))
    r.b.dump(c.gate_path, c.gate)
    with pytest.raises(ValueError, match="input hash"):
        r.resume(c.original, c.gate_path, c.out)
    c.worker.assert_not_called()


@pytest.mark.parametrize("filename", ["model.joblib", "report.json", "predictions.parquet"])
def test_complete_manifest_checks_remain_required_if_outer_inventory_reapproved(checkpoint, filename):
    c = checkpoint
    with (c.original / c.completed[0] / filename).open("ab") as stream:
        stream.write(b"tamper")
    c.gate["partial_inventory_sha256"] = r.inventory_sha(r.inventory(c.original))
    r.b.dump(c.gate_path, c.gate)
    with pytest.raises(ValueError, match="Completed cell inventory"):
        r.resume(c.original, c.gate_path, c.out)
    assert not c.out.exists()
    c.worker.assert_not_called()


@pytest.mark.parametrize("field,value", [("independent", False), ("evaluator", "resume_b53_execution.py"),
                                           ("resume_test_sha256", "wrong"), ("original_deadline", 5000),
                                           ("completed_cells", 17), ("original_started_at", True)])
def test_recovery_gate_fails_closed(checkpoint, field, value):
    c = checkpoint
    c.gate[field] = value
    r.b.dump(c.gate_path, c.gate)
    with pytest.raises(ValueError):
        r.resume(c.original, c.gate_path, c.out)
    assert not c.out.exists()
    c.worker.assert_not_called()


def test_original_deadline_counts_review_and_queue_wait(checkpoint):
    c = checkpoint
    c.clock["wall"] = 4600
    with pytest.raises(TimeoutError, match="Original cumulative"):
        r.resume(c.original, c.gate_path, c.out)
    assert not c.out.exists()
    c.worker.assert_not_called()


def test_fresh_guard_failure_stops_before_copy_or_fit(checkpoint):
    c = checkpoint
    c.guard.side_effect = RuntimeError("fresh live quota unavailable")
    before = r.inventory(c.original)
    with pytest.raises(RuntimeError, match="fresh live"):
        r.resume(c.original, c.gate_path, c.out)
    assert r.inventory(c.original) == before
    assert not (c.out / "freeze.json").exists()
    c.worker.assert_not_called()


def test_worker_timeout_keeps_original_and_never_emits_success_manifest(checkpoint):
    c = checkpoint
    before = r.inventory(c.original)
    c.worker.side_effect = TimeoutError("mock worker cap")
    with pytest.raises(TimeoutError, match="worker cap"):
        r.resume(c.original, c.gate_path, c.out)
    assert r.inventory(c.original) == before
    assert not (c.out / "manifest.json").exists()
    assert c.worker.call_args.args[-1] == 100


def test_final_inventory_delay_cannot_publish_after_original_deadline(checkpoint, monkeypatch):
    c = checkpoint
    original_inventory = r.inventory
    before = original_inventory(c.original)

    def slow_final_inventory(directory):
        value = original_inventory(directory)
        if directory == c.out:
            c.clock["wall"] = 4600
            c.clock["mono"] = 3700
        return value

    monkeypatch.setattr(r, "inventory", slow_final_inventory)
    with pytest.raises(TimeoutError, match="Original cumulative"):
        r.resume(c.original, c.gate_path, c.out)
    assert not (c.out / "manifest.json").exists()
    assert original_inventory(c.original) == before


@pytest.mark.parametrize("escalate", [False, True])
def test_existing_worker_cleans_up_on_deadline_without_real_process(tmp_path, monkeypatch, escalate):
    """The helper delegates cleanup to the unchanged B53 worker implementation."""
    cell = tmp_path / "cell"
    cell.mkdir()
    process = Mock()
    if escalate:
        process.wait.side_effect = [subprocess.TimeoutExpired("mock", 5), 0]
    monkeypatch.setattr(r.p.subprocess, "Popen", Mock(return_value=process))
    monkeypatch.setattr(r.p.time, "monotonic", lambda: 3601)
    with pytest.raises(TimeoutError, match="fixed3600"):
        r.p.run_worker(tmp_path, cell, "synthetic", "logistic", 0)
    process.terminate.assert_called_once()
    if escalate:
        process.kill.assert_called_once()
        assert process.wait.call_count == 2
    else:
        process.kill.assert_not_called()
        process.wait.assert_called_once_with(timeout=5)
