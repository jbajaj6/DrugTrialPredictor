"""Authenticated presentation of accepted development AUCs; no model fitting."""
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
COMPLETION = ROOT / "data/processed/b43_institution_models_2026-11-30_v1"
PROGRESSION = ROOT / "data/processed/b34_full_2026-11-27_v1"
PINS = {
    "completion": "2ad34318707def58e0a8aeb6ed204c4682b260761506722833da2e952f000ce2",
    "progression": "085e2cded3bce57772229f59670c9eb9dd5ba3fd5108c919ace954f8b3190908",
}
COMPLETION_GROUPS = ("design+sponsor", "design+sponsor+institution_policy_values")
PROGRESSION_GROUPS = ("design", "design_history")
MODELS = {"random_forest": "RF", "hist_gradient_boosting": "HGB"}
PROGRESSION_MODELS = {"rf1000": "RF", "hgb200": "HGB"}
COMPLETION_COUNTS = {"PHASE1": 4536, "PHASE2": 4855, "PHASE3": 2935}
PROGRESSION_COUNTS = {1: (2412, 184), 2: (2338, 115)}
PENDING = "Phase 1 → later Phase 3 completion: not estimated — new experiment in progress"
CAVEATS = (
    "ROC-AUC measures ranking, not a percent correct, clinical benefit, or statistical significance. "
    "0.50 is the random-ranking reference; plots deliberately show the 0.50–1.00 range.",
    "Completion: rolling 2016–2019 validation; pure-phase slices of the SAME broad-trained models, "
    "not separately trained phase models. The broad pooled cohort has 20,128 known labels and includes mixed/missing phases; "
    "the three pure-phase counts do not sum to that total. Unknown outcomes are not counted as failures.",
    "Added institutional values use annual-release-policy assumptions and revised historical files, not proven original-as-of vintage. "
    "Strict original-vintage resource coverage is zero. NSF has zero observed training values in every fold; "
    "there is no learned NSF spending effect. No clear overall institutional ranking gain is established.",
    "There are no separate university-only versus company-only training populations here: these are feature-group comparisons "
    "on the same broad cohort, with unmatched resource values retained as missing. Expanded SEC and combined models remain BLOCKED; "
    "no company-only or combined score is implied.",
    "Progression: broad 2015–2016 validation of later SAME RECORDED NAME next-phase registration within three calendar years. "
    "These are name/phase indices, not counts of independently verified drugs. No observed next-phase registration is not permanent failure. "
    "This is not efficacy, Phase 3 completion, approval, or verified molecular/indication identity.",
    "The user's requested cross-phase COMPLETION forecasts are a new experiment, not the historical B34 registration task. "
    "No accepted cross-phase completion permutation is scored here. Earlier phases can overlap: a Phase 3 start does not prove "
    "that Phase 2 completed. Already-known completion labels are not forecasts.",
    "The B34 connected-component sensitivity does not show a robust overall history gain. "
    "Both panels are development-adaptive evidence from different tasks/cohorts/dates; do not pool or directly rank them as one benchmark. "
    "No new training, model selection, paid service, or sealed final-holdout access was used for this report.",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def authenticated_member(directory: Path, member: str, manifest_sha256: str):
    """Authenticate the manifest bytes AND member bytes before JSON projection."""
    manifest_bytes = (directory / "manifest.json").read_bytes()
    if hashlib.sha256(manifest_bytes).hexdigest() != manifest_sha256:
        raise ValueError("Unauthenticated manifest: " + str(directory))
    manifest = json.loads(manifest_bytes)
    member_bytes = (directory / member).read_bytes()
    actual = hashlib.sha256(member_bytes).hexdigest()
    if manifest.get("output_sha256", {}).get(member) != actual:
        raise ValueError("Unauthenticated member: " + member)
    return json.loads(member_bytes), {"directory": str(directory), "manifest_sha256": manifest_sha256,
                                    "member": member, "member_sha256": actual}


def _score(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("Unsupported/non-estimable " + field)
    return value


def project_completion(source):
    rows = {}
    if not isinstance(source, list):
        raise ValueError("Completion rows must be a list")
    for raw in source:
        if raw.get("scope") != "aggregate" or raw.get("subgroup") != "phase_category":
            continue
        phase = raw.get("value")
        if phase not in (*COMPLETION_COUNTS, "MIXED_OTHER", "MISSING_PHASE"):
            raise ValueError("Unsupported completion phase")
        if phase not in COMPLETION_COUNTS:
            continue
        model, feature = raw.get("model"), raw.get("feature_set")
        if model not in MODELS:
            raise ValueError("Unsupported completion model")
        if feature not in (*COMPLETION_GROUPS, "design+sponsor+institution_policy_coverage"):
            raise ValueError("Unsupported completion feature group")
        if feature not in COMPLETION_GROUPS:
            continue
        key = (phase, model, feature)
        if key in rows:
            raise ValueError("Duplicate completion row")
        n, positive, negative = raw.get("n"), raw.get("completed"), raw.get("stopped")
        if (type(n) is not int or n != COMPLETION_COUNTS[phase] or type(positive) is not int or
                type(negative) is not int or min(positive, negative) <= 0 or positive + negative != n):
            raise ValueError("Completion cohort/count mismatch")
        rows[key] = {"task": "completion", "phase": phase, "model": MODELS[model],
                     "source_model": model, "feature_group": feature, "n": n, "positive": positive,
                     "negative": negative, "auc": _score(raw.get("auc_completion"), "AUC"),
                     "average_precision": _score(raw.get("ap_completion"), "AP"),
                     "brier": _score(raw.get("brier"), "Brier")}
    expected = {(p, m, f) for p in COMPLETION_COUNTS for m in MODELS for f in COMPLETION_GROUPS}
    if set(rows) != expected:
        raise ValueError("Incomplete completion comparison")
    for phase in COMPLETION_COUNTS:
        support = {(r["n"], r["positive"], r["negative"]) for r in rows.values() if r["phase"] == phase}
        if len(support) != 1:
            raise ValueError("Unmatched completion supports")
    return [rows[k] for k in sorted(rows)]


def project_progression(source):
    rows = {}
    if not isinstance(source, list):
        raise ValueError("Progression rows must be a list")
    for raw in source:
        if raw.get("cohort") != "broad" or raw.get("phase") == "pooled":
            continue
        phase = raw.get("phase")
        if type(phase) is not int or phase not in PROGRESSION_COUNTS:
            raise ValueError("Unsupported progression transition")
        model, feature = raw.get("model"), raw.get("feature_group")
        if model not in (*PROGRESSION_MODELS, "logistic", "phase_rate", "prevalence"):
            raise ValueError("Unsupported progression model")
        if model not in PROGRESSION_MODELS:
            continue
        if feature not in PROGRESSION_GROUPS:
            raise ValueError("Unsupported progression feature group")
        key = (phase, model, feature)
        if key in rows:
            raise ValueError("Duplicate progression row")
        n, positive = raw.get("n"), raw.get("positive")
        if (type(n) is not int or type(positive) is not int or
                (n, positive) != PROGRESSION_COUNTS[phase] or raw.get("estimable") is not True):
            raise ValueError("Progression cohort/count mismatch or not estimable")
        rows[key] = {"task": "progression", "phase": f"Phase {phase} → Phase {phase + 1}",
                     "model": PROGRESSION_MODELS[model], "source_model": model, "feature_group": feature,
                     "n": n, "positive": positive, "negative": n - positive,
                     "auc": _score(raw.get("auc"), "AUC"),
                     "average_precision": _score(raw.get("ap"), "AP"),
                     "brier": _score(raw.get("brier"), "Brier")}
    expected = {(p, m, f) for p in PROGRESSION_COUNTS for m in PROGRESSION_MODELS for f in PROGRESSION_GROUPS}
    if set(rows) != expected:
        raise ValueError("Incomplete progression comparison")
    return [rows[k] for k in sorted(rows)]


def plot(rows, task, stem):
    # Static scientific figures, deliberately not an interactive dashboard.
    os.environ.setdefault("MPLCONFIGDIR", tempfile.mkdtemp(prefix="b44-matplotlib-"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams["svg.fonttype"] = "none"

    completion = task == "completion"
    groups = COMPLETION_GROUPS if completion else PROGRESSION_GROUPS
    labels = ("Design + sponsor", "+ institutional values (policy)") if completion else ("Design", "+ earlier-name history")
    phases = list(COMPLETION_COUNTS) if completion else ["Phase 1 → Phase 2", "Phase 2 → Phase 3"]
    fig, ax = plt.subplots(figsize=(12.2, 6.5), facecolor="white")
    fig.subplots_adjust(left=.26, right=.74, top=.77, bottom=.20)
    colors, markers = ("#235789", "#B64624"), ("o", "D")
    ticks, ticklabels = [], []
    for i, (phase, model) in enumerate((p, m) for p in phases for m in ("RF", "HGB")):
        y = len(phases) * 2 - i - 1
        pair = [next(r for r in rows if (r["phase"], r["model"], r["feature_group"]) == (phase, model, group)) for group in groups]
        ax.plot([r["auc"] for r in pair], [y + .12, y - .12], color="#B4BCC4", linewidth=1.2, zorder=1)
        for j, row in enumerate(pair):
            ax.scatter(row["auc"], y + (.12 if j == 0 else -.12), s=62, color=colors[j], marker=markers[j], zorder=3)
        name = phase.replace("PHASE", "Phase ")
        ticks.append(y)
        ticklabels.append(f"{name} · {model}\nn={pair[0]['n']:,}; positive={pair[0]['positive']:,}")
        ax.text(1.035, y, f"{pair[0]['auc']:.4f}  →  {pair[1]['auc']:.4f}", transform=ax.get_yaxis_transform(),
                va="center", fontsize=11, color="#1D2731")
    ax.text(1.035, 1.035, "Baseline → Added features", transform=ax.transAxes, fontsize=10, weight="bold")
    ax.set_yticks(ticks, ticklabels, fontsize=10)
    ax.set_ylim(-.6, len(ticks) - .3)
    ax.set_xlim(.5, 1)
    ax.set_xticks([.5, .6, .7, .8, .9, 1.0], ["0.50", "0.60", "0.70", "0.80", "0.90", "1.00"])
    ax.axvline(.5, color="#4B5563", linewidth=1.4, linestyle="--")
    ax.set_xlabel("Development ROC-AUC · displayed range 0.50–1.00", fontsize=11, labelpad=10)
    ax.grid(axis="x", alpha=.18)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=14)
    fig.suptitle("Trial completion by phase" if completion else "Historical: next-phase registration by name", x=.04, y=.97,
                 ha="left", fontsize=20, weight="bold", color="#172B3A")
    subtitle = ("B43 · rolling 2016–2019 · pure-phase evaluation of broad-trained models" if completion else
                "B34 · broad 2015–2016 validation · three-calendar-year registration horizon")
    fig.text(.04, .905, subtitle, fontsize=11, color="#4B5563")
    fig.legend([Line2D([], [], color=c, marker=m, linestyle="None", markersize=7) for c, m in zip(colors, markers)],
               labels, loc="upper left", bbox_to_anchor=(.033, .88), frameon=False, ncol=2, fontsize=10)
    foot = ("Policy/revised-vintage institutional data; strict original-vintage coverage = 0.\n"
            "NSF training values = 0; no learned NSF effect. Not separate university/company models." if completion else
            "Historical registration task ≠ the requested cross-phase COMPLETION forecast.\n" + PENDING)
    fig.text(.04, .035, "0.50 = random ranking. RF = random forest; HGB = histogram gradient boosting.\n" + foot,
             fontsize=9.5, color="#374151", linespacing=1.5)
    for extension in ("png", "svg"):
        fig.savefig(stem.with_suffix("." + extension), dpi=180, metadata={"Creator": "B44 authenticated AUC report"})
    plt.close(fig)


def _table(rows):
    headings = ("Task / phase", "Model", "Feature set", "n", "Positive", "Negative", "ROC-AUC", "Average precision", "Brier")
    body = []
    for row in rows:
        values = [row["task"] + " / " + row["phase"], row["model"], row["feature_group"], row["n"], row["positive"], row["negative"],
                  repr(row["auc"]), repr(row["average_precision"]), repr(row["brier"])]
        body.append("<tr>" + "".join("<td>" + escape(str(v)) + "</td>" for v in values) + "</tr>")
    return '<div class="table-wrap"><table><thead><tr>' + "".join("<th scope=\"col\">" + h + "</th>" for h in headings) + "</tr></thead><tbody>" + "".join(body) + "</tbody></table></div>"


def build(out: Path, prefix: Path):
    out, prefix = out.resolve(), prefix.resolve()
    if (out.parent != (ROOT / "data/processed").resolve() or not out.name.startswith("b44_phase_auc_report_") or
            prefix.parent != (ROOT / "visualizations").resolve() or not prefix.name.startswith("phase-auc-2026-11-30")):
        raise ValueError("Dedicated B44 output scope required")
    targets = [Path(str(prefix) + suffix) for suffix in (".html", "-completion.png", "-completion.svg", "-progression.png", "-progression.svg")]
    if out.exists() or any(p.exists() for p in targets):
        raise ValueError("Fresh B44 outputs required; never overwrite")
    source_c, auth_c = authenticated_member(COMPLETION, "subgroups.json", PINS["completion"])
    source_p, auth_p = authenticated_member(PROGRESSION, "metrics.json", PINS["progression"])
    completion, progression = project_completion(source_c), project_progression(source_p)
    report = {"kind": "B44_phase_auc_report", "training_performed": False, "cost_usd": 0,
              "completion": completion, "progression": progression, "phase1_to_phase3": {"status": PENDING, "auc": None},
              "input_authentication": [auth_c, auth_p], "caveats": CAVEATS}
    out.mkdir()
    prefix.parent.mkdir(exist_ok=True)
    sidecar = out / "scores.json"
    sidecar.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for task, rows in (("completion", completion), ("progression", progression)):
        plot(rows, task, Path(str(prefix) + "-" + task))
    relative_sidecar = os.path.relpath(sidecar, prefix.parent)
    figures = "".join(f'<section><h2>{title}</h2><img src="{prefix.name}-{task}.svg" alt="{escape(alt)}"><p><a href="{prefix.name}-{task}.png">Download PNG</a> · <a href="{prefix.name}-{task}.svg">Download SVG</a></p></section>'
                      for task, title, alt in [("completion", "Completion: Phase 1, 2 and 3", "Paired ROC-AUC dots for RF and HGB by pure phase; exact values and support counts in the table below."),
                                               ("progression", "Historical reference only: Phase 1 → 2 and Phase 2 → 3 registration", "Historical registration ROC-AUC, not cross-phase completion forecasts. Phase 1 to later Phase 3 completion is not estimated.")])
    html = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Phase completion and historical registration ROC-AUC</title><style>body{font:17px/1.6 system-ui,sans-serif;color:#172B3A;background:#f4f6f8;margin:0}main{max-width:1200px;margin:auto;padding:28px}h1{font-size:clamp(28px,4vw,42px);line-height:1.15}section{background:white;padding:24px;margin:24px 0;border:1px solid #d8dfe5;border-radius:10px}img{display:block;max-width:100%;height:auto}a{color:#235789}.pending{background:#fff4e5;border-left:5px solid #9a4c00;padding:16px}.table-wrap{overflow:auto}table{border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:10px;border-bottom:1px solid #d8dfe5;white-space:nowrap}th{background:#edf1f4}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}@media(max-width:600px){main{padding:14px}section{padding:14px}img{min-width:0}}</style><main><h1>Trial completion: current scores and historical reference</h1><p>Fixed RF/HGB comparisons from accepted existing development results; no new models were trained. The completion chart predicts each trial’s own outcome. The historical registration chart answers a different question, not cross-phase completion.</p><p class="pending"><strong>' + PENDING + '</strong>. All requested cross-phase completion permutations need the new experiment; no accepted score or zero-valued bar is supplied here.</p>' + figures
    html += '<section><h2>How to read these scores</h2><ul>' + "".join("<li>" + escape(x) + "</li>" for x in CAVEATS) + '</ul></section><section><h2>Exact values and support counts</h2><p>Positive means completed for completion, or observed same-name next-phase registration for progression. Counts within each phase are identical across feature sets. AP and Brier are supplied alongside ROC-AUC; smaller Brier is better.</p>'
    html += _table(completion + progression) + f'<p><a href="{relative_sidecar}">Full-precision scores and provenance JSON</a></p></section><section><h2>Authenticated provenance</h2><p>Both manifests were matched to accepted pinned SHA-256 values, then each metric JSON was matched to its manifest before parsing.</p><pre>' + escape(json.dumps(report["input_authentication"], indent=2)) + '</pre></section></main></html>'
    targets[0].write_text(html)
    manifest = {"kind": "B44_phase_auc_report", "code_sha256": digest(Path(__file__)),
                "input_authentication": report["input_authentication"], "output_sha256": {str(p.relative_to(ROOT)): digest(p) for p in [sidecar] + targets}}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--prefix", type=Path, required=True)
    args = parser.parse_args()
    result = build(args.out, args.prefix)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
