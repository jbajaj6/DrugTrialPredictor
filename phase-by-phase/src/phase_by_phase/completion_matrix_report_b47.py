"""B47 read-only scientific report of independently accepted B45 model outputs.

No fit, model deserialization, prediction, raw source join or outcome projection.
Both completed runs and their independent numerical evidence are required.
"""
from __future__ import annotations

import argparse
import hashlib
from html import escape
import json
import math
import os
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/b45_data_full_2026-11-30_v3"
PRIORITY = ROOT / "data/processed/b45_p1p3_models_2026-11-30_v1"
REMAINING = ROOT / "data/processed/b45_remaining_models_2026-11-30_v1"
DATA_SHA = "fddb60c44ef1ee3bf28150d5ffef39b6c0d1551555cf980c0f36849faa8f96a8"
PRIORITY_SHA = "e2757fdbefe3099e22c8dee3fed19b741b0ce75b43a28bb6c4972ca95e613c1c"
MODEL_CODE_SHA = "b15fdf50c71cbaa97fbe055fad6ea13ebb3cb34be1f6084f11940185c9ac29d2"
MODEL_TEST_SHA = "10a1089c58faf11aae077279154a313ee0a6e792a67d205c1c0a0a5c3fc2c9a3"
PHASES = ("PHASE1", "PHASE2", "PHASE3")
CELLS = tuple(a + "_TO_" + b for i, a in enumerate(PHASES) for b in PHASES[i:])
MODELS = {"random_forest": "RF1000", "hist_gradient_boosting": "HGB200"}
YEARS = [2016, 2017, 2018, 2019]
MODES = ("name_nct", "component")
SETTINGS = {
    "random_forest": {"n_estimators": 1000, "min_samples_leaf": 5, "max_features": "sqrt", "random_state": 42, "n_jobs": 2, "class_weight": None},
    "hist_gradient_boosting": {"max_iter": 200, "learning_rate": .05, "max_leaf_nodes": 15, "min_samples_leaf": 20, "l2_regularization": 1, "random_state": 42, "early_stopping": False},
}
CAVEATS = (
    "ROC-AUC measures ranking, not accuracy or percent correct. The common color scale is 0–1; 0.50 is the random-ranking reference.",
    "At the index first-public registry checkpoint, own-phase completion refers to the same NCT. Higher-phase completion refers to the first strictly later recorded-name candidate-linked trial(s), retaining every date tie. A phase start is not proof an earlier trial completed.",
    "Higher-phase estimates are conditional on observing a future linked trial with a known registry completion label. This future cohort selection is not a population probability of advancement. No later trial, ongoing, unreported, invalid or reversed outcomes stay unknown, never automatic failures.",
    "Recorded exact-name candidates are not independently verified molecules, regimens, indications or clinical programs. The index checkpoint is a first-public registry observation, not a verified biological phase-start date.",
    "All six tasks use only authenticated index DESIGN+SPONSOR features, train-only preprocessing, rolling 2016–2019 validation, per-index normalized tied-target weights and group/NCT purging. No SEC, institutional or future target design/name/date/status/fanout predictors enter these models.",
    "Primary and transitive-component sensitivity are separate populations. Component Phase 1→3 omits unsupported 2016 (92 known training indices, below 100); its pooled 2017–2019 score is NOT a matched four-year comparison with the primary score.",
    "Intervals are saved 200-draw transitive name/NCT-component bootstrap, pointwise and not multiplicity-adjusted. Repeated pairs and names are not independent drug samples; sparse groups can make uncertainty wide.",
    "These are development-adaptive results with prior development scores seen. No final holdout was opened; this report performs no training, tuning or clinical efficacy/causal inference.",
)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def checked_json(path, expected):
    if not isinstance(expected, str) or len(expected) != 64 or sha(path) != expected:
        raise ValueError(f"Unauthenticated JSON: {path}")
    return json.loads(Path(path).read_text())


