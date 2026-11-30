"""Resume an independently approved B48 core checkpoint; never refit complete cells.

The original B48 source, freeze, gates and finished cells stay unchanged.
An interrupted cell is moved to a separate recoverable archive before rerun.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import time

import numpy as np
import pandas as pd

from phase_by_phase import all_trials_b48 as b

B48_SHA = "eecb31cbb562af7079e60b305019220fb605416a8da068cd801c67a6ef4b3ab9"


def inventory(directory):
    return {str(p.relative_to(directory)): b.sha(p) for p in sorted(directory.rglob("*")) if p.is_file()}


def inventory_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def verify_cell(cell, freeze_sha):
    m = json.loads((cell / "manifest.json").read_text())
    if m.get("freeze_sha256") != freeze_sha:
        raise ValueError("Completed cell has different freeze")
    actual = inventory(cell)
    actual.pop("manifest.json")
    if actual != m.get("output_sha256"):
        raise ValueError("Completed cell inventory mismatch")
    if not {"model.joblib", "probabilities.npy", "predictions.parquet", "report.json"}.issubset(actual):
        raise ValueError("Incomplete declared model cell")
    return m


def resume_gate(path, out, data, original_approval):
    value = json.loads(path.read_text())
    expected = {
        "task": "B48_EXECUTION_RESUME", "decision": "PASS_EXECUTION_RECOVERY",
        "allow_resume": True, "resume_code_sha256": b.sha(Path(__file__)),
        "resume_test_sha256": b.sha(b.ROOT / "tests/test_resume_b48_checkpoint.py"),
        "base_code_sha256": B48_SHA, "data_manifest_sha256": b.sha(data / "manifest.json"),
        "original_approval_sha256": b.sha(original_approval),
        "freeze_sha256": b.sha(out / "freeze.json"),
        "partial_inventory_sha256": inventory_sha(inventory(out)),
    }
    if not b.named_independent(value) or any(value.get(k) != v for k, v in expected.items()):
        raise ValueError("Independent exact checkpoint recovery approval required")
    elapsed = value.get("elapsed_seconds_before_resume")
    if isinstance(elapsed, bool) or not isinstance(elapsed, (int, float)) or not 0 <= elapsed < 3600:
        raise ValueError("Cumulative task clock required")
    return value


def preserve_partial(cell, archive):
    if cell.exists():
        if (cell / "manifest.json").exists():
            raise ValueError("Never move a completed cell")
        if (archive / cell.name).exists():
            raise ValueError("Partial archive already exists")
        shutil.move(str(cell), str(archive / cell.name))


def same_or_write(frame, path):
    if path.exists():
        pd.testing.assert_frame_equal(pd.read_parquet(path), frame, check_dtype=False)
    else:
        frame.to_parquet(path, index=False)


def resume(data, approval, recovery_approval, out, archive):
    if b.sha(Path(b.__file__)) != B48_SHA:
        raise ValueError("Frozen B48 changed")
    if out.resolve().parent != b.PROCESSED.resolve() or not out.name.startswith("b48_") or (out / "manifest.json").exists():
        raise ValueError("Only an unfinished local B48 run can resume")
    if archive.resolve().parent != b.PROCESSED.resolve() or not archive.name.startswith("b48_"):
        raise ValueError("Require a separate local recoverable archive")
    gate = resume_gate(recovery_approval, out, data, approval)
    dm = b.verify(data, "B48_data")
    freeze = json.loads((out / "freeze.json").read_text())
    freeze_sha = b.sha(out / "freeze.json")
    if freeze.get("code_sha256") != B48_SHA or freeze.get("scope") != "core" or freeze.get("resources") is not None:
        raise ValueError("Recovery supports the unchanged core freeze only")
    if freeze.get("data_manifest_sha256") != b.sha(data / "manifest.json") or freeze.get("approval_sha256") != b.sha(approval):
        raise ValueError("Original data/approval changed")
    cohort, outcome = freeze["model_cohort"], freeze["outcomes"][0]
    if freeze["selected_groups"] != list(b.GROUPS) or freeze["years"] != list(b.YEARS) or freeze["model_settings"] != b.MODEL_SETTINGS:
        raise ValueError("Unexpected scientific scope")
    b.approval_gate(approval, data, freeze["selected_groups"], [outcome], b.YEARS, None, cohort)
    before = inventory(out)
    archive.mkdir(exist_ok=False)
    b.dump(archive / "original_inventory.json", before)
    b.dump(archive / "recovery_approval.json", gate)
    for name in ("reports.json", "coverage.json", "usage.jsonl"):
        if (out / name).exists():
            shutil.copy2(out / name, archive / name)
    started = time.monotonic() - gate["elapsed_seconds_before_resume"]
    b.resource_guard(out, started)
    rows = pd.read_parquet(data / "feature_rows.parquet")
    identities = pd.read_parquet(data / "identity_history_audit.parquet", columns=b.KEYS + ["sponsor_key"])
    rows = rows.merge(identities, on=b.KEYS, how="left", validate="one_to_one")
    cohort_rows = b.select_cohort(rows, cohort)
    if b.key_signature(cohort_rows) != freeze["model_cohort_key_sha256"]:
        raise ValueError("Frozen cohort changed")
    reports, predictions, coverage, reused, fitted = [], [], [], [], []
    audit = b.KEYS + ["phase_category", "study_type", "reference_label", "reference_unknown", "assumed_zero",
                     "three_year_mature", "label", "label_reason", "observation_cutoff", "uncertainty_group"]
    for year in b.YEARS:
        folds = b.model_fold_keys(data, year, outcome, cohort)
        if b.cohort_fold_binding(folds) != freeze["cohort_folds"][str(year)]:
            raise ValueError("Frozen fold keys/support changed")
        parts = []
        for part in ("train", "validation"):
            keys = folds[part].loc[folds[part].label.notna()].copy()
            meta = set(keys.columns) - set(b.KEYS)
            block = rows.drop(columns=[c for c in meta if c in rows])
            frame = keys.merge(block, on=b.KEYS, how="left", validate="one_to_one", indicator=True)
            if not frame._merge.eq("both").all():
                raise ValueError("Unmatched model key")
            frame = frame.drop(columns="_merge")
            frame["uncertainty_group"] = frame.sponsor_key.where(frame.sponsor_key.notna(), "missing_nct:" + frame.nct_id)
            parts.append(frame)
        tr, va = parts
        support = b.fold_support(folds["train"], folds["validation"])
        coverage.append({"year": year, "outcome": outcome, **support})
        if not support["estimable"]:
            raise ValueError("Previously approved full fold unexpectedly unsupported")
        same_or_write(tr[audit], out / f"{year}_training_keys.parquet")
        same_or_write(va[audit], out / f"{year}_validation_keys.parquet")
        for name, p in b.baseline_predictions(tr, va).items():
            pred = va[audit].assign(probability=p, outcome=outcome, model=name, feature_group="baseline", year=year)
            same_or_write(pred, out / f"{year}_{name}_predictions.parquet")
            reports.append({"year": year, "outcome": outcome, "model": name, "feature_group": "baseline",
                            "metrics": b.metrics(pred.label, pred.probability, outcome), "uncertainty": b.sponsor_intervals(pred),
                            "diagnostics": b.diagnostics(pred), "support": support})
            predictions.append(pred)
        for group in freeze["selected_groups"]:
            columns = freeze["feature_groups"][group]
            for name in b.MODELS:
                cell = out / f"{year}_{outcome}_{name}_{group.replace('+', '_')}"
                if (cell / "manifest.json").exists():
                    verify_cell(cell, freeze_sha)
                    same_or_write(tr[columns + ["label"]], cell / "training_features.parquet")
                    same_or_write(va[columns], cell / "validation_features.parquet")
                    same_or_write(tr[audit], cell / "training_keys.parquet")
                    same_or_write(va[audit], cell / "validation_keys.parquet")
                    pred = pd.read_parquet(cell / "predictions.parquet")
                    report = json.loads((cell / "report.json").read_text())
                    reused.append(cell.name)
                else:
                    b.resource_guard(out, started)
                    preserve_partial(cell, archive)
                    cell.mkdir()
                    tr[columns + ["label"]].to_parquet(cell / "training_features.parquet", index=False)
                    va[columns].to_parquet(cell / "validation_features.parquet", index=False)
                    tr[audit].to_parquet(cell / "training_keys.parquet", index=False)
                    va[audit].to_parquet(cell / "validation_keys.parquet", index=False)
                    t = time.monotonic()
                    b.run_worker(out, cell, data, approval, name, group, None, started, cohort, year)
                    pred = va[audit].assign(probability=np.load(cell / "probabilities.npy", allow_pickle=False), outcome=outcome,
                                             model=name, feature_group=group, year=year)
                    pred.to_parquet(cell / "predictions.parquet", index=False)
                    report = {"year": year, "outcome": outcome, "model": name, "feature_group": group, "support": support,
                              "metrics": b.metrics(pred.label, pred.probability, outcome), "uncertainty": b.sponsor_intervals(pred),
                              "diagnostics": b.diagnostics(pred), "seconds": time.monotonic() - t}
                    b.dump(cell / "report.json", report)
                    b.dump(cell / "manifest.json", {"freeze_sha256": freeze_sha, "output_sha256": inventory(cell)})
                    fitted.append(cell.name)
                    print(json.dumps({"resumed_cell": cell.name, "new_fits": len(fitted), "reused_cells": len(reused)}), flush=True)
                reports.append(report)
                predictions.append(pred)
                b.dump(out / "reports.json", reports)
        b.dump(out / "coverage.json", coverage)
    combined = pd.concat(predictions, ignore_index=True)
    combined.to_parquet(out / "validation_predictions.parquet", index=False)
    aggregate = [{"outcome": outcome, "model": name, "feature_group": group, "fold_years": sorted(pred.year.unique().tolist()),
                  "metrics": b.metrics(pred.label, pred.probability, outcome), "uncertainty": b.sponsor_intervals(pred),
                  "diagnostics": b.diagnostics(pred)} for (name, group), pred in combined.groupby(["model", "feature_group"])]
    b.dump(out / "aggregate_metrics.json", aggregate)
    b.dump(out / "reports.json", reports)
    if b.sha(out / "freeze.json") != freeze_sha:
        raise ValueError("Recovery altered original freeze")
    b.dump(out / "execution_recovery.json", {"resume_code_sha256": b.sha(Path(__file__)), "approval_sha256": b.sha(recovery_approval),
        "original_inventory_sha256": inventory_sha(before), "preserved_completed_cells": reused, "new_fitted_cells": fitted,
        "archive": str(archive), "elapsed_seconds_before_resume": gate["elapsed_seconds_before_resume"],
        "cumulative_seconds": time.monotonic() - started})
    return b.finish(out, "B48_models", freeze_sha256=freeze_sha, model_cohort=cohort, model_cohort_keys=len(cohort_rows),
                    scope="core", actual_fits=len(reused) + len(fitted), seconds=time.monotonic() - started,
                    recovery_code_sha256=b.sha(Path(__file__)), reused_completed_fits=len(reused), resumed_new_fits=len(fitted))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("data", "approval", "recovery-approval", "out", "archive"):
        p.add_argument("--" + arg, type=Path, required=True)
    a = p.parse_args()
    m = resume(a.data, a.approval, a.recovery_approval, a.out, a.archive)
    print(json.dumps({k: m[k] for k in ("kind", "actual_fits", "reused_completed_fits", "resumed_new_fits", "seconds")}))


if __name__ == "__main__":
    main()
