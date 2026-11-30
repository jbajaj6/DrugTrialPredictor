"""Synthetic completed-run fixtures only; never inspect unfinished real scores."""
import json

import pytest

from phase_by_phase import completion_matrix_report_b47 as b


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True))
    return b.sha(path)


def finish(directory, **metadata):
    return write(directory / "manifest.json", {**metadata, "output_sha256": {
        str(p.relative_to(directory)): b.sha(p) for p in sorted(directory.rglob("*")) if p.is_file() and p != directory / "manifest.json"}})


def metrics(folds=1, auc=.63):
    return {"auc_completion": auc, "ap_completion": .8, "brier": .17, "log_loss": .5,
            "indices": 100 * folds, "pairs": 105 * folds, "components": 10 if folds == 1 else 20,
            "stopped_pairs": 20 * folds, "completed_pairs": 85 * folds, "effective_index_weight": float(100 * folds)}


def uncertainty(m):
    return {"groups": m["components"], "requested_draws": 200, "valid_draws": 200,
            "method": "200_transitive_name_NCT_cluster_bootstrap_pointwise_not_multiplicity_adjusted",
            "intervals": {"auc_completion": [.4, .85], "ap_completion": [.7, .9], "brier": [.12, .22], "log_loss": [.3, .7]}}


@pytest.fixture
def fixture(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    support = []
    for cell in b.CELLS:
        for mode in b.MODES:
            for year in b.YEARS:
                estimable = not (cell == "PHASE1_TO_PHASE3" and mode == "component" and year == 2016)
                support.append({"cell": cell, "year": year, "purge_mode": mode, "estimable": estimable,
                                "train_known_indices": 200 if estimable else 92, "train_known_pairs": 210 if estimable else 93,
                                "train_class0_indices": 40, "validation_known_indices": 100,
                                "validation_known_pairs": 105, "validation_groups": 10,
                                "validation_class0_indices": 20, "validation_unknown_only_indices": 15})
    write(data / "fold_support.json", support)
    dm = {"kind": "B45_data_full", "code_sha256": b.MODEL_CODE_SHA,
          "counts": {"pilot_limit": 0}, "policy": {"features": ["index_design", "dated_sponsor"]},
          "output_sha256": {"fold_support.json": b.sha(data / "fold_support.json")}}
    data_sha = write(data / "manifest.json", dm)
    monkeypatch.setattr(b, "DATA_SHA", data_sha)
    monkeypatch.setattr(b, "ROOT", tmp_path)
    (tmp_path / "visualizations").mkdir()
    approval = {"decision": "PASS_REAL_DATA_CHECKS", "allow_model_fits": True, "independent": True,
                "evaluator": "independent_data_reviewer", "data_manifest_sha256": data_sha,
                "model_code_sha256": b.MODEL_CODE_SHA, "test_code_sha256": b.MODEL_TEST_SHA}

    def run(directory, cells):
        directory.mkdir()
        freeze = {"approval": approval, "approval_sha256": "a" * 64,
                  "data_manifest_sha256": data_sha, "data_code_sha256": b.MODEL_CODE_SHA,
                  "model_code_sha256": b.MODEL_CODE_SHA, "test_code_sha256": b.MODEL_TEST_SHA,
                  "data_outputs": dm["output_sha256"], "features": dm["policy"]["features"], "policy": dm["policy"],
                  "years": b.YEARS, "purge_modes": list(b.MODES), "cells": cells, "model_settings": b.SETTINGS}
        freeze_sha = write(directory / "freeze.json", freeze)
        reports, review_folds, skips = [], [], []
        aggregates = []
        for cell in cells:
            for mode in b.MODES:
                relevant = [s for s in support if s["cell"] == cell and s["purge_mode"] == mode]
                for s in relevant:
                    if not s["estimable"]:
                        reports.append({"cell": cell, "year": s["year"], "purge_mode": mode, "support": s, "decision": "not_estimable_support_threshold"})
                        skips.append(f"{s['year']}_{cell}_{mode}")
                        continue
                    for model in b.MODELS:
                        m = metrics(auc=.53 + .02 * b.CELLS.index(cell) + (.01 if model == "hist_gradient_boosting" else 0))
                        row = {"cell": cell, "year": s["year"], "purge_mode": mode, "model": model,
                               "metrics": m, "uncertainty": uncertainty(m), "support": s, "seconds": 1.}
                        reports.append(row)
                        review_folds.append({k: row[k] for k in ("cell", "year", "purge_mode", "model", "metrics", "uncertainty")})
                        sub = directory / f"{s['year']}_{cell}_{mode}_{model}"
                        sub.mkdir()
                        write(sub / "report.json", row)
                        for name in ("model.joblib", "predictions.parquet", "probabilities.npy", "training_features.parquet", "validation_features.parquet", "training_keys.parquet", "validation_keys.parquet", "fit.log"):
                            (sub / name).write_bytes(b"opaque-synthetic-fixture-not-deserialized")
                        finish(sub, freeze_sha256=freeze_sha)
                years = [s["year"] for s in relevant if s["estimable"]]
                for model in b.MODELS:
                    m = metrics(len(years), .53 + .02 * b.CELLS.index(cell) + (.01 if model == "hist_gradient_boosting" else 0))
                    aggregates.append({"cell": cell, "purge_mode": mode, "model": model, "fold_years": years,
                                       "metrics": m, "uncertainty": uncertainty(m)})
        write(directory / "reports.json", reports)
        write(directory / "aggregate_metrics.json", aggregates)
        (directory / "validation_predictions.parquet").write_bytes(b"opaque-synthetic-fixture")
        run_sha = finish(directory, kind="B45_models", freeze_sha256=freeze_sha,
                         actual_fits=len(review_folds), reports=len(reports))
        evidence_path = tmp_path / (directory.name + "-evidence.json")
        evidence_sha = write(evidence_path, {"decision": "PASS_REAL_DATA_CHECKS", "independent": True,
            "evaluator": "independent_numeric_reviewer", "holdout_reads": 0, "fits_performed_by_reviewer": 0,
            "preprocessing_train_only_checked": True, "model_manifest_sha256": run_sha,
            "freeze_sha256": freeze_sha, "data_manifest_sha256": data_sha, "approval_sha256": "a" * 64,
            "fitted_models_replayed": len(review_folds), "aggregates": aggregates, "per_fold": review_folds,
            "skipped": skips})
        return directory, run_sha, evidence_path, evidence_sha
    priority = run(tmp_path / "priority", ["PHASE1_TO_PHASE3"])
    remaining = run(tmp_path / "remaining", [c for c in b.CELLS if c != "PHASE1_TO_PHASE3"])
    monkeypatch.setattr(b, "PRIORITY_SHA", priority[1])
    return {"data": data, "priority": priority[0], "remaining": remaining[0],
            "priority_evidence": priority[2], "remaining_evidence": remaining[2],
            "remaining_sha": remaining[1], "priority_evidence_sha": priority[3], "remaining_evidence_sha": remaining[3]}


def test_complete_authenticated_six_cell_projection(fixture):
    r = b.load(**fixture)
    assert len(r["primary"]) == 12 and len(r["component_sensitivity"]) == 12
    assert len(r["yearly"]) == 94 and len(r["unsupported"]) == 1
    assert all(x["fold_years"] == b.YEARS for x in r["primary"])
    row = next(x for x in r["component_sensitivity"] if x["cell"] == "PHASE1_TO_PHASE3")
    assert row["fold_years"] == [2017, 2018, 2019]
    assert not r["training_performed"] and not r["holdout_accessed"]


def test_missing_final_manifest_never_reads_unfinished_scores(fixture):
    (fixture["remaining"] / "manifest.json").unlink()
    (fixture["priority"] / "reports.json").write_text("invalid JSON should never be read")
    with pytest.raises(ValueError, match="Incomplete run"):
        b.load(**fixture)


@pytest.mark.parametrize("member", ["aggregate_metrics.json", "freeze.json", "validation_predictions.parquet"])
def test_tampered_root_member_rejected(fixture, member):
    (fixture["priority"] / member).write_bytes(b"tampered")
    with pytest.raises(ValueError, match="hash mismatch"):
        b.load(**fixture)


def test_tampered_binary_model_rejected_without_deserializing(fixture):
    model = next(fixture["priority"].glob("*/model.joblib"))
    model.write_bytes(b"not-a-model")
    with pytest.raises(ValueError, match="hash mismatch"):
        b.load(**fixture)


def test_data_hash_or_evidence_binding_tamper_rejected(fixture):
    (fixture["data"] / "fold_support.json").write_text("[]")
    with pytest.raises(ValueError, match="hash mismatch"):
        b.load(**fixture)


def test_independent_evidence_is_required(fixture):
    path = fixture["priority_evidence"]
    e = json.loads(path.read_text())
    e["evaluator"] = "/root/cross_completion_builder_b45"
    fixture["priority_evidence_sha"] = write(path, e)
    with pytest.raises(ValueError, match="Independent acceptance"):
        b.load(**fixture)


def test_changed_score_in_review_rejected_even_if_review_hash_bound(fixture):
    path = fixture["priority_evidence"]
    e = json.loads(path.read_text())
    e["per_fold"][0]["metrics"]["auc_completion"] = .99
    fixture["priority_evidence_sha"] = write(path, e)
    with pytest.raises(ValueError, match="independent replay"):
        b.load(**fixture)


def test_unsupported_fold_not_silently_aggregated(fixture):
    path = fixture["priority_evidence"]
    e = json.loads(path.read_text())
    next(row for row in e["aggregates"] if row["purge_mode"] == "component")["fold_years"] = b.YEARS
    fixture["priority_evidence_sha"] = write(path, e)
    with pytest.raises(ValueError, match="fold years"):
        b.load(**fixture)


@pytest.mark.parametrize("field,value", [("auc_completion", float("nan")), ("auc_completion", 1.1), ("indices", 2000), ("stopped_pairs", 0), ("effective_index_weight", 1.)])
def test_invalid_metrics_and_denominators_rejected(field, value):
    m = metrics()
    m[field] = value
    with pytest.raises(ValueError):
        b.metric_checks({"metrics": m, "uncertainty": uncertainty(m)})


def test_duplicate_rows_rejected():
    row = {"cell": b.CELLS[0], "model": "random_forest", "purge_mode": "name_nct"}
    with pytest.raises(ValueError, match="Duplicate"):
        b.unique([row, row])


def test_html_exact_tables_caveats_and_no_zero_lower_triangle(fixture):
    r = b.load(**fixture)
    doc = b.html(r, "chart.png", "data.json")
    assert "ROC-AUC, not accuracy" in doc
    assert "Not asked" not in doc  # the image carries this label, with accessible alternative text
    assert "not asked, not zero" in doc
    assert "2017–2019 only" in doc and "92 known training indices" in doc
    assert "No final holdout" in doc
    assert "candidate" in doc and "future cohort selection" in doc
    assert doc.count("<table>") == 4
    assert "<script" not in doc and "https://" not in doc
    assert "0.530000" in doc


def test_actual_synthetic_render_fresh_png_html_json(fixture):
    stem = b.ROOT / "visualizations/phase-completion-matrix-synthetic-v1"
    r = b.build(**fixture, out=stem)
    assert stem.with_suffix(".png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert r["output_sha256"][stem.with_suffix(".html").name] == b.sha(stem.with_suffix(".html"))
    assert json.loads(stem.with_suffix(".json").read_text())["primary"] == r["primary"]
    with pytest.raises(FileExistsError):
        b.build(**fixture, out=stem)
    with pytest.raises(ValueError, match="authorized"):
        b.build(**fixture, out=b.ROOT / "wrong")


def test_actual_integer_one_patch_color_equals_float_one(tmp_path, monkeypatch):
    """Matplotlib integer colors index the LUT; AUCs must be normalized floats."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.figure import Figure
    captured = []
    original_close = plt.close
    monkeypatch.setattr(plt, "close", lambda fig: captured.append(fig))
    monkeypatch.setattr(Figure, "savefig", lambda *args, **kwargs: None)
    colors = []
    try:
        for auc in (1, 1.0):
            report = {"primary": [{"cell": cell, "model": model, "metrics": {"auc_completion": auc}}
                                  for cell in b.CELLS for model in b.MODELS]}
            b.plot(report, tmp_path / "synthetic-color.png")
            figure = captured[-1]
            colors.append(figure.axes[0].patches[0].get_facecolor())
        assert colors[0] == colors[1] == plt.get_cmap("cividis")(1.0)
        assert colors[0] != plt.get_cmap("cividis")(1)
    finally:
        for figure in captured:
            original_close(figure)