def members(directory, manifest):
    """Stream hash every declared output, but never project binary row values."""
    outputs = manifest.get("output_sha256")
    if not isinstance(outputs, dict) or not outputs:
        raise ValueError("Missing completed output inventory")
    for name, expected in outputs.items():
        path = directory / name
        path.resolve().relative_to(directory.resolve())
        if not path.is_file() or sha(path) != expected:
            raise ValueError(f"Output hash mismatch/missing: {name}")
    return len(outputs)


def close(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(close(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    if type(a) is float or type(b) is float:
        return type(a) in (int, float) and type(b) in (int, float) and math.isfinite(a) and math.isfinite(b) and math.isclose(a, b, rel_tol=0, abs_tol=1e-12)
    return type(a) is type(b) and a == b


def key(row, yearly=False):
    fields = ("cell", "purge_mode", "model") + (("year",) if yearly else ())
    return tuple(row.get(k) for k in fields)


def unique(rows, yearly=False):
    result = {}
    for row in rows:
        k = key(row, yearly)
        if k in result:
            raise ValueError("Duplicate score row")
        result[k] = row
    return result


def metric_checks(row):
    m, u = row["metrics"], row["uncertainty"]
    for name in ("auc_completion", "ap_completion", "brier"):
        value = m.get(name)
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("Non-estimable/invalid score")
    if type(m.get("log_loss")) not in (int, float) or not math.isfinite(m["log_loss"]) or m["log_loss"] < 0:
        raise ValueError("Invalid log loss")
    for field in ("pairs", "indices", "components", "stopped_pairs", "completed_pairs"):
        if type(m.get(field)) is not int or m[field] <= 0:
            raise ValueError("Invalid cohort support")
    if m["stopped_pairs"] + m["completed_pairs"] != m["pairs"] or not m["components"] <= m["indices"] <= m["pairs"]:
        raise ValueError("Inconsistent cohort support")
    if not close(m["effective_index_weight"], float(m["indices"])):
        raise ValueError("Per-index normalization mismatch")
    if u.get("groups") != m["components"] or u.get("requested_draws") != 200 or type(u.get("valid_draws")) is not int or not 0 < u["valid_draws"] <= 200:
        raise ValueError("Invalid grouped uncertainty support")
    if u.get("method") != "200_transitive_name_NCT_cluster_bootstrap_pointwise_not_multiplicity_adjusted":
        raise ValueError("Unsupported uncertainty method")
    for field in ("auc_completion", "ap_completion", "brier", "log_loss"):
        interval = u.get("intervals", {}).get(field)
        if not isinstance(interval, list) or len(interval) != 2 or any(type(v) not in (int, float) or not math.isfinite(v) for v in interval) or not 0 <= interval[0] <= interval[1] or (field != "log_loss" and interval[1] > 1):
            raise ValueError("Invalid grouped interval")


def independent(value):
    name = value.get("evaluator")
    identity = "".join(c for c in name.strip().rstrip("/").rsplit("/", 1)[-1].casefold() if c.isalnum()) if isinstance(name, str) else ""
    return value.get("independent") is True and bool(identity) and identity not in {
        "builder", "self", "coordinator", "root", "author", "moduleauthor",
        "completionmatrixreportb47", "crosscompletionbuilderb45", "crossphasecompletionb45"}


def authenticate_run(directory, expected, evidence_path, evidence_sha, data_manifest, support, expected_cells):
    manifest = checked_json(directory / "manifest.json", expected)
    evidence = checked_json(evidence_path, evidence_sha)
    if manifest.get("kind") != "B45_models":
        raise ValueError("Not a completed B45 model run")
    output_count = members(directory, manifest)
    required = {"freeze.json", "reports.json", "aggregate_metrics.json", "validation_predictions.parquet"}
    if not required.issubset(manifest["output_sha256"]):
        raise ValueError("Incomplete model outputs")
    freeze_sha = manifest.get("freeze_sha256")
    freeze = checked_json(directory / "freeze.json", freeze_sha)
    if freeze_sha != manifest["output_sha256"]["freeze.json"]:
        raise ValueError("Root/freeze hash mismatch")
    approval = freeze.get("approval", {})
    checks = (evidence.get("decision") == "PASS_REAL_DATA_CHECKS", independent(evidence),
              evidence.get("holdout_reads") == 0, evidence.get("fits_performed_by_reviewer") == 0,
              evidence.get("preprocessing_train_only_checked") is True,
              evidence.get("model_manifest_sha256") == expected,
              evidence.get("freeze_sha256") == freeze_sha,
              evidence.get("data_manifest_sha256") == DATA_SHA,
              evidence.get("approval_sha256") == freeze.get("approval_sha256"),
              freeze.get("data_manifest_sha256") == DATA_SHA,
              freeze.get("data_code_sha256") == MODEL_CODE_SHA,
              freeze.get("model_code_sha256") == MODEL_CODE_SHA,
              freeze.get("test_code_sha256") == MODEL_TEST_SHA,
              freeze.get("data_outputs") == data_manifest["output_sha256"],
              freeze.get("features") == data_manifest["policy"]["features"],
              freeze.get("years") == YEARS, freeze.get("purge_modes") == list(MODES),
              freeze.get("model_settings") == SETTINGS,
              freeze.get("policy") == data_manifest["policy"],
              independent(approval), approval.get("allow_model_fits") is True,
              approval.get("decision") == "PASS_REAL_DATA_CHECKS",
              approval.get("data_manifest_sha256") == DATA_SHA,
              approval.get("model_code_sha256") == MODEL_CODE_SHA,
              approval.get("test_code_sha256") == MODEL_TEST_SHA)
    if not all(checks) or len(freeze.get("cells", [])) != len(expected_cells) or set(freeze.get("cells", [])) != set(expected_cells):
        raise ValueError("Independent acceptance/freeze/data lineage mismatch")
    reports = json.loads((directory / "reports.json").read_text())
    aggregates = json.loads((directory / "aggregate_metrics.json").read_text())
    fitted, skipped = [], []
    expected_fit_keys, expected_skip_keys = set(), set()
    for s in support:
        if s["cell"] not in expected_cells:
            continue
        if s["estimable"]:
            expected_fit_keys.update((s["cell"], s["purge_mode"], model, s["year"]) for model in MODELS)
        else:
            expected_skip_keys.add((s["cell"], s["purge_mode"], s["year"]))
    support_by_key = {(s["cell"], s["purge_mode"], s["year"]): s for s in support}
    skip_keys = set()
    for r in reports:
        k = (r.get("cell"), r.get("purge_mode"), r.get("year"))
        if k not in support_by_key or r.get("support") != support_by_key[k]:
            raise ValueError("Reported fold support differs from frozen data")
        if "metrics" not in r:
            if r.get("decision") != "not_estimable_support_threshold" or k in skip_keys:
                raise ValueError("Invalid/duplicate unsupported fold")
            skip_keys.add(k)
            skipped.append(r)
        else:
            metric_checks(r)
            fitted.append(r)
    fitted_map = unique(fitted, yearly=True)
    if set(fitted_map) != expected_fit_keys or skip_keys != expected_skip_keys or manifest.get("actual_fits") != len(fitted) or manifest.get("reports") != len(reports) or evidence.get("fitted_models_replayed") != len(fitted):
        raise ValueError("Missing/incomplete/extra model fold")
    review_map = unique(evidence.get("per_fold", []), yearly=True)
    if set(review_map) != expected_fit_keys:
        raise ValueError("Incomplete independent fold evaluation")
    for k, row in fitted_map.items():
        review = review_map[k]
        if not close(row["metrics"], review.get("metrics")) or not close(row["uncertainty"], review.get("uncertainty")):
            raise ValueError("Displayed fold score differs from independent replay")
        s, m = row["support"], row["metrics"]
        if (m["indices"], m["pairs"], m["components"]) != (s["validation_known_indices"], s["validation_known_pairs"], s["validation_groups"]):
            raise ValueError("Fold score denominator differs from frozen fold")
        prefix = f"{row['year']}_{row['cell']}_{row['purge_mode']}_{row['model']}"
        cell_required = {"manifest.json", "model.joblib", "predictions.parquet", "probabilities.npy", "report.json",
                         "training_features.parquet", "validation_features.parquet", "training_keys.parquet", "validation_keys.parquet", "fit.log"}
        if not {prefix + "/" + name for name in cell_required}.issubset(manifest["output_sha256"]):
            raise ValueError("Incomplete serialized model cell")
        cm = json.loads((directory / prefix / "manifest.json").read_text())
        if cm.get("freeze_sha256") != freeze_sha or set(cm.get("output_sha256", {})) != cell_required - {"manifest.json"} or any(manifest["output_sha256"].get(prefix + "/" + name) != h for name, h in cm["output_sha256"].items()):
            raise ValueError("Serialized cell/root/freeze hash mismatch")
        if not close(row, json.loads((directory / prefix / "report.json").read_text())):
            raise ValueError("Root/cell reported metrics mismatch")
    aggregate_map = unique(aggregates)
    expected_aggregate_keys = {(c, mode, model) for c in expected_cells for mode in MODES for model in MODELS}
    review_aggregate_map = unique(evidence.get("aggregates", []))
    if set(aggregate_map) != expected_aggregate_keys or set(review_aggregate_map) != expected_aggregate_keys:
        raise ValueError("Incomplete aggregate matrix")
    for k, r in aggregate_map.items():
        metric_checks(r)
        relevant = [v for kk, v in fitted_map.items() if kk[:3] == k]
        expected_years = sorted(v["year"] for v in relevant)
        if r.get("fold_years") != expected_years or not close(r, review_aggregate_map[k]):
            raise ValueError("Aggregate score/fold years differ from independent replay")
        if r["metrics"]["indices"] != sum(v["metrics"]["indices"] for v in relevant) or r["metrics"]["pairs"] != sum(v["metrics"]["pairs"] for v in relevant):
            raise ValueError("Aggregate denominator mismatch")
    return aggregates, fitted, skipped, {"directory": str(directory), "model_manifest_sha256": expected,
         "freeze_sha256": freeze_sha, "evidence": str(evidence_path), "evidence_sha256": evidence_sha,
         "independent_evaluator": evidence["evaluator"], "output_hashes_checked": output_count,
         "model_output_sha256": manifest["output_sha256"]}


def load(data, priority, remaining, priority_evidence, remaining_evidence,
         remaining_sha, priority_evidence_sha, remaining_evidence_sha):
    # All three root manifests must exist before any score file is projected.
    for directory in (data, priority, remaining):
        if not (directory / "manifest.json").is_file():
            raise ValueError("Incomplete run: missing final manifest; do not display unfinished scores")
    dm = checked_json(data / "manifest.json", DATA_SHA)
    if dm.get("kind") != "B45_data_full" or dm.get("code_sha256") != MODEL_CODE_SHA or dm.get("counts", {}).get("pilot_limit") != 0:
        raise ValueError("Unapproved/pilot data lineage")
    data_hashes = members(data, dm)
    support = json.loads((data / "fold_support.json").read_text())
    if len(support) != 48 or {(s["cell"], s["purge_mode"], s["year"]) for s in support} != {(c, m, y) for c in CELLS for m in MODES for y in YEARS}:
        raise ValueError("Incomplete frozen fold support")
    results = []
    for run, expected, evidence_path, evidence_hash, cells in (
        (priority, PRIORITY_SHA, priority_evidence, priority_evidence_sha, ["PHASE1_TO_PHASE3"]),
        (remaining, remaining_sha, remaining_evidence, remaining_evidence_sha, [c for c in CELLS if c != "PHASE1_TO_PHASE3"]),
    ):
        results.append(authenticate_run(run, expected, evidence_path, evidence_hash, dm, support, cells))
    aggregates = [r for result in results for r in result[0]]
    fitted = [r for result in results for r in result[1]]
    skipped = [r for result in results for r in result[2]]
    if len(aggregates) != 24 or len(fitted) != 94 or len(skipped) != 1:
        raise ValueError("Incomplete six-cell matrix")
    # RF/HGB must display identical matched denominators within each cell/mode.
    for c in CELLS:
        for mode in MODES:
            rows = [r for r in aggregates if r["cell"] == c and r["purge_mode"] == mode]
            if len({(r["metrics"]["indices"], r["metrics"]["pairs"], r["metrics"]["components"], tuple(r["fold_years"])) for r in rows}) != 1:
                raise ValueError("Unmatched estimator denominators")
    return {"kind": "B47_six_conditional_completion_matrix", "caveats": list(CAVEATS),
            "primary": sorted([r for r in aggregates if r["purge_mode"] == "name_nct"], key=key),
            "component_sensitivity": sorted([r for r in aggregates if r["purge_mode"] == "component"], key=key),
            "yearly": sorted(fitted, key=lambda x: (x["purge_mode"], x["cell"], x["model"], x["year"])),
            "unsupported": skipped, "data_counts": dm["counts"],
            "provenance": {"data_directory": str(data), "data_manifest_sha256": DATA_SHA,
                           "data_outputs_checked": data_hashes, "data_output_sha256": dm["output_sha256"],
                           "runs": [r[3] for r in results]},
            "training_performed": False, "raw_outcomes_projected": False, "holdout_accessed": False}


def plot(report, path):
    os.environ.setdefault("MPLCONFIGDIR", tempfile.mkdtemp(prefix="b47-matplotlib-"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import Normalize
    from matplotlib.patches import Rectangle
    cmap = plt.get_cmap("cividis")
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 6.0), layout="constrained")
    for ax, model in zip(axes, MODELS):
        ax.set_xlim(-.5, 2.5)
        ax.set_ylim(2.5, -.5)
        ax.set_aspect("equal")
        for i, a in enumerate(PHASES):
            for j, b in enumerate(PHASES):
                if j < i:
                    ax.add_patch(Rectangle((j - .5, i - .5), 1, 1, facecolor="#f1f3f5"))
                    ax.text(j, i, "Not asked", ha="center", va="center", fontsize=10, color="#45515d")
                    continue
                row = next(r for r in report["primary"] if r["cell"] == a + "_TO_" + b and r["model"] == model)
                auc = row["metrics"]["auc_completion"]
                color = cmap(float(auc))
                ax.add_patch(Rectangle((j - .5, i - .5), 1, 1, facecolor=color))
                # Black/white text chosen by relative luminance for contrast.
                linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in color[:3]]
                lum = sum(x * w for x, w in zip(linear, (.2126, .7152, .0722)))
                foreground = "black" if lum > .179 else "white"
                ax.text(j, i, f"{auc:.3f}", ha="center", va="center", fontsize=23, color=foreground)
        ax.set_xticks(range(3), ["Phase 1\ncompletion", "Phase 2\ncompletion", "Phase 3\ncompletion"], fontsize=11)
        ax.set_yticks(range(3), ["Phase 1\ncheckpoint", "Phase 2\ncheckpoint", "Phase 3\ncheckpoint"], fontsize=11)
        ax.xaxis.tick_top()
        ax.tick_params(length=0, pad=10)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title("Random forest · 1,000 trees" if model == "random_forest" else "Histogram gradient boosting · 200 iterations", pad=50, fontsize=13)
    fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0, 1), cmap=cmap), ax=axes, shrink=.75,
                 label="ROC-AUC · ranking, not accuracy", ticks=[0, .25, .5, .75, 1])
    fig.suptitle("Six completion forecasts · primary group/NCT-purged validation", fontsize=16)
    fig.supxlabel("Rolling 2016–2019 · index DESIGN+SPONSOR · conditional known linked outcomes · no final holdout", fontsize=10)
    fig.savefig(path, dpi=180, facecolor="white")
    plt.close(fig)


