"""Recover one frozen B53 execution into a fresh directory.

No source/feature reconstruction or changed scientific settings. Preserve the
original partial; authenticate completed cells and reuse their exact bytes.
The original wall-clock deadline includes review, queueing and recovery time.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import time

import numpy as np
import pandas as pd

from phase_by_phase import prior_phase_models_b53 as p

b = p.base
B53_SHA = "f7a776f669ae8c69c8df0df883a4673af895b03db207391ca663eb541ea82c5f"
B53_TEST_SHA = "36592291312240d0e51c5748b070b596ea60ca641b9609f5d6f04b4fe9dcc452"
INPUTS = {"training_features.parquet", "validation_features.parquet", "training_keys.parquet", "validation_keys.parquet"}
COMPLETE = INPUTS | {"model.joblib", "probabilities.npy", "predictions.parquet", "report.json", "fit.log"}


def inputs(scope):
    return INPUTS if scope == "resource_baseline" else INPUTS | {"baseline_predictions.parquet"}


def groups(scope):
    return p.SCOPES[scope] if scope == "resource_baseline" else [p.SCOPES[scope] + "+prior"]


def inventory(directory):
    result = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError("Recovery rejects symlinks")
        if path.is_file():
            result[str(path.relative_to(directory))] = b.sha(path)
    return result


def inventory_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def deadline_guard(deadline):
    if time.time() >= deadline:
        raise TimeoutError("Original cumulative3600second deadline exhausted")


def verify_cell(original, name, freeze_sha, files, scope="resource_baseline"):
    cell = original / name
    manifest = json.loads((cell / "manifest.json").read_text())
    actual = {k[len(name) + 1:]: v for k, v in files.items() if k.startswith(name + "/")}
    actual.pop("manifest.json", None)
    if manifest.get("freeze_sha256") != freeze_sha or manifest.get("output_sha256") != actual or set(actual) != COMPLETE | inputs(scope):
        raise ValueError("Completed cell inventory/freeze mismatch")
    return manifest


def verify_checkpoint(original, recovery_approval, out):
    p.pin_base()
    if b.sha(Path(p.__file__)) != B53_SHA or b.sha(b.ROOT / "tests/test_prior_phase_models_b53.py") != B53_TEST_SHA:
        raise ValueError("Frozen B53 source/test changed")
    for path in (original, out):
        if path.is_symlink() or path.resolve().parent != b.PROCESSED.resolve() or not path.name.startswith("b53_"):
            raise ValueError("Only exact local B53 output directories allowed")
    if out.exists() or not original.is_dir() or (original / "manifest.json").exists():
        raise ValueError("Require unfinished original and unused fresh recovery output")
    freeze_sha = b.sha(original / "freeze.json")
    f = json.loads((original / "freeze.json").read_text())
    scope = f.get("scope")
    if (f.get("code_sha256") != B53_SHA or f.get("test_code_sha256") != B53_TEST_SHA or f.get("policy") != p.POLICY
            or scope not in p.SCOPES or f.get("years") != list(b.YEARS) or f.get("model_settings") != b.MODEL_SETTINGS
            or f.get("outcome") not in b.OUTCOMES
            or f.get("model_cohort") not in b.COHORTS):
        raise ValueError("Unchanged full B53 freeze required")
    if scope == "resource_baseline":
        if f.get("selected_groups") != groups(scope) or f.get("outcomes") != [f["outcome"]]:
            raise ValueError("Resource-baseline scope mismatch")
        expected = {f"{year}_{f['outcome']}_{model}_{group.replace('+', '_')}" for year in b.YEARS
                    for model in b.MODELS for group in groups(scope)}
    else:
        if f.get("feature_group") != groups(scope)[0] or not isinstance(f.get("feature_columns"), list):
            raise ValueError("Prior scope/group mismatch")
        expected = {f"{year}_{model}_{scope}_prior" for year in b.YEARS for model in b.MODELS}
    if set(f.get("cells", {})) != expected:
        raise ValueError("Full frozen cell plan mismatch")
    before = inventory(original)
    complete = sorted(name for name in f["cells"] if (original / name / "manifest.json").exists())
    gate = json.loads(recovery_approval.read_text())
    fields = {"task": "B53_EXECUTION_RESUME", "decision": "PASS_EXECUTION_RECOVERY", "allow_resume": True,
              "resume_code_sha256": b.sha(Path(__file__)), "resume_test_sha256": b.sha(b.ROOT / "tests/test_resume_b53_execution.py"),
              "model_code_sha256": B53_SHA, "model_test_sha256": B53_TEST_SHA,
              "original_directory": str(original.resolve()), "recovery_directory": str(out.resolve()),
              "freeze_sha256": freeze_sha, "partial_inventory_sha256": inventory_sha(before),
              "completed_cell_names": complete, "completed_cells": len(complete),
              "original_approval_sha256": f["approval_sha256"],
              "data_manifest_sha256": f.get("data_manifest_sha256", f.get("base_data_manifest_sha256"))}
    if scope != "resource_baseline":
        fields.update({"prior_data_manifest_sha256": f["prior_data_manifest_sha256"],
                       "baseline_manifest_sha256": f["baseline"]["manifest_sha256"],
                       "baseline_review_sha256": f["baseline"]["review_sha256"]})
    identity = dict(gate, evaluator=str(gate.get("evaluator", "")))
    author_parts = re.split(r"[\\/.:\s]+", identity["evaluator"].casefold())
    if not p.named_independent(identity) or "resume_b53_execution" in author_parts or any(gate.get(k) != v for k, v in fields.items()):
        raise ValueError("Named independent exact execution-recovery approval required")
    start = gate.get("original_started_at")
    if isinstance(start, bool) or not isinstance(start, (int, float)) or not math.isfinite(start) or start <= 0 or start > time.time():
        raise ValueError("Original cumulative wall clock required")
    if type(gate.get("original_attempt_id")) is not int or gate["original_attempt_id"] <= 0:
        raise ValueError("Original supervisor attempt required")
    original_exit = gate.get("original_exit_code")
    if original_exit is not None and (type(original_exit) is not int or original_exit == 0):
        raise ValueError("Original exit must be an observed failure or unknown, not invented success")
    deadline = start + 3600
    if gate.get("original_deadline") != deadline:
        raise ValueError("Cannot reset/extend original deadline")
    deadline_guard(deadline)
    paths = {k: Path(v) if v is not None else None for k, v in f["paths"].items()}
    decision = p.approval_gate(paths["approval"], paths["base_data"], paths["prior_data"], paths["baseline_models"], paths["baseline_review"],
                               f["outcome"], f["model_cohort"], f["years"], f["scope"], paths["resources"])
    if decision != f["approval"] or b.sha(paths["approval"]) != f["approval_sha256"] or b.sha(paths["base_data"] / "manifest.json") != fields["data_manifest_sha256"]:
        raise ValueError("Original scientific approval/data changed")
    if scope != "resource_baseline":
        baseline = f["baseline"]
        if (b.sha(paths["prior_data"] / "manifest.json") != f["prior_data_manifest_sha256"]
                or baseline["path"] != str(paths["baseline_models"].resolve())
                or baseline["review_path"] != str(paths["baseline_review"].resolve())
                or baseline["baseline_group"] != p.SCOPES[scope]
                or b.sha(paths["baseline_models"] / "manifest.json") != baseline["manifest_sha256"]
                or b.sha(paths["baseline_review"]) != baseline["review_sha256"]
                or b.sha(paths["baseline_models"] / "freeze.json") != baseline["freeze_sha256"]
                or set(baseline["used_output_sha256"]) != {"freeze.json", "validation_predictions.parquet"}):
            raise ValueError("Frozen prior/baseline lineage changed")
        for name, digest in baseline["used_output_sha256"].items():
            if b.sha(paths["baseline_models"] / name) != digest:
                raise ValueError("Frozen baseline prediction input changed")
    # Authenticate every frozen cell input before any output copying or worker.
    for name, plan in f["cells"].items():
        if set(plan["input_sha256"]) != inputs(scope):
            raise ValueError("Frozen input file allowlist mismatch")
        p.check_cell(original, original / name, freeze_sha, plan["model"])
        if name in complete:
            verify_cell(original, name, freeze_sha, before, scope)
            completed_result(original / name, plan, f)
    deadline_guard(deadline)
    return f, gate, before, complete, freeze_sha, deadline


def validated_prediction(cell, plan, f):
    keys = pd.read_parquet(cell / "validation_keys.parquet")
    probability = np.load(cell / "probabilities.npy", allow_pickle=False)
    if probability.shape != (len(keys),) or not np.isfinite(probability).all() or not ((probability >= 0) & (probability <= 1)).all():
        raise ValueError("Invalid checkpoint probabilities")
    if f["scope"] == "resource_baseline":
        return keys.assign(probability=probability, year=plan["year"], model=plan["model"], outcome=f["outcome"],
                           feature_group=plan["group"], model_cohort=f["model_cohort"])
    pred = keys.assign(probability=probability, outcome=f["outcome"], year=plan["year"], model=plan["model"],
                       feature_group=plan["group"], model_cohort=f["model_cohort"])
    baseline = pd.read_parquet(cell / "baseline_predictions.parquet")
    if list(baseline.columns) != list(b.KEYS) + ["baseline_probability"]:
        raise ValueError("Frozen baseline prediction columns mismatch")
    if len(baseline) != len(keys) or not np.isfinite(baseline.baseline_probability).all() or not baseline.baseline_probability.between(0, 1).all():
        raise ValueError("Invalid frozen baseline probabilities")
    pred = pred.merge(baseline, on=b.KEYS, how="left", validate="one_to_one", indicator=True)
    if not pred._merge.eq("both").all():
        raise ValueError("Frozen baseline keys differ")
    return pred.drop(columns="_merge")


def cell_report(pred, plan, f):
    if f["scope"] != "resource_baseline":
        return {"year": plan["year"], "model": plan["model"], "feature_group": plan["group"], "outcome": f["outcome"],
                "cohort": f["model_cohort"], "support": f["cohort_folds"][str(plan["year"])]["support"], **p.report(pred)}
    return {"year": plan["year"], "outcome": f["outcome"], "model": plan["model"], "feature_group": plan["group"],
            "support": f["cohort_folds"][str(plan["year"])]["support"], "metrics": b.metrics(pred.label, pred.probability, f["outcome"]),
            "uncertainty": b.sponsor_intervals(pred), "diagnostics": b.diagnostics(pred)}


def completed_result(cell, plan, f):
    pred = validated_prediction(cell, plan, f)
    pd.testing.assert_frame_equal(pd.read_parquet(cell / "predictions.parquet"), pred)
    result = json.loads((cell / "report.json").read_text())
    expected = {"year": plan["year"], "outcome": f["outcome"], "model": plan["model"], "feature_group": plan["group"],
                "support": f["cohort_folds"][str(plan["year"])]["support"], "metrics": b.metrics(pred.label, pred.probability, f["outcome"])}
    if f["scope"] != "resource_baseline":
        expected.update({"cohort": f["model_cohort"], "baseline_metrics": b.metrics(pred.label, pred.baseline_probability, f["outcome"])})
    if any(result.get(k) != v for k, v in expected.items()):
        raise ValueError("Completed report disagrees with frozen predictions")
    return pred, result


def resume(original, recovery_approval, out):
    entry_wall, entry_mono = time.time(), time.monotonic()
    f, gate, before, complete, freeze_sha, deadline = verify_checkpoint(original, recovery_approval, out)
    started = entry_mono - (entry_wall - gate["original_started_at"])
    out.mkdir(exist_ok=False)
    b.resource_guard(out, started)  # Fresh live reserve/disk read, never cached.
    shutil.copy2(original / "freeze.json", out / "freeze.json")
    # Copies, not hardlinks: writing recovery cannot mutate the original bytes.
    for name, plan in f["cells"].items():
        deadline_guard(deadline)
        if name in complete:
            shutil.copytree(original / name, out / name)
        else:
            (out / name).mkdir()
            for filename in sorted(inputs(f["scope"])):
                shutil.copy2(original / name / filename, out / name / filename)
        p.check_cell(out, out / name, freeze_sha, plan["model"])
    for year in f["years"] if f["scope"] == "resource_baseline" else []:
        for part in ("training", "validation"):
            name = f"{year}_{part}_keys.parquet"
            if name not in before:
                raise ValueError("Frozen root fold keys missing")
            shutil.copy2(original / name, out / name)
    reports, saved, reused, fitted = [], [], [], []
    for name, plan in f["cells"].items():
        deadline_guard(deadline)
        b.resource_guard(out, started)
        cell = out / name
        if name in complete:
            verify_cell(out, name, freeze_sha, {name + "/" + k: v for k, v in inventory(cell).items()}, f["scope"])
            pred, result = completed_result(cell, plan, f)
            reused.append(name)
        else:
            p.run_worker(out, cell, freeze_sha, plan["model"], started)
            deadline_guard(deadline)
            pred = validated_prediction(cell, plan, f)
            pred.to_parquet(cell / "predictions.parquet", index=False)
            result = cell_report(pred, plan, f)
            b.dump(cell / "report.json", result)
            b.dump(cell / "manifest.json", {"freeze_sha256": freeze_sha,
                   "output_sha256": {path.name: b.sha(path) for path in sorted(cell.iterdir())}})
            fitted.append(name)
        reports.append(result)
        saved.append(pred)
        b.dump(out / "reports.json", reports)
        print(json.dumps({"reused_complete_fits": len(reused), "new_fits": len(fitted), "cell": name}), flush=True)
    combined = pd.concat(saved, ignore_index=True)
    if f["scope"] == "resource_baseline":
        combined.to_parquet(out / "validation_predictions.parquet", index=False)
        aggregate = [{"model": model, "feature_group": group, "outcome": f["outcome"], "cohort": f["model_cohort"],
                      "fold_years": sorted(pred.year.unique().tolist()), "metrics": b.metrics(pred.label, pred.probability, f["outcome"]),
                      "uncertainty": b.sponsor_intervals(pred), "diagnostics": b.diagnostics(pred)}
                     for (model, group), pred in combined.groupby(["model", "feature_group"])]
    else:
        combined.to_parquet(out / "paired_validation_predictions.parquet", index=False)
        aggregate = [{"model": model, "feature_group": f["feature_group"], "outcome": f["outcome"], "cohort": f["model_cohort"],
                      "fold_years": sorted(pred.year.unique().tolist()), **p.report(pred)} for model, pred in combined.groupby("model")]
    b.dump(out / "aggregate_metrics.json", aggregate)
    deadline_guard(deadline)
    if inventory(original) != before or b.sha(out / "freeze.json") != freeze_sha:
        raise ValueError("Original partial/freeze changed during recovery")
    deadline_guard(deadline)
    elapsed = time.monotonic() - started
    recovery = {"resume_code_sha256": b.sha(Path(__file__)), "resume_test_sha256": b.sha(b.ROOT / "tests/test_resume_b53_execution.py"),
                "approval_sha256": b.sha(recovery_approval), "original_directory": str(original.resolve()),
                "original_inventory_sha256": inventory_sha(before), "original_started_at": gate["original_started_at"],
                "original_attempt_id": gate["original_attempt_id"], "original_exit_code": gate.get("original_exit_code"), "original_deadline": deadline,
                "recovery_started_at": entry_wall, "elapsed_before_recovery": entry_wall - gate["original_started_at"],
                "recovery_seconds": time.monotonic() - entry_mono, "cumulative_seconds": elapsed,
                "preserved_completed_cells": reused, "new_fitted_cells": fitted,
                "reused_complete_fits": len(reused), "new_fits": len(fitted), "model_code_sha256": B53_SHA}
    b.dump(out / "execution_recovery.json", recovery)
    result = {"kind": "B53_resource_baseline" if f["scope"] == "resource_baseline" else "B53_models", "policy": p.POLICY, "code_sha256": B53_SHA, "freeze_sha256": freeze_sha,
              "actual_fits": len(f["cells"]), "reused_complete_fits": len(reused), "new_fits": len(fitted),
              "cohort": f["model_cohort"], "outcome": f["outcome"], "scope": f["scope"], "seconds": elapsed,
              "recovery_code_sha256": recovery["resume_code_sha256"], "original_exit_code": gate.get("original_exit_code"),
              "output_sha256": inventory(out)}
    # Final model hashing can itself consume time: never publish a late success.
    deadline_guard(deadline)
    result["seconds"] = time.monotonic() - started
    b.dump(out / "manifest.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "recovery-approval", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(resume(args.original, args.recovery_approval, args.out), sort_keys=True))


if __name__ == "__main__":
    main()
