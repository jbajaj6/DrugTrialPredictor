"""Synthetic B53 gate/lineage/pairing/portable fixed-estimator tests only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import pandas as pd
import pytest

from phase_by_phase import prior_phase_models_b53 as b

AUTHOR_ALIASES = ["prior_phase_models_b53.py", "/tmp/prior_phase_models_b53.py",
    "phase_by_phase.prior_phase_models_b53", "phase_by_phase.prior_phase_models_b53.py",
    "prior_phase_public_b52.py", "/tmp/prior_phase_public_b52.py",
    "phase_by_phase.prior_phase_public_b52", "phase_by_phase.prior_phase_public_b52.py",
    "C:\\tmp\\prior_phase_models_b53.py", "C:\\tmp\\prior_phase_public_b52.py",
    "PHASE_BY_PHASE.PRIOR_PHASE_MODELS_B53.PY", "phase_by_phase.prior_phase_public_b52.gate"]


def frame(n, prefix, date):
    f = pd.DataFrame({"nct_id": [prefix + str(i) for i in range(n)], "first_public_nct_version": [0] * n,
        "first_public_date": pd.to_datetime([date] * n), "phase_category": ["PHASE1", "PHASE2", "PHASE3", "MISSING_PHASE"] * (n // 4) + ["PHASE2"] * (n % 4),
        "study_type": ["INTERVENTIONAL"] * n, "label": np.arange(n) % 2, "reference_label": np.arange(n) % 2,
        "reference_unknown": [False] * n, "assumed_zero": [False] * n, "three_year_mature": [True] * n,
        "label_reason": ["synthetic_confirmed"] * n, "observation_cutoff": pd.to_datetime(["2024-01-01" if date.startswith("2016") else "2016-01-01"] * n),
        "uncertainty_group": ["sponsor_" + str(i % 5) for i in range(n)], "has_prior_candidate_evidence": np.arange(n) % 3 == 0})
    return f


@pytest.fixture
def baseline(tmp_path):
    data, models = tmp_path / "data", tmp_path / "baseline"
    (data / "folds").mkdir(parents=True)
    models.mkdir()
    (data / "manifest.json").write_text("{}")
    tr, va = frame(100, "T", "2010-01-01"), frame(50, "V", "2016-01-01")
    parts = {"train": tr, "validation": va}
    for part, f in parts.items():
        f.to_parquet(data / "folds" / f"2016_reference_{part}.parquet", index=False)
        f.to_parquet(models / f"2016_{'training' if part == 'train' else 'validation'}_keys.parquet", index=False)
    decision = {"task": "B48_PREFIT", "decision": "PASS_REAL_DATA_CHECKS", "independent": True, "evaluator": "independent_b50",
        "allow_model_fits": True, "data_manifest_sha256": b.sha(data / "manifest.json"), "model_code_sha256": b.B48_SHA,
        "test_code_sha256": b.B48_TEST_SHA, "approved_groups": list(b.base.GROUPS), "approved_cohorts": ["all"],
        "approved_outcomes": ["reference"], "approved_years": [2016]}
    freeze = {"code_sha256": b.B48_SHA, "test_code_sha256": b.B48_TEST_SHA, "data_manifest_sha256": b.sha(data / "manifest.json"),
        "model_cohort": "all", "outcomes": ["reference"], "years": [2016], "model_settings": b.base.MODEL_SETTINGS,
        "selected_groups": list(b.base.GROUPS), "feature_groups": {k: list(v) for k, v in b.base.GROUPS.items()}, "approval": decision,
        "cohort_folds": {"2016": b.base.cohort_fold_binding(parts)}}
    b.dump(models / "freeze.json", freeze)
    preds = []
    for group in b.base.GROUPS:
        for model in b.base.MODELS:
            p = va.assign(probability=np.where(va.label.eq(1), .8, .2), outcome="reference", year=2016, model=model, feature_group=group)
            preds.append(p)
            cell = models / f"2016_reference_{model}_{group.replace('+','_')}"
            cell.mkdir()
            (cell / "model.joblib").write_bytes(b"synthetic unused baseline weights; never loaded")
            p.to_parquet(cell / "predictions.parquet", index=False)
            b.dump(cell / "manifest.json", {"synthetic": True})
    pd.concat(preds, ignore_index=True).to_parquet(models / "validation_predictions.parquet", index=False)
    m = {"kind": "B48_models", "code_sha256": b.B48_SHA, "policy": b.base.POLICY,
         "freeze_sha256": b.sha(models / "freeze.json"), "actual_fits": 6,
         "output_sha256": {str(p.relative_to(models)): b.sha(p) for p in models.rglob("*") if p.is_file()}}
    b.dump(models / "manifest.json", m)
    review = tmp_path / "review.json"
    b.dump(review, {"task": "BASELINE_NUMERICAL_REVIEW", "decision": "PASS_NUMERICAL_REPLAY", "independent": True,
        "evaluator": "independent_b50", "allow_baseline_reuse": True, "baseline_manifest_sha256": b.sha(models / "manifest.json"),
        "baseline_data_manifest_sha256": b.sha(data / "manifest.json"), "baseline_runner_code_sha256": b.B48_SHA,
        "baseline_test_code_sha256": b.B48_TEST_SHA, "outcome": "reference", "cohort": "all", "years": [2016],
        "approved_feature_groups": list(b.base.GROUPS), "evidence_sha256": "a" * 64})
    return {"data": data, "models": models, "review": review, "manifest": m, "train": tr, "valid": va, "freeze": freeze}


def bind(x, **changes):
    args = {"outcome": "reference", "cohort": "all", "years": (2016,), "group": "design+sponsor", "columns": b.base.GROUPS["design+sponsor"]}
    args.update(changes)
    return b.baseline_binding(x["models"], x["review"], x["data"], **args)


def test_base_pins_and_scopes_no_baseline_fit_code():
    b.pin_base()
    assert b.COMPRESSION == ("xz", 3)
    assert b.SCOPES == {"core_prior": "design+sponsor", "resource_prior": "design+sponsor+exact_probable",
                        "resource_baseline": ["design+sponsor+exact", "design+sponsor+exact_probable"]}


def test_exact_key_pairing_reordered_rows_pass_and_changed_labels_or_duplicates_fail():
    f = frame(8, "A", "2016-01-01")
    b.same_keys_labels(f.iloc[::-1], f)
    for changed in [f.assign(label=1 - f.label), f.assign(nct_id="DUPLICATE"), f.iloc[:7], f.assign(first_public_nct_version=1)]:
        with pytest.raises(ValueError, match="differ|mismatch"):
            b.same_keys_labels(changed, f)


def test_prior_allowlist_exact_join_preserves_missing_no_coverage_filter():
    keys = frame(4, "A", "2016-01-01")[b.base.KEYS]
    prior = keys.copy()
    for col in b.prior.FEATURES:
        prior[col] = np.nan
    b.check_numeric_prior(prior)
    joined = b.exact_join(keys, prior, b.prior.FEATURES)
    assert len(joined) == 4 and joined[list(b.prior.FEATURES)].isna().all().all()
    for bad in [prior.assign(target_label=1), prior.assign(**{b.prior.FEATURES[0]: "text"}), prior.assign(**{b.prior.FEATURES[0]: np.inf})]:
        with pytest.raises(ValueError, match="allowlist|Nonnumeric|Infinite"):
            b.check_numeric_prior(bad)
    with pytest.raises(ValueError, match="complete target"):
        b.exact_join(keys, prior.iloc[:3], b.prior.FEATURES)


def test_baseline_completed_hashes_foldkeys_group_and_numerical_review(baseline):
    pred, metadata = bind(baseline)
    assert len(pred) == 150 and pred.feature_group.eq("design+sponsor").all()
    assert metadata["manifest_sha256"] == b.sha(baseline["models"] / "manifest.json")
    for changes in ({"cohort": "pure123"}, {"outcome": "unknown_zero"}, {"group": "design+sponsor+exact_probable"}):
        with pytest.raises(ValueError, match="mismatch|gate"):
            bind(baseline, **changes)
    cell = baseline["models"] / "2016_reference_logistic_design/model.joblib"
    cell.write_bytes(b"tamper unused weights proves all outputs authenticated")
    with pytest.raises(ValueError, match="hash mismatch"):
        bind(baseline)


@pytest.mark.parametrize("field,value", [("decision", "PASS_REAL_DATA_CHECKS"), ("task", "B48_PREFIT"), ("allow_baseline_reuse", 1),
    ("independent", False), ("evaluator", "self"), ("evaluator", "prior_phase_models_b53"), ("evidence_sha256", ""),
    ("baseline_manifest_sha256", "tamper"), ("baseline_runner_code_sha256", "tamper"), ("baseline_test_code_sha256", "tamper"),
    ("baseline_data_manifest_sha256", "tamper"), ("cohort", "pure123"), ("years", []), ("approved_feature_groups", ["design"])]
    + [("evaluator", alias) for alias in AUTHOR_ALIASES])
def test_baseline_review_not_generic_data_pass_and_requires_exact_bindings(baseline, field, value):
    review = json.loads(baseline["review"].read_text())
    b.dump(baseline["review"], {**review, field: value})
    with pytest.raises(ValueError, match="numerical reuse"):
        bind(baseline)


def test_baseline_incomplete_missing_cell_and_keyed_label_tamper_rejected(baseline):
    m = dict(baseline["manifest"])
    m["actual_fits"] = 5
    b.dump(baseline["models"] / "manifest.json", m)
    review = json.loads(baseline["review"].read_text())
    review["baseline_manifest_sha256"] = b.sha(baseline["models"] / "manifest.json")
    b.dump(baseline["review"], review)
    with pytest.raises(ValueError, match="Incomplete"):
        bind(baseline)
    m["actual_fits"] = 6
    m["output_sha256"] = dict(m["output_sha256"])
    del m["output_sha256"]["2016_reference_logistic_design/model.joblib"]
    b.dump(baseline["models"] / "manifest.json", m)
    review["baseline_manifest_sha256"] = b.sha(baseline["models"] / "manifest.json")
    b.dump(baseline["review"], review)
    with pytest.raises(ValueError, match="cell artifacts"):
        bind(baseline)


def test_exact_named_independent_gate_all_data_source_model_test_review_scopes(tmp_path, monkeypatch):
    monkeypatch.setattr(b, "pin_base", lambda: None)
    monkeypatch.setattr(b, "ROOT", tmp_path)
    (tmp_path / "tests").mkdir()
    for name in ("prior_phase_models_b53", "prior_phase_public_b52"):
        (tmp_path / "tests" / ("test_" + name + ".py")).write_text("synthetic hash binding")
    paths = {}
    for key in ("base_data", "prior_data", "baseline_models"):
        paths[key] = tmp_path / key
        paths[key].mkdir()
        (paths[key] / "manifest.json").write_text("{}")
    review = tmp_path / "review.json"
    review.write_text("{}")
    v = {"task": "B53_PREFIT", "decision": "PASS_REAL_DATA_CHECKS", "independent": True, "evaluator": "independent_b50", "allow_model_fits": True,
         "model_code_sha256": b.sha(Path(b.__file__)), "test_code_sha256": b.sha(tmp_path / "tests/test_prior_phase_models_b53.py"),
         "base_code_sha256": b.B48_SHA, "base_test_sha256": b.B48_TEST_SHA,
         "base_data_manifest_sha256": b.sha(paths["base_data"] / "manifest.json"), "prior_data_manifest_sha256": b.sha(paths["prior_data"] / "manifest.json"),
         "prior_code_sha256": b.sha(Path(b.prior.__file__)), "prior_test_sha256": b.sha(tmp_path / "tests/test_prior_phase_public_b52.py"),
         "baseline_manifest_sha256": b.sha(paths["baseline_models"] / "manifest.json"), "baseline_review_sha256": b.sha(review),
         "approved_outcomes": list(b.base.OUTCOMES), "approved_cohorts": list(b.base.COHORTS), "approved_years": list(b.base.YEARS),
         "approved_scopes": list(b.SCOPES), "approved_models": list(b.base.MODELS), "prior_feature_allowlist": list(b.prior.FEATURES)}
    v["approved_feature_groups"] = ["design+sponsor+prior", "design+sponsor+exact_probable+prior", *b.SCOPES["resource_baseline"]]
    approval = tmp_path / "approval.json"
    def call(**changes):
        b.dump(approval, {**v, **changes})
        return b.approval_gate(approval, paths["base_data"], paths["prior_data"], paths["baseline_models"], review, "reference", "pure123", (2016,), "core_prior")
    assert call() == v
    for reviewer in ("/root/resource_models_b43", "phase_by_phase.resource_auditor", "Independent Reviewer", "独立评审"):
        assert call(evaluator=reviewer)["evaluator"] == reviewer
    for alias in AUTHOR_ALIASES:
        with pytest.raises(ValueError, match="independent"):
            call(evaluator=alias)
    for field in ("model_code_sha256", "test_code_sha256", "base_code_sha256", "base_test_sha256", "base_data_manifest_sha256",
                  "prior_data_manifest_sha256", "prior_code_sha256", "prior_test_sha256", "baseline_manifest_sha256", "baseline_review_sha256"):
        with pytest.raises(ValueError, match="exact"):
            call(**{field: "tamper"})
    for changes in ({"independent": False}, {"evaluator": "self"}, {"evaluator": "/root/cross_completion_builder_b45"},
                    {"allow_model_fits": 1}, {"approved_cohorts": ["all"]}, {"approved_scopes": []},
                    {"approved_years": [2017]}, {"approved_models": ["logistic"]}, {"prior_feature_allowlist": []}, {"approved_feature_groups": []}):
        with pytest.raises(ValueError):
            call(**changes)
    resources = tmp_path / "resources"
    resources.mkdir()
    (tmp_path / "src/phase_by_phase").mkdir(parents=True)
    (tmp_path / "src/phase_by_phase/all_trials_resources_b49.py").write_text("synthetic resource code")
    (tmp_path / "tests/test_all_trials_resources_b49.py").write_text("synthetic resource tests")
    b.dump(resources / "manifest.json", {"code_sha256": b.sha(tmp_path / "src/phase_by_phase/all_trials_resources_b49.py")})
    resource_v = {**v, "prior_feature_allowlist": [], "resource_manifest_sha256": b.sha(resources / "manifest.json"),
                  "resource_code_sha256": b.sha(tmp_path / "src/phase_by_phase/all_trials_resources_b49.py"),
                  "resource_test_sha256": b.sha(tmp_path / "tests/test_all_trials_resources_b49.py")}
    b.dump(approval, resource_v)
    assert b.approval_gate(approval, paths["base_data"], None, None, None, "reference", "pure123", (2016,), "resource_baseline", resources) == resource_v
    for missing_resource in (None,):
        with pytest.raises(ValueError, match="B49"):
            b.approval_gate(approval, paths["base_data"], None, None, None, "reference", "pure123", (2016,), "resource_baseline", missing_resource)
    with pytest.raises(ValueError, match="silently use prior"):
        b.approval_gate(approval, paths["base_data"], paths["prior_data"], None, None, "reference", "pure123", (2016,), "resource_baseline", resources)


def test_worker_freeze_feature_key_hash_and_model_scope_fail_closed(tmp_path):
    cell = tmp_path / "2016_logistic_core_prior"
    cell.mkdir()
    tr, va = frame(100, "T", "2010-01-01"), frame(50, "V", "2016-01-01")
    tr.to_parquet(cell / "training_keys.parquet", index=False)
    va.to_parquet(cell / "validation_keys.parquet", index=False)
    columns = list(b.base.GROUPS["design+sponsor"]) + list(b.prior.FEATURES)
    (cell / "training_features.parquet").write_bytes(b"synthetic inputhash fixture")
    (cell / "validation_features.parquet").write_bytes(b"synthetic inputhash fixture")
    f = {"code_sha256": b.sha(Path(b.__file__)), "test_code_sha256": b.sha(b.ROOT / "tests/test_prior_phase_models_b53.py"),
         "policy": b.POLICY, "model_cohort": "all", "scope": "core_prior", "years": [2016], "feature_columns": columns,
         "cohort_folds": {"2016": b.base.cohort_fold_binding({"train": tr, "validation": va})},
         "cells": {cell.name: {"model": "logistic", "year": 2016, "group": "design+sponsor+prior", "columns": columns,
                               "input_sha256": {p.name: b.sha(p) for p in cell.iterdir()}}}}
    b.dump(tmp_path / "freeze.json", f)
    freeze_sha = b.sha(tmp_path / "freeze.json")
    assert b.check_cell(tmp_path, cell, freeze_sha, "logistic")[1]["year"] == 2016
    with pytest.raises(ValueError, match="feature/model"):
        b.check_cell(tmp_path, cell, freeze_sha, "random_forest")
    with pytest.raises(ValueError, match="freeze/cell"):
        b.check_cell(tmp_path, cell, "tamper", "logistic")
    (cell / "training_features.parquet").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="input hash"):
        b.check_cell(tmp_path, cell, freeze_sha, "logistic")


def test_cancellable_worker_terminates_on_live_resource_guard_failure(tmp_path, monkeypatch):
    cell = tmp_path / "cell"
    cell.mkdir()
    state = {"terminated": False}
    class Process:
        def wait(self, timeout):
            if not state["terminated"]:
                raise subprocess.TimeoutExpired("synthetic worker", timeout)
            return -15
        def terminate(self):
            state["terminated"] = True
        def kill(self):
            state["killed"] = True
    monkeypatch.setattr(b.subprocess, "Popen", lambda *a, **k: Process())
    monkeypatch.setattr(b.base, "resource_guard", lambda *a: (_ for _ in ()).throw(RuntimeError("synthetic8GiBfloor")))
    with pytest.raises(RuntimeError, match="8GiB"):
        b.run_worker(tmp_path, cell, "synthetic", "logistic", time.monotonic())
    assert state["terminated"] and "killed" not in state


def test_b53_resource_baseline_predictions_reusable_only_with_matching_numerical_review(baseline):
    path = baseline["models"]
    f = baseline["freeze"]
    group_map = dict(zip(b.base.GROUPS, b.SCOPES["resource_baseline"]))
    resource_sha = "c" * 64
    for source, dest in group_map.items():
        for model in b.base.MODELS:
            (path / f"2016_reference_{model}_{source.replace('+','_')}").rename(path / f"2016_reference_{model}_{dest.replace('+','_')}")
    p = pd.read_parquet(path / "validation_predictions.parquet")
    p["feature_group"] = p.feature_group.map(group_map)
    p.to_parquet(path / "validation_predictions.parquet", index=False)
    f.update({"code_sha256": b.sha(Path(b.__file__)), "test_code_sha256": b.sha(b.ROOT / "tests/test_prior_phase_models_b53.py"),
              "policy": b.POLICY, "scope": "resource_baseline", "selected_groups": b.SCOPES["resource_baseline"],
              "resources": {"manifest_sha256": resource_sha},
              "feature_groups": {g: list(b.base.GROUPS["design+sponsor"]) + ["b49_synthetic"] for g in b.SCOPES["resource_baseline"]}})
    f["approval"] = {**f["approval"], "task": "B53_PREFIT", "base_data_manifest_sha256": f["data_manifest_sha256"],
        "model_code_sha256": b.sha(Path(b.__file__)), "test_code_sha256": b.sha(b.ROOT / "tests/test_prior_phase_models_b53.py"),
        "approved_feature_groups": b.SCOPES["resource_baseline"], "resource_manifest_sha256": resource_sha}
    b.dump(path / "freeze.json", f)
    m = {**baseline["manifest"], "kind": "B53_resource_baseline", "policy": b.POLICY, "code_sha256": b.sha(Path(b.__file__)),
         "freeze_sha256": b.sha(path / "freeze.json"), "output_sha256": {str(x.relative_to(path)): b.sha(x) for x in path.rglob("*") if x.is_file() and x.name != "manifest.json"}}
    # Include nested cell manifests as well as models/predictions.
    for cell in path.iterdir():
        if cell.is_dir():
            m["output_sha256"][str((cell / "manifest.json").relative_to(path))] = b.sha(cell / "manifest.json")
    b.dump(path / "manifest.json", m)
    review = json.loads(baseline["review"].read_text())
    review.update({"baseline_manifest_sha256": b.sha(path / "manifest.json"), "baseline_runner_code_sha256": b.sha(Path(b.__file__)),
                   "baseline_test_code_sha256": b.sha(b.ROOT / "tests/test_prior_phase_models_b53.py"),
                   "approved_feature_groups": b.SCOPES["resource_baseline"]})
    b.dump(baseline["review"], review)
    selected, _ = b.baseline_binding(path, baseline["review"], baseline["data"], "reference", "all", (2016,),
        "design+sponsor+exact_probable", f["feature_groups"]["design+sponsor+exact_probable"], {"manifest_sha256": resource_sha})
    assert len(selected) == 150


def test_saved_pair_diagnostics_same_pure_phase2_phase3_and_prior_missing_groups():
    f = frame(12, "V", "2016-01-01").assign(outcome="reference", year=2016, probability=.7, baseline_probability=.4)
    d = {x["subset"]: x for x in b.extra_diagnostics(f)}
    assert d["pure123_common_validation"]["new"]["n"] == 9
    assert d["phase2"]["new"]["n"] == d["phase3"]["new"]["n"] == 3
    assert d["has_prior_candidate_evidence"]["new"]["n"] == 4
    assert d["no_prior_candidate_evidence"]["baseline"]["n"] == 8
    assert d["pure123_common_validation"]["key_sha256"] == b.base.key_signature(b.base.select_cohort(f, "pure123"))
    assert all(x["new"]["n"] == x["baseline"]["n"] for x in d.values())
    f["baseline_probability"] = f.probability
    intervals = b.paired_intervals(f, draws=10)
    assert intervals["valid_draws"] > 0
    assert all(values == [0., 0.] for values in intervals["intervals"].values())


@pytest.mark.parametrize("name", b.base.MODELS)
def test_actual_fixed_missing_unseen_fit_xz_predictions_and_fresh_process_portability(tmp_path, name):
    import joblib
    from threadpoolctl import threadpool_limits
    cols = [b.base.CAT[0], b.prior.FEATURES[0], b.prior.FEATURES[1], b.prior.FEATURES[2]]
    train = pd.DataFrame({cols[0]: pd.Categorical(["known", "other", None, "known"] * 20),
        cols[1]: pd.Series([True, False, pd.NA, True] * 20, dtype="boolean"),
        cols[2]: pd.Series([pd.NA] * 80, dtype="Float64"), cols[3]: np.tile([0., 1., np.nan, 2.], 20)})
    valid = train.iloc[:12].copy()
    valid[cols[0]] = "validation_only"
    clf = b.base.make_model(name, cols)
    assert clf.named_steps["normalize"].func is b.base.canonical_features
    assert clf.named_steps["normalize"].func.__module__ == "phase_by_phase.all_trials_b48"
    with threadpool_limits(limits=2):
        clf.fit(train, np.arange(80) % 2)
        expected = clf.predict_proba(valid)[:, 1]
    assert np.isfinite(expected).all() and ((expected >= 0) & (expected <= 1)).all()
    assert all(clf.named_steps["model"].get_params()[k] == v for k, v in b.base.MODEL_SETTINGS[name].items())
    if name == "random_forest":
        assert len(clf.named_steps["model"].estimators_) == 1000
    if name == "hist_gradient_boosting":
        assert clf.named_steps["model"].n_iter_ == 200
    joblib.dump(clf, tmp_path / "xz.joblib", compress=b.COMPRESSION)
    joblib.dump(clf, tmp_path / "uncompressed.joblib", compress=0)
    assert (tmp_path / "xz.joblib").read_bytes().startswith(b"\xfd7zXZ")
    np.testing.assert_array_equal(joblib.load(tmp_path / "xz.joblib").predict_proba(valid)[:, 1], expected)
    np.testing.assert_array_equal(joblib.load(tmp_path / "uncompressed.joblib").predict_proba(valid)[:, 1], expected)
    valid.to_parquet(tmp_path / "valid.parquet", index=False)
    code = "import joblib,pandas as pd,numpy as np,sys; m=joblib.load(sys.argv[1]); assert m.named_steps['normalize'].func.__module__=='phase_by_phase.all_trials_b48'; np.save(sys.argv[3],m.predict_proba(pd.read_parquet(sys.argv[2]))[:,1])"
    subprocess.run([sys.executable, "-c", code, str(tmp_path / "xz.joblib"), str(tmp_path / "valid.parquet"), str(tmp_path / "fresh.npy")],
                   check=True, env=os.environ.copy(), timeout=60)
    np.testing.assert_array_equal(np.load(tmp_path / "fresh.npy"), expected)


@pytest.mark.parametrize("scope,expected_fits", [("core_prior", 3), ("resource_baseline", 6)])
def test_complete_synthetic_model_writer_freezes_before_mock_workers_no_baseline_refit(tmp_path, monkeypatch, scope, expected_fits):
    """Exercise actual preparation/worker dispatch/report/hash writer, no fits."""
    monkeypatch.setattr(b, "PROCESSED", tmp_path)
    data, prior_data, baseline_models, resources = [tmp_path / x for x in ("data", "prior", "baseline", "resources")]
    for path in (data, prior_data, baseline_models, resources):
        path.mkdir()
        (path / "manifest.json").write_text("{}")
    review, approval = tmp_path / "review.json", tmp_path / "approval.json"
    review.write_text("{}")
    approval.write_text("{}")
    (data / "folds").mkdir()
    tr, va = frame(100, "T", "2010-01-01"), frame(50, "V", "2016-01-01")
    pad = frame(112938 - 150, "PADDING", "2019-01-01")
    rows = pd.concat([tr, va, pad], ignore_index=True)[b.base.KEYS + ["phase_category", "study_type"]]
    for col in b.base.GROUPS["design+sponsor"]:
        if col not in rows:
            rows[col] = "known_category" if col in b.base.CAT else 0.
    rows.to_parquet(data / "feature_rows.parquet", index=False)
    rows[b.base.KEYS].assign(sponsor_key="synthetic_sponsor").to_parquet(data / "identity_history_audit.parquet", index=False)
    p = rows[b.base.KEYS].copy()
    for col in b.prior.FEATURES:
        p[col] = np.nan
    p.to_parquet(prior_data / "feature_rows.parquet", index=False)
    for part, f in (("train", tr), ("validation", va)):
        f.to_parquet(data / "folds" / f"2016_reference_{part}.parquet", index=False)
    monkeypatch.setattr(b.base, "verify", lambda *args: {"output_sha256": {"synthetic": "fixture"}})
    monkeypatch.setattr(b, "verify_prior", lambda *args: {"output_sha256": {"synthetic": "fixture"}})
    monkeypatch.setattr(b, "approval_gate", lambda *args: {"synthetic_only_no_real_permission": True})
    old = pd.concat([va.assign(probability=.4, outcome="reference", year=2016, model=model, feature_group="design+sponsor") for model in b.base.MODELS], ignore_index=True)
    monkeypatch.setattr(b, "baseline_binding", lambda *args: (old, {"synthetic_only": True}))
    def resource_join(f, _):
        f = f.assign(b49_exact_fixture=np.nan, b49_probable_fixture=np.nan)
        groups = {"design+sponsor+exact": tuple(b.base.GROUPS["design+sponsor"]) + ("b49_exact_fixture",),
                  "design+sponsor+exact_probable": tuple(b.base.GROUPS["design+sponsor"]) + ("b49_probable_fixture",)}
        return f, groups, {"manifest_sha256": "synthetic_resource_binding"}
    monkeypatch.setattr(b.base, "resource_join", resource_join)
    monkeypatch.setattr(b.base, "resource_guard", lambda *args: None)
    monkeypatch.setattr(b.base, "sponsor_intervals", lambda *args: {"synthetic": True})
    monkeypatch.setattr(b, "paired_intervals", lambda *args: {"synthetic": True})
    calls = []
    def worker(out, cell, freeze_sha, model, started):
        freeze, plan = b.check_cell(out, cell, freeze_sha, model)
        assert freeze["model_settings"] == b.base.MODEL_SETTINGS
        calls.append(plan["group"])
        assert ("baseline_predictions.parquet" in plan["input_sha256"]) == (scope == "core_prior")
        n = len(pd.read_parquet(cell / "validation_keys.parquet"))
        np.save(cell / "probabilities.npy", np.full(n, .6))
        (cell / "model.joblib").write_bytes(b"synthetic dispatch fixture; not a fitted model")
    monkeypatch.setattr(b, "run_worker", worker)
    monkeypatch.setattr(b.base, "make_model", lambda *args: pytest.fail("No baseline or real estimator fit in synthetic writer test"))
    out = tmp_path / ("b53_synthetic_" + scope)
    result = b.model_run(data, prior_data if scope == "core_prior" else None, baseline_models if scope == "core_prior" else None,
                         review if scope == "core_prior" else None, approval, out, "reference", years=(2016,), scope=scope,
                         resources=resources if scope == "resource_baseline" else None)
    assert result["actual_fits"] == expected_fits == len(calls)
    assert set(calls) == ({"design+sponsor+prior"} if scope == "core_prior" else set(b.SCOPES["resource_baseline"]))
    freeze = json.loads((out / "freeze.json").read_text())
    assert len(freeze["cells"]) == expected_fits and freeze["model_cohort_keys"] == 112938
    prediction_file = "paired_validation_predictions.parquet" if scope == "core_prior" else "validation_predictions.parquet"
    saved = pd.read_parquet(out / prediction_file)
    assert len(saved) == 50 * expected_fits
    if scope == "core_prior":
        assert not saved.has_prior_candidate_evidence.any()  # unavailable prior does not drop targets
        assert saved.baseline_probability.eq(.4).all()
    else:
        assert freeze["paths"]["prior_data"] is None and freeze["selected_groups"] == b.SCOPES["resource_baseline"]
    assert all(b.sha(out / name) == digest for name, digest in result["output_sha256"].items())
