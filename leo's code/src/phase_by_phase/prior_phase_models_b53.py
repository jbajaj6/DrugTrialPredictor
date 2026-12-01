"""B53 independently gated optional prior-evidence fits, reusing B48 predictions.

No baseline is refitted. All classifiers/preprocessing/metrics come from the
hash-pinned imported B48 module, never from a serialized __main__ helper.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess
import sys
import time

import numpy as np
import pandas as pd

from . import all_trials_b48 as base
from . import prior_phase_public_b52 as prior

ROOT, PROCESSED = base.ROOT, base.PROCESSED
B48_SHA = "eecb31cbb562af7079e60b305019220fb605416a8da068cd801c67a6ef4b3ab9"
B48_TEST_SHA = "01044b766b0594d8eb32a6b903489bf229de481c582a5f94e2765683d6e6b09a"
SCOPES = {"core_prior": "design+sponsor", "resource_prior": "design+sponsor+exact_probable",
          "resource_baseline": ["design+sponsor+exact", "design+sponsor+exact_probable"]}
COMPRESSION = ("xz", 3)
AUDIT = base.KEYS + ["phase_category", "study_type", "reference_label", "reference_unknown", "assumed_zero",
                     "three_year_mature", "label", "label_reason", "observation_cutoff", "uncertainty_group"]
POLICY = {"task": "B53_optional_prior_evidence_models", "base_code_sha256": B48_SHA, "base_test_sha256": B48_TEST_SHA,
          "cohorts": list(base.COHORTS), "outcomes": list(base.OUTCOMES), "years": list(base.YEARS),
          "scopes": SCOPES, "models": base.MODEL_SETTINGS, "baseline": "authenticated_saved_B48_predictions_only_no_refits_no_joblib_loading",
          "comparison": "identical_eligible_validation_KEYS_labels_outcome_cohort_year_group_with_without_prior_no_priorcoverage_exclusion",
          "prior_features": "exact_approved_B52_numeric_allowlist_only_no_text_own_results_names_or_audit_predictors",
          "uncertainty": "200_paired_sponsor_cluster_pointwise_bootstrap_not_multiplicity_adjusted",
          "model_storage": {"joblib_compression": list(COMPRESSION), "all_fixed_trees_retained": True},
          "resource_limits": {"threads": 2, "seconds": 3600, "free_disk_GiB": 8, "reserve_percent": 7, "pause_used_percent": 90}}
sha, dump = base.sha, base.dump


def pin_base():
    if sha(Path(base.__file__)) != B48_SHA or sha(ROOT / "tests/test_all_trials_b48.py") != B48_TEST_SHA:
        raise ValueError("Frozen B48 code/test pin mismatch")


def named_independent(value):
    name = value.get("evaluator")
    if not isinstance(name, str):
        return False
    # Compare known authors as identities, whether supplied as agent names,
    # filenames, filesystem paths or qualified Python modules/symbols. Do not
    # inspect parent path components: /root/non_author remains a valid name.
    basename = name.strip().replace("\\", "/").rstrip("/").rsplit("/", 1)[-1].casefold()
    if basename.endswith(".py"):
        basename = basename[:-3]
    identities = ["".join(c for c in part if c.isalnum()) for part in basename.split(".")]
    identities = [part for part in identities if part]
    return bool(identities) and all(base.named_independent({**value, "evaluator": identity})
        and identity not in {"priorphasepublicb52", "priorphasemodelsb53"} for identity in identities)


def inventory(directory, manifest, used=None):
    listed = manifest.get("output_sha256")
    if not isinstance(listed, dict) or not listed:
        raise ValueError("Missing completed artifact output inventory")
    for name in listed if used is None else used:
        if name not in listed:
            raise ValueError("Required output absent from completed manifest: " + name)
        path = directory / name
        path.resolve().relative_to(directory.resolve())
        if sha(path) != listed[name]:
            raise ValueError("Artifact output hash mismatch: " + name)


def verify_prior(directory, base_data):
    pin_base()
    m = json.loads((directory / "manifest.json").read_text())
    if m.get("kind") != "B52_data" or m.get("code_sha256") != sha(Path(prior.__file__)) or m.get("test_code_sha256") != sha(ROOT / "tests/test_prior_phase_public_b52.py") or m.get("policy") != prior.POLICY:
        raise ValueError("Completed current independently audited full B52 data required")
    if m.get("authenticated", {}).get("base_data_manifest_sha256") != sha(base_data / "manifest.json") or m.get("feature_allowlist") != list(prior.FEATURES):
        raise ValueError("B52 base-data/feature allowlist mismatch")
    if m.get("coverage", {}).get("target_keys") != 112938:
        raise ValueError("B52 must preserve all112938 target keys")
    inventory(directory, m)
    return m


def exact_join(left, right, columns):
    if left.nct_id.duplicated().any() or right.nct_id.duplicated().any() or len(left) != len(right):
        raise ValueError("One-to-one complete target join required")
    joined = left.merge(right[base.KEYS + list(columns)], on=base.KEYS, how="left", validate="one_to_one", indicator=True)
    if not joined._merge.eq("both").all():
        raise ValueError("Missing/different exact target key")
    return joined.drop(columns="_merge")


def check_numeric_prior(rows):
    if set(rows.columns) != set(base.KEYS) | set(prior.FEATURES):
        raise ValueError("B52 features must be exactly KEYS and frozen numeric allowlist")
    for col in prior.FEATURES:
        if not pd.api.types.is_numeric_dtype(rows[col]) and not pd.api.types.is_bool_dtype(rows[col]):
            raise ValueError("Nonnumeric B52 predictor: " + col)
        if np.isinf(rows[col].astype(float)).any():
            raise ValueError("Infinite B52 predictor")


def same_keys_labels(actual, expected):
    if len(actual) != len(expected) or actual.nct_id.duplicated().any() or base.key_signature(actual) != base.key_signature(expected):
        raise ValueError("Baseline/new eligible fold keys differ")
    cols = [c for c in ("label", "reference_label", "reference_unknown", "assumed_zero", "phase_category", "study_type", "observation_cutoff") if c in expected]
    joined = expected[base.KEYS + cols].merge(actual[base.KEYS + cols], on=base.KEYS, validate="one_to_one", suffixes=("_expected", "_actual"))
    for col in cols:
        a, e = joined[col + "_actual"], joined[col + "_expected"]
        if not (a.eq(e) | (a.isna() & e.isna())).all():
            raise ValueError("Baseline/new fold label/metadata mismatch: " + col)


def baseline_binding(directory, review_path, data, outcome, cohort, years, group, columns, resource_metadata=None):
    """Authenticate completed predictions and exact fold lineage, not models."""
    pin_base()
    m = json.loads((directory / "manifest.json").read_text())
    b48_runner = m.get("kind") == "B48_models"
    runner_sha, runner_test = (B48_SHA, B48_TEST_SHA) if b48_runner else (sha(Path(__file__)), sha(ROOT / "tests/test_prior_phase_models_b53.py"))
    if m.get("kind") not in ("B48_models", "B53_resource_baseline") or m.get("code_sha256") != runner_sha or m.get("policy") != (base.POLICY if b48_runner else POLICY):
        raise ValueError("Completed frozen B48 model artifact required")
    used = ["freeze.json", "validation_predictions.parquet"]
    inventory(directory, m)  # completed baseline numerical lineage, all outputs
    f = json.loads((directory / "freeze.json").read_text())
    if m.get("freeze_sha256") != sha(directory / "freeze.json") or f.get("code_sha256") != runner_sha or f.get("test_code_sha256") != runner_test:
        raise ValueError("Baseline freeze/code/test mismatch")
    if f.get("data_manifest_sha256") != sha(data / "manifest.json") or f.get("model_cohort") != cohort or f.get("outcomes") != [outcome] or not set(years).issubset(f.get("years", [])) or f.get("model_settings") != base.MODEL_SETTINGS:
        raise ValueError("Baseline data/outcome/cohort/year/settings mismatch")
    if group not in f.get("selected_groups", []) or f.get("feature_groups", {}).get(group) != list(columns):
        raise ValueError("Baseline feature group gate mismatch")
    a = f.get("approval", {})
    if not named_independent(a) or a.get("task") != ("B48_PREFIT" if b48_runner else "B53_PREFIT") or a.get("decision") != "PASS_REAL_DATA_CHECKS" or a.get("allow_model_fits") is not True or a.get("data_manifest_sha256" if b48_runner else "base_data_manifest_sha256") != f["data_manifest_sha256"] or a.get("model_code_sha256") != runner_sha or a.get("test_code_sha256") != runner_test or group not in a.get("approved_groups" if b48_runner else "approved_feature_groups", []) or cohort not in a.get("approved_cohorts", []) or outcome not in a.get("approved_outcomes", []) or not set(years).issubset(a.get("approved_years", [])):
        raise ValueError("Baseline independent feature/cohort gate mismatch")
    if resource_metadata and (f.get("resources", {}).get("manifest_sha256") != resource_metadata["manifest_sha256"] or a.get("resource_manifest_sha256") != resource_metadata["manifest_sha256"]):
        raise ValueError("Baseline resource manifest differs")
    review = json.loads(review_path.read_text())
    review_expected = {"task": "BASELINE_NUMERICAL_REVIEW", "decision": "PASS_NUMERICAL_REPLAY", "allow_baseline_reuse": True,
                       "baseline_manifest_sha256": sha(directory / "manifest.json"), "baseline_data_manifest_sha256": sha(data / "manifest.json"),
                       "baseline_runner_code_sha256": runner_sha, "baseline_test_code_sha256": runner_test, "outcome": outcome, "cohort": cohort}
    if not named_independent(review) or review.get("allow_baseline_reuse") is not True or any(review.get(k) != v for k, v in review_expected.items()) or not set(years).issubset(review.get("years", [])) or group not in review.get("approved_feature_groups", []) or not re.fullmatch("[0-9a-f]{64}", str(review.get("evidence_sha256", ""))):
        raise ValueError("Named independent exact baseline numerical reuse review required")
    # A partial worker directory is not promoted just because some saved
    # predictions are readable. Require the expected whole completed run.
    expected_fits = sum(x["support"]["estimable"] for x in f["cohort_folds"].values()) * len(f["selected_groups"]) * len(base.MODELS)
    if m.get("actual_fits") != expected_fits:
        raise ValueError("Incomplete baseline model run")
    for year, binding in f["cohort_folds"].items():
        if binding["support"]["estimable"]:
            for selected_group in f["selected_groups"]:
                for model in base.MODELS:
                    prefix = f"{year}_{outcome}_{model}_{selected_group.replace('+','_')}/"
                    if any(prefix + name not in m["output_sha256"] for name in ("model.joblib", "predictions.parquet", "manifest.json")):
                        raise ValueError("Incomplete baseline cell artifacts")
    predictions = pd.read_parquet(directory / "validation_predictions.parquet")
    selected = predictions.loc[predictions.feature_group.eq(group) & predictions.year.isin(years)].copy()
    if not selected.outcome.eq(outcome).all() or not selected.model.isin(base.MODELS).all():
        raise ValueError("Baseline prediction outcome/model mismatch")
    if not np.isfinite(selected.probability).all() or not selected.probability.between(0, 1).all():
        raise ValueError("Invalid baseline probabilities")
    for year in years:
        parts = base.model_fold_keys(data, year, outcome, cohort)
        binding = base.cohort_fold_binding(parts)
        if f["cohort_folds"].get(str(year)) != binding:
            raise ValueError("Baseline fold support/hash differs from current frozen data")
        if not binding["support"]["estimable"]:
            if len(selected.loc[selected.year.eq(year)]):
                raise ValueError("Baseline has predictions for unsupported fold")
            continue
        for part in ("training", "validation"):
            file = f"{year}_{part}_keys.parquet"
            inventory(directory, m, [file])
            source = parts["train" if part == "training" else "validation"]
            same_keys_labels(pd.read_parquet(directory / file), source.loc[source.label.notna()])
        for model in base.MODELS:
            same_keys_labels(selected.loc[selected.year.eq(year) & selected.model.eq(model)], parts["validation"].loc[parts["validation"].label.notna()])
    return selected, {"path": str(directory.resolve()), "manifest_sha256": sha(directory / "manifest.json"),
                      "freeze_sha256": sha(directory / "freeze.json"), "review_path": str(review_path.resolve()),
                      "review_sha256": sha(review_path), "used_output_sha256": {name: m["output_sha256"][name] for name in used},
                      "baseline_group": group}


def approval_gate(path, base_data, prior_data, baseline_models, baseline_review, outcome, cohort, years, scope, resources=None):
    pin_base()
    v = json.loads(path.read_text())
    expected = {"task": "B53_PREFIT", "decision": "PASS_REAL_DATA_CHECKS", "allow_model_fits": True,
                "model_code_sha256": sha(Path(__file__)), "test_code_sha256": sha(ROOT / "tests/test_prior_phase_models_b53.py"),
                "base_code_sha256": B48_SHA, "base_test_sha256": B48_TEST_SHA,
                "base_data_manifest_sha256": sha(base_data / "manifest.json")}
    if scope == "resource_baseline":
        if any(x is not None for x in (prior_data, baseline_models, baseline_review)):
            raise ValueError("Resource baseline cannot silently use prior data or comparison predictions")
    else:
        if any(x is None for x in (prior_data, baseline_models, baseline_review)):
            raise ValueError("Prior extension requires approved prior data and numerical baseline")
        expected.update({"prior_data_manifest_sha256": sha(prior_data / "manifest.json"),
                         "prior_code_sha256": sha(Path(prior.__file__)), "prior_test_sha256": sha(ROOT / "tests/test_prior_phase_public_b52.py"),
                         "baseline_manifest_sha256": sha(baseline_models / "manifest.json"), "baseline_review_sha256": sha(baseline_review)})
    if not named_independent(v) or v.get("allow_model_fits") is not True or any(v.get(k) != value for k, value in expected.items()):
        raise ValueError("Named independent exact B53/B52/B48/baseline prefit approval required")
    for requested, field, allowed in (([outcome], "approved_outcomes", set(base.OUTCOMES)), ([cohort], "approved_cohorts", set(base.COHORTS)),
                                      (list(years), "approved_years", set(base.YEARS)), ([scope], "approved_scopes", set(SCOPES)),
                                      (list(base.MODELS), "approved_models", set(base.MODELS))):
        approved = v.get(field)
        if not isinstance(approved, list) or len(approved) != len(set(approved)) or not set(approved).issubset(allowed) or not set(requested).issubset(approved):
            raise ValueError("Requested B53 scope outside independent approval")
    if v.get("prior_feature_allowlist") != ([] if scope == "resource_baseline" else list(prior.FEATURES)):
        raise ValueError("Prior feature allowlist not independently frozen")
    requested_groups = list(SCOPES[scope]) if scope == "resource_baseline" else [SCOPES[scope] + "+prior"]
    approved_groups = v.get("approved_feature_groups")
    if not isinstance(approved_groups, list) or len(approved_groups) != len(set(approved_groups)) or not set(requested_groups).issubset(approved_groups) or not set(approved_groups).issubset({"design+sponsor+prior", "design+sponsor+exact_probable+prior", *SCOPES["resource_baseline"]}):
        raise ValueError("Requested feature groups outside independent approval")
    if scope in ("resource_prior", "resource_baseline"):
        if resources is None:
            raise ValueError("Resource comparison requires independent B49 inputs")
        m = json.loads((resources / "manifest.json").read_text())
        if v.get("resource_manifest_sha256") != sha(resources / "manifest.json") or v.get("resource_code_sha256") != m.get("code_sha256") or m.get("code_sha256") != sha(ROOT / "src/phase_by_phase/all_trials_resources_b49.py") or v.get("resource_test_sha256") != sha(ROOT / "tests/test_all_trials_resources_b49.py"):
            raise ValueError("B49 current manifest/code/test gate mismatch")
    elif resources is not None:
        raise ValueError("Core scope cannot silently attach resource features")
    return v


def extra_diagnostics(pred):
    outcome = pred.outcome.iloc[0]
    subsets = {"pure123_common_validation": pred.phase_category.isin(base.PURE_PHASES),
               "phase2": pred.phase_category.eq("PHASE2"), "phase3": pred.phase_category.eq("PHASE3"),
               "phase2_or_3": pred.phase_category.isin(("PHASE2", "PHASE3")),
               "has_prior_candidate_evidence": pred.has_prior_candidate_evidence,
               "no_prior_candidate_evidence": ~pred.has_prior_candidate_evidence}
    return [{"subset": name, "key_sha256": base.key_signature(f),
             "new": base.metrics(f.label, f.probability, outcome), "baseline": base.metrics(f.label, f.baseline_probability, outcome),
             "interpretation": "same_saved_predictions_diagnostic_not_fit_or_posthoc_selector"}
            for name, mask in subsets.items() for f in [pred.loc[mask]]]


def paired_intervals(pred, draws=200):
    groups = sorted(pred.uncertainty_group.unique())
    if len(groups) < 2 or pred.label.nunique() != 2:
        return {"estimable": False, "groups": len(groups)}
    from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
    def values(y, p):
        return {"roc_auc": roc_auc_score(y, p), "ap_positive": average_precision_score(y, p),
                "ap_negative": average_precision_score(1 - y, 1 - p), "brier": brier_score_loss(y, p), "log_loss": log_loss(y, p, labels=[0, 1])}
    rng, samples = np.random.default_rng(42), defaultdict(list)
    positions = {g: np.flatnonzero(pred.uncertainty_group.to_numpy() == g) for g in groups}
    for _ in range(draws):
        idx = np.concatenate([positions[g] for g in rng.choice(groups, len(groups), replace=True)])
        y = pred.label.to_numpy(dtype=int)[idx]
        if len(set(y)) != 2:
            continue
        a, b = values(y, pred.probability.to_numpy()[idx]), values(y, pred.baseline_probability.to_numpy()[idx])
        for key in a:
            samples[key].append(float(a[key] - b[key]))
    return {"estimable": bool(samples), "groups": len(groups), "requested_draws": draws,
            "valid_draws": len(samples.get("roc_auc", [])), "direction": "new_minus_baseline_brier_logloss_lower_is_better",
            "method": POLICY["uncertainty"], "intervals": {k: np.quantile(v, [.025, .975]).tolist() for k, v in samples.items()}}


def report(pred):
    outcome = pred.outcome.iloc[0]
    new, old = base.metrics(pred.label, pred.probability, outcome), base.metrics(pred.label, pred.baseline_probability, outcome)
    return {"metrics": new, "baseline_metrics": old,
            "differences_new_minus_baseline": {k: new[k] - old[k] for k in ("roc_auc", "ap_positive", "ap_negative", "brier", "log_loss") if k in new and k in old},
            "uncertainty": base.sponsor_intervals(pred), "paired_uncertainty": paired_intervals(pred),
            "diagnostics": base.diagnostics(pred), "paired_diagnostics": extra_diagnostics(pred)}


def check_cell(out, cell, freeze_sha, model):
    if cell.resolve().parent != out.resolve() or sha(out / "freeze.json") != freeze_sha:
        raise ValueError("Worker root freeze/cell mismatch")
    f = json.loads((out / "freeze.json").read_text())
    if f.get("code_sha256") != sha(Path(__file__)) or f.get("test_code_sha256") != sha(ROOT / "tests/test_prior_phase_models_b53.py") or f.get("policy") != POLICY:
        raise ValueError("Worker current code/test/policy mismatch")
    plan = f["cells"][cell.name]
    allowed_groups = list(SCOPES[f["scope"]]) if f["scope"] == "resource_baseline" else [SCOPES[f["scope"]] + "+prior"]
    expected_columns = f["feature_groups"][plan["group"]] if f["scope"] == "resource_baseline" else f["feature_columns"]
    if model != plan["model"] or plan["columns"] != expected_columns or plan["group"] not in allowed_groups:
        raise ValueError("Worker frozen feature/model scope mismatch")
    for name, digest in plan["input_sha256"].items():
        if sha(cell / name) != digest:
            raise ValueError("Worker input hash mismatch")
    train, valid = pd.read_parquet(cell / "training_keys.parquet"), pd.read_parquet(cell / "validation_keys.parquet")
    base.check_worker_cohort(f, f["model_cohort"], plan["year"], train, valid)
    return f, plan


def fit_worker(out, cell, freeze_sha, model):
    f, plan = check_cell(out, cell, freeze_sha, model)
    paths = {k: Path(v) if v else None for k, v in f["paths"].items()}
    approval_gate(paths["approval"], paths["base_data"], paths["prior_data"], paths["baseline_models"], paths["baseline_review"],
                  f["outcome"], f["model_cohort"], f["years"], f["scope"], paths["resources"])
    if sha(paths["approval"]) != f["approval_sha256"]:
        raise ValueError("Worker approval changed after freeze")
    from threadpoolctl import threadpool_limits
    import joblib
    train, valid = pd.read_parquet(cell / "training_features.parquet"), pd.read_parquet(cell / "validation_features.parquet")
    columns = plan["columns"]
    if list(train.columns) != columns + ["label"] or list(valid.columns) != columns:
        raise ValueError("Worker feature file allowlist mismatch")
    train_keys, valid_keys = pd.read_parquet(cell / "training_keys.parquet"), pd.read_parquet(cell / "validation_keys.parquet")
    if len(train) != len(train_keys) or len(valid) != len(valid_keys) or not np.array_equal(train.label.to_numpy(), train_keys.label.to_numpy()):
        raise ValueError("Worker feature/key rows or training labels differ")
    classifier = base.make_model(model, columns)  # stable imported canonical_features
    with threadpool_limits(limits=2):
        classifier.fit(train[columns], train.label.astype(int))
        probability = classifier.predict_proba(valid[columns])[:, 1]
    if not np.isfinite(probability).all() or not ((probability >= 0) & (probability <= 1)).all():
        raise ValueError("Invalid extension probabilities")
    joblib.dump(classifier, cell / "model.joblib", compress=COMPRESSION)
    np.save(cell / "probabilities.npy", probability)


def run_worker(out, cell, freeze_sha, model, started):
    command = [sys.executable, "-m", "phase_by_phase.prior_phase_models_b53", "fit-worker", "--out", str(out), "--cell", str(cell),
               "--freeze-sha256", freeze_sha, "--model", model]
    with (cell / "fit.log").open("w") as log:
        process = subprocess.Popen(command, stdout=log, stderr=log)
        try:
            while True:
                remaining = 3600 - (time.monotonic() - started)
                if remaining <= 0:
                    raise TimeoutError("B53 fixed3600second run cap")
                try:
                    status = process.wait(timeout=min(30, remaining))
                except subprocess.TimeoutExpired:
                    base.resource_guard(out, started)
                    continue
                if status:
                    raise RuntimeError("B53 worker failed; preserve " + str(cell / "fit.log"))
                base.resource_guard(out, started)
                break
        except BaseException:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            raise


def model_run(base_data, prior_data, baseline_models, baseline_review, approval, out, outcome, cohort="all", scope="core_prior", years=base.YEARS, resources=None):
    if outcome not in base.OUTCOMES or cohort not in base.COHORTS or scope not in SCOPES or tuple(years) not in ((2016,), base.YEARS):
        raise ValueError("Only fixed B53 outcomes/cohorts/scopes/years allowed")
    if scope == "resource_baseline":
        return resource_baseline_run(base_data, approval, out, outcome, cohort, years, resources, prior_data, baseline_models, baseline_review)
    started = time.monotonic()
    pin_base()
    dm = base.verify(base_data, "B48_data")
    pm = verify_prior(prior_data, base_data)
    decision = approval_gate(approval, base_data, prior_data, baseline_models, baseline_review, outcome, cohort, years, scope, resources)
    rows = pd.read_parquet(base_data / "feature_rows.parquet")
    if len(rows) != 112938:
        raise ValueError("B53 full cleaned cohort mismatch")
    p = pd.read_parquet(prior_data / "feature_rows.parquet")
    check_numeric_prior(p)
    rows = exact_join(rows, p, prior.FEATURES)
    identity = pd.read_parquet(base_data / "identity_history_audit.parquet", columns=base.KEYS + ["sponsor_key"])
    rows = exact_join(rows, identity, ["sponsor_key"])
    groups, resource_metadata = dict(base.GROUPS), None
    if scope == "resource_prior":
        rows, groups, resource_metadata = base.resource_join(rows, resources)
    group = SCOPES[scope]
    columns = list(groups[group]) + list(prior.FEATURES)
    predictions, baseline_metadata = baseline_binding(baseline_models, baseline_review, base_data, outcome, cohort, years, group, groups[group], resource_metadata)
    selected_rows = base.select_cohort(rows, cohort)
    if len(selected_rows) != (112938 if cohort == "all" else 68623):
        raise ValueError("B53 selected model cohort count mismatch")
    if out.resolve().parent != PROCESSED.resolve() or not out.name.startswith("b53_"):
        raise ValueError("Require fresh data/processed/b53_* output")
    out.mkdir(exist_ok=False)
    base.resource_guard(out, started)
    f = {"policy": POLICY, "code_sha256": sha(Path(__file__)), "test_code_sha256": sha(ROOT / "tests/test_prior_phase_models_b53.py"),
         "approval_sha256": sha(approval), "approval": decision, "base_data_manifest_sha256": sha(base_data / "manifest.json"),
         "prior_data_manifest_sha256": sha(prior_data / "manifest.json"), "base_outputs": dm["output_sha256"], "prior_outputs": pm["output_sha256"],
         "baseline": baseline_metadata, "resources": resource_metadata, "outcome": outcome, "scope": scope, "model_cohort": cohort,
         "model_settings": base.MODEL_SETTINGS,
         "years": list(years), "model_cohort_keys": len(selected_rows), "model_cohort_key_sha256": base.key_signature(selected_rows),
         "feature_columns": columns, "feature_group": group + "+prior", "cohort_folds": {}, "cells": {},
         "paths": {k: str(v.resolve()) if v is not None else None for k, v in {
             "base_data": base_data, "prior_data": prior_data, "baseline_models": baseline_models, "baseline_review": baseline_review,
             "approval": approval, "resources": resources}.items()}}
    reports = []
    for year in years:
        parts = base.model_fold_keys(base_data, year, outcome, cohort)
        binding = base.cohort_fold_binding(parts)
        f["cohort_folds"][str(year)] = binding
        if not binding["support"]["estimable"]:
            reports.append({"year": year, "outcome": outcome, "decision": "not_estimable_support", "support": binding["support"]})
            continue
        blocks = {}
        for part, keys in parts.items():
            keys = keys.loc[keys.label.notna()].copy()
            meta = set(keys.columns) - set(base.KEYS)
            block = rows.drop(columns=[c for c in meta if c in rows.columns])
            joined = keys.merge(block, on=base.KEYS, how="left", validate="one_to_one", indicator=True)
            if not joined._merge.eq("both").all():
                raise ValueError("Model cohort feature join lost target")
            joined = joined.drop(columns="_merge")
            joined["uncertainty_group"] = joined.sponsor_key.where(joined.sponsor_key.notna(), "missing_nct:" + joined.nct_id)
            joined["has_prior_candidate_evidence"] = joined.b52_p1_eligible_trials.fillna(0).gt(0) | joined.b52_p2_eligible_trials.fillna(0).gt(0)
            blocks[part] = joined
        tr, va = blocks["train"], blocks["validation"]
        for model in base.MODELS:
            base.resource_guard(out, started)
            old = predictions.loc[predictions.year.eq(year) & predictions.model.eq(model)]
            same_keys_labels(old, va)
            old = va[base.KEYS].merge(old[base.KEYS + ["probability"]], on=base.KEYS, validate="one_to_one")
            cell = out / f"{year}_{model}_{scope}_prior"
            cell.mkdir()
            tr[columns + ["label"]].to_parquet(cell / "training_features.parquet", index=False)
            va[columns].to_parquet(cell / "validation_features.parquet", index=False)
            tr[AUDIT + ["has_prior_candidate_evidence"]].to_parquet(cell / "training_keys.parquet", index=False)
            va[AUDIT + ["has_prior_candidate_evidence"]].to_parquet(cell / "validation_keys.parquet", index=False)
            old.rename(columns={"probability": "baseline_probability"}).to_parquet(cell / "baseline_predictions.parquet", index=False)
            f["cells"][cell.name] = {"year": year, "model": model, "group": group + "+prior", "columns": columns,
                "input_sha256": {p.name: sha(p) for p in sorted(cell.iterdir())}}
    dump(out / "freeze.json", f)  # all cell inputs/groups/keys frozen BEFORE first fit
    freeze_sha = sha(out / "freeze.json")
    all_predictions = []
    for name, plan in f["cells"].items():
        cell = out / name
        base.resource_guard(out, started)
        run_worker(out, cell, freeze_sha, plan["model"], started)
        valid = pd.read_parquet(cell / "validation_keys.parquet")
        pred = valid.assign(probability=np.load(cell / "probabilities.npy", allow_pickle=False), outcome=outcome, year=plan["year"],
                            model=plan["model"], feature_group=plan["group"], model_cohort=cohort)
        pred = pred.merge(pd.read_parquet(cell / "baseline_predictions.parquet"), on=base.KEYS, validate="one_to_one")
        pred.to_parquet(cell / "predictions.parquet", index=False)
        result = {"year": plan["year"], "model": plan["model"], "feature_group": plan["group"], "outcome": outcome,
                  "cohort": cohort, "support": f["cohort_folds"][str(plan["year"])]["support"], **report(pred)}
        dump(cell / "report.json", result)
        dump(cell / "manifest.json", {"freeze_sha256": freeze_sha, "output_sha256": {p.name: sha(p) for p in sorted(cell.iterdir())}})
        reports.append(result)
        all_predictions.append(pred)
        dump(out / "reports.json", reports)
        print(json.dumps({"year": plan["year"], "model": plan["model"], "n": len(pred), "scope": scope, "cohort": cohort,
                          "auc": result["metrics"].get("roc_auc"), "baseline_auc": result["baseline_metrics"].get("roc_auc")}), flush=True)
    aggregate = []
    if all_predictions:
        combined = pd.concat(all_predictions, ignore_index=True)
        combined.to_parquet(out / "paired_validation_predictions.parquet", index=False)
        for model, pred in combined.groupby("model"):
            aggregate.append({"model": model, "feature_group": group + "+prior", "outcome": outcome, "cohort": cohort,
                              "fold_years": sorted(pred.year.unique().tolist()), **report(pred)})
    dump(out / "reports.json", reports)
    dump(out / "aggregate_metrics.json", aggregate)
    result = {"kind": "B53_models", "policy": POLICY, "code_sha256": sha(Path(__file__)), "freeze_sha256": freeze_sha,
              "actual_fits": len(f["cells"]), "cohort": cohort, "outcome": outcome, "scope": scope, "seconds": time.monotonic() - started,
              "output_sha256": {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob("*")) if p.is_file()}}
    dump(out / "manifest.json", result)
    return result


def resource_baseline_run(base_data, approval, out, outcome, cohort, years, resources, prior_data=None, baseline_models=None, baseline_review=None):
    """Existing two resource groups, fixed science, new xz storage only."""
    started = time.monotonic()
    pin_base()
    dm = base.verify(base_data, "B48_data")
    decision = approval_gate(approval, base_data, prior_data, baseline_models, baseline_review, outcome, cohort, years, "resource_baseline", resources)
    rows = pd.read_parquet(base_data / "feature_rows.parquet")
    if len(rows) != 112938:
        raise ValueError("Full resource baseline cohort mismatch")
    identities = pd.read_parquet(base_data / "identity_history_audit.parquet", columns=base.KEYS + ["sponsor_key"])
    rows = exact_join(rows, identities, ["sponsor_key"])
    rows, groups, metadata = base.resource_join(rows, resources)
    selected_groups = SCOPES["resource_baseline"]
    selected = base.select_cohort(rows, cohort)
    if len(selected) != (112938 if cohort == "all" else 68623):
        raise ValueError("Resource baseline model cohort mismatch")
    if out.resolve().parent != PROCESSED.resolve() or not out.name.startswith("b53_"):
        raise ValueError("Require fresh data/processed/b53_* output")
    out.mkdir(exist_ok=False)
    base.resource_guard(out, started)
    f = {"policy": POLICY, "code_sha256": sha(Path(__file__)), "test_code_sha256": sha(ROOT / "tests/test_prior_phase_models_b53.py"),
         "approval_sha256": sha(approval), "approval": decision, "data_manifest_sha256": sha(base_data / "manifest.json"),
         "base_data_manifest_sha256": sha(base_data / "manifest.json"), "base_outputs": dm["output_sha256"],
         "resources": metadata, "outcome": outcome, "outcomes": [outcome], "scope": "resource_baseline", "model_cohort": cohort,
         "years": list(years), "model_settings": base.MODEL_SETTINGS, "model_cohort_keys": len(selected),
         "model_cohort_key_sha256": base.key_signature(selected), "selected_groups": selected_groups,
         "feature_groups": {g: list(groups[g]) for g in selected_groups}, "cohort_folds": {}, "cells": {},
         "paths": {"base_data": str(base_data.resolve()), "resources": str(resources.resolve()), "approval": str(approval.resolve()),
                   "prior_data": None, "baseline_models": None, "baseline_review": None}}
    reports = []
    for year in years:
        parts = base.model_fold_keys(base_data, year, outcome, cohort)
        f["cohort_folds"][str(year)] = base.cohort_fold_binding(parts)
        support = f["cohort_folds"][str(year)]["support"]
        if not support["estimable"]:
            reports.append({"year": year, "outcome": outcome, "decision": "not_estimable_support", "support": support})
            continue
        blocks = {}
        for part, keys in parts.items():
            keys = keys.loc[keys.label.notna()].copy()
            meta = set(keys.columns) - set(base.KEYS)
            block = rows.drop(columns=[c for c in meta if c in rows.columns])
            joined = keys.merge(block, on=base.KEYS, how="left", validate="one_to_one", indicator=True)
            if not joined._merge.eq("both").all():
                raise ValueError("Resource baseline lost exact fold key")
            joined = joined.drop(columns="_merge")
            joined["uncertainty_group"] = joined.sponsor_key.where(joined.sponsor_key.notna(), "missing_nct:" + joined.nct_id)
            blocks[part] = joined
        tr, va = blocks["train"], blocks["validation"]
        tr[AUDIT].to_parquet(out / f"{year}_training_keys.parquet", index=False)
        va[AUDIT].to_parquet(out / f"{year}_validation_keys.parquet", index=False)
        for group in selected_groups:
            columns = list(groups[group])
            for model in base.MODELS:
                base.resource_guard(out, started)
                cell = out / f"{year}_{outcome}_{model}_{group.replace('+','_')}"
                cell.mkdir()
                tr[columns + ["label"]].to_parquet(cell / "training_features.parquet", index=False)
                va[columns].to_parquet(cell / "validation_features.parquet", index=False)
                tr[AUDIT].to_parquet(cell / "training_keys.parquet", index=False)
                va[AUDIT].to_parquet(cell / "validation_keys.parquet", index=False)
                f["cells"][cell.name] = {"year": year, "model": model, "group": group, "columns": columns,
                    "input_sha256": {p.name: sha(p) for p in sorted(cell.iterdir())}}
    dump(out / "freeze.json", f)
    freeze_sha = sha(out / "freeze.json")
    saved = []
    for name, plan in f["cells"].items():
        cell = out / name
        base.resource_guard(out, started)
        run_worker(out, cell, freeze_sha, plan["model"], started)
        pred = pd.read_parquet(cell / "validation_keys.parquet").assign(
            probability=np.load(cell / "probabilities.npy", allow_pickle=False), year=plan["year"], model=plan["model"],
            outcome=outcome, feature_group=plan["group"], model_cohort=cohort)
        pred.to_parquet(cell / "predictions.parquet", index=False)
        result = {"year": plan["year"], "outcome": outcome, "model": plan["model"], "feature_group": plan["group"],
                  "support": f["cohort_folds"][str(plan["year"])]["support"], "metrics": base.metrics(pred.label, pred.probability, outcome),
                  "uncertainty": base.sponsor_intervals(pred), "diagnostics": base.diagnostics(pred)}
        dump(cell / "report.json", result)
        dump(cell / "manifest.json", {"freeze_sha256": freeze_sha, "output_sha256": {p.name: sha(p) for p in sorted(cell.iterdir())}})
        reports.append(result)
        saved.append(pred)
        dump(out / "reports.json", reports)
        print(json.dumps({"year": plan["year"], "model": plan["model"], "group": plan["group"], "n": len(pred), "auc": result["metrics"].get("roc_auc")}), flush=True)
    aggregate = []
    if saved:
        predictions = pd.concat(saved, ignore_index=True)
        predictions.to_parquet(out / "validation_predictions.parquet", index=False)
        for (model, group), p in predictions.groupby(["model", "feature_group"]):
            aggregate.append({"model": model, "feature_group": group, "outcome": outcome, "cohort": cohort,
                              "fold_years": sorted(p.year.unique().tolist()), "metrics": base.metrics(p.label, p.probability, outcome),
                              "uncertainty": base.sponsor_intervals(p), "diagnostics": base.diagnostics(p)})
    dump(out / "reports.json", reports)
    dump(out / "aggregate_metrics.json", aggregate)
    result = {"kind": "B53_resource_baseline", "policy": POLICY, "code_sha256": sha(Path(__file__)), "freeze_sha256": freeze_sha,
              "actual_fits": len(f["cells"]), "cohort": cohort, "outcome": outcome, "scope": "resource_baseline", "seconds": time.monotonic() - started,
              "output_sha256": {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob("*")) if p.is_file()}}
    dump(out / "manifest.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    models = sub.add_parser("models")
    for name in ("base-data", "approval", "out"):
        models.add_argument("--" + name, type=Path, required=True)
    for name in ("prior-data", "baseline-models", "baseline-review"):
        models.add_argument("--" + name, type=Path)
    models.add_argument("--outcome", choices=base.OUTCOMES, required=True)
    models.add_argument("--cohort", choices=base.COHORTS, default="all")
    models.add_argument("--scope", choices=SCOPES, default="core_prior")
    models.add_argument("--resources", type=Path)
    models.add_argument("--pilot-year", action="store_true")
    worker = sub.add_parser("fit-worker")
    worker.add_argument("--out", type=Path, required=True)
    worker.add_argument("--cell", type=Path, required=True)
    worker.add_argument("--freeze-sha256", required=True)
    worker.add_argument("--model", choices=base.MODELS, required=True)
    args = parser.parse_args()
    if args.stage == "fit-worker":
        fit_worker(args.out, args.cell, args.freeze_sha256, args.model)
    else:
        result = model_run(args.base_data, args.prior_data, args.baseline_models, args.baseline_review, args.approval, args.out,
                           args.outcome, args.cohort, args.scope, (2016,) if args.pilot_year else base.YEARS, args.resources)
        print(json.dumps({k: result[k] for k in ("kind", "actual_fits", "cohort", "outcome", "scope", "seconds")}))


if __name__ == "__main__":
    main()