def label(cell):
    a, b = cell.split("_TO_")
    return a.replace("PHASE", "P") + " → " + b.replace("PHASE", "P")


def table(rows, yearly=False):
    headers = ["Forecast", "Model", "Year" if yearly else "Fold years", "ROC-AUC", "95% grouped interval", "Validation indices", "Validation pairs", "Components", "Stopped pairs", "Brier"]
    if yearly:
        headers += ["Known train indices", "Known train pairs", "Stopped train indices", "Stopped validation indices", "Unknown-only validation indices"]
    lines = ["<div class='scroll'><table><thead><tr>" + "".join("<th scope='col'>" + h + "</th>" for h in headers) + "</tr></thead><tbody>"]
    for row in rows:
        m, u = row["metrics"], row["uncertainty"]
        lo, hi = u["intervals"]["auc_completion"]
        values = [label(row["cell"]), MODELS[row["model"]], str(row["year"]) if yearly else ", ".join(map(str, row["fold_years"])),
                  f"{m['auc_completion']:.6f}", f"{lo:.3f}–{hi:.3f} ({u['valid_draws']}/200 draws)",
                  f"{m['indices']:,}", f"{m['pairs']:,}", f"{m['components']:,}", f"{m['stopped_pairs']:,}", f"{m['brier']:.6f}"]
        if yearly:
            s = row["support"]
            values += [str(s[k]) for k in ("train_known_indices", "train_known_pairs", "train_class0_indices", "validation_class0_indices", "validation_unknown_only_indices")]
        lines.append("<tr>" + "".join("<td>" + escape(v) + "</td>" for v in values) + "</tr>\n")
    return "".join(lines) + "</tbody></table></div>"


def html(report, png_name, json_name):
    caveats = "".join("<li>" + escape(c) + "</li>" for c in CAVEATS)
    primary_years = [r for r in report["yearly"] if r["purge_mode"] == "name_nct"]
    component_years = [r for r in report["yearly"] if r["purge_mode"] == "component"]
    skips = "".join("<li>" + escape(label(r["cell"])) + f" · {r['year']} component: not estimable; {r['support']['train_known_indices']} known training indices &lt; 100. Neither RF nor HGB was fitted.</li>" for r in report["unsupported"])
    provenance = "".join("<li>" + escape(Path(r["directory"]).name) + ": <code>" + r["model_manifest_sha256"] + "</code>; independent evaluator " + escape(r["independent_evaluator"]) + ".</li>" for r in report["provenance"]["runs"])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Six completion forecasts · B47</title><style>
:root{{color-scheme:light}}*{{box-sizing:border-box}}body{{margin:0;background:#f7f8f9;color:#172c3e;font:16px/1.55 system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}}main{{max-width:1260px;margin:auto;padding:32px 24px 60px}}h1{{font-size:clamp(26px,4vw,40px);line-height:1.15;margin:0 0 12px}}h2{{font-size:22px;margin:36px 0 10px}}p{{max-width:95ch}}.eyebrow{{font-size:13px;letter-spacing:.1em;text-transform:uppercase;color:#456171}}figure{{margin:28px 0 12px}}img{{display:block;width:100%;height:auto;background:white}}figcaption,.secondary{{color:#425c6e;font-size:14px}}a{{color:#075b78;text-underline-offset:3px}}.scroll{{max-width:100%;overflow-x:auto;background:white}}table{{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}}th,td{{padding:11px 12px;text-align:right;border-bottom:1px solid #dbe2e7;white-space:nowrap}}th{{background:#edf2f5}}th:first-child,td:first-child{{text-align:left}}li{{margin:10px 0}}code{{overflow-wrap:anywhere;word-break:break-word;font-size:12px}}summary{{font-weight:600;padding:12px 0}}@media(max-width:600px){{main{{padding:22px 14px 40px}}h2{{font-size:20px}}}}
</style></head><body><main>
<p class="eyebrow">Completion · development validation · accepted saved models</p>
<h1>From a phase checkpoint, which trial completes?</h1>
<p>Six forecasts, two fixed estimators. Rows identify the index first-public checkpoint; columns identify the own or first-later candidate-linked trial's completion. Color encodes <strong>ROC-AUC, not accuracy</strong>.</p>
<figure><img src="{escape(png_name, quote=True)}" alt="Two upper-triangle matrices show the six primary completion ROC-AUCs for RF1000 and HGB200 on a common zero-to-one scale. The three lower cells are not asked, not zero. Exact scores and denominators follow."><figcaption>Primary group/NCT-purged rolling 2016–2019 validation. Lower-triangle questions were not asked. 0.50 is the random-ranking reference.</figcaption></figure>
<h2>Primary results · all four validation years</h2>{table(report['primary'])}
<h2>Transitive-component sensitivity · separate population</h2>
<p><strong>Do not treat unequal fold coverage as a matched comparison.</strong> Phase 1→3 below pools 2017–2019 only; other cells retain all four years.</p>{table(report['component_sensitivity'])}
<ul>{skips}</ul>
<h2>Year-by-year support and uncertainty</h2>
<details><summary>Primary folds · RF and HGB</summary>{table(primary_years, True)}</details>
<details><summary>Component-sensitivity folds · RF and HGB</summary>{table(component_years, True)}</details>
<h2>What these scores mean</h2><ul>{caveats}</ul>
<h2>Audit trail</h2><p>No fitting, model deserialization, source joining or outcome projection was performed by this report. Both completed roots, their freezes, the approved data manifest, every declared output hash and independent numerical replay were checked before displaying scores.</p>
<ul>{provenance}</ul><p class="secondary">Full-precision metrics, complete supports, saved intervals and input hashes: <a href="{escape(json_name,quote=True)}">auditable JSON data</a>. <a href="{escape(png_name,quote=True)}">Exportable PNG figure</a>.</p>
</main></body></html>"""


def build(*, data=DATA, priority=PRIORITY, remaining=REMAINING, priority_evidence,
          remaining_evidence, remaining_sha, priority_evidence_sha, remaining_evidence_sha,
          out: Path):
    if out.resolve().parent != (ROOT / "visualizations").resolve() or not out.name.startswith("phase-completion-matrix-") or out.suffix:
        raise ValueError("Require authorized fresh visualization stem")
    paths = {extension: out.with_suffix("." + extension) for extension in ("html", "json", "png")}
    if any(p.exists() for p in paths.values()):
        raise FileExistsError("Refusing to overwrite B47 output")
    report = load(data, priority, remaining, priority_evidence, remaining_evidence,
                  remaining_sha, priority_evidence_sha, remaining_evidence_sha)
    plot(report, paths["png"])
    paths["html"].write_text(html(report, paths["png"].name, paths["json"].name))
    report.update({"report_code_sha256": sha(Path(__file__)),
                   "output_sha256": {paths[k].name: sha(paths[k]) for k in ("html", "png")}})
    paths["json"].write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--priority", type=Path, default=PRIORITY)
    parser.add_argument("--remaining", type=Path, default=REMAINING)
    parser.add_argument("--priority-evidence", type=Path, required=True)
    parser.add_argument("--remaining-evidence", type=Path, required=True)
    parser.add_argument("--remaining-sha", required=True)
    parser.add_argument("--priority-evidence-sha", required=True)
    parser.add_argument("--remaining-evidence-sha", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = build(**vars(args))
    print(json.dumps({"primary_rows": len(result["primary"]), "component_rows": len(result["component_sensitivity"]),
                      "year_rows": len(result["yearly"]), "unsupported": len(result["unsupported"]),
                      "outputs": result["output_sha256"]}))


if __name__ == "__main__":
    main()
