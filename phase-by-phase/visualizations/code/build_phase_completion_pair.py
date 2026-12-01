"""Render two descriptive B48 phase-slice charts from accepted saved predictions.

No model fitting and no final-holdout access. Run from phase-by-phase with:
    ../.venv/bin/python visualizations/code/build_phase_completion_pair.py
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import roc_auc_score


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "visualizations"
PROCESSED = ROOT / "data" / "processed"
KEYS = ["nct_id", "first_public_nct_version", "first_public_date", "year"]
PHASES = ["PHASE1", "PHASE2", "PHASE3"]
CONFIGS = {
    "three_year": {
        "folder": "b48_three_year_pure123_core_models_2026-11-30_v1",
        "file": "leo-giannis-three-year-by-phase.svg",
        "title": "Will this trial finish within three years?",
        "subtitle": "Documented completion by the third calendar-year anniversary",
        "insight": "The saved model ranks Phase 1 most clearly; Phase 3 remains harder.",
        "note": "A mature trial with no completion documented by year three is negative for this horizon, not proof of eventual failure.",
    },
    "reference": {
        "folder": "b48_reference_pure123_core_models_2026-11-30_v1",
        "file": "leo-giannis-general-completion-by-phase.svg",
        "title": "Will this trial complete?",
        "subtitle": "Confirmed completed versus terminated or withdrawn",
        "insight": "Sponsor history helps most in Phase 2 and Phase 3, but ranking remains moderate.",
        "note": "Only confirmed completed or stopped trials enter this chart. Unknown outcomes remain unknown.",
    },
}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def escaped(value: object) -> str:
    return html.escape(str(value), quote=True)


def load(outcome: str) -> dict:
    config = CONFIGS[outcome]
    directory = PROCESSED / config["folder"]
    manifest = json.loads((directory / "manifest.json").read_text())
    source = directory / "validation_predictions.parquet"
    actual_hash = digest(source)
    assert manifest["kind"] == "B48_models"
    assert manifest["model_cohort"] == "pure123"
    assert manifest["actual_fits"] == 24
    assert manifest["output_sha256"]["validation_predictions.parquet"] == actual_hash

    frame = pd.read_parquet(source)
    frame = frame.loc[
        frame["outcome"].eq(outcome)
        & frame["model"].eq("random_forest")
        & frame["feature_group"].isin(["design", "design+sponsor"])
    ].copy()
    assert set(frame["year"]) == {2016, 2017, 2018, 2019}
    assert set(frame["phase_category"]) == set(PHASES)
    assert frame["label"].notna().all()
    assert frame["probability"].between(0, 1).all()
    assert not frame.duplicated(KEYS + ["feature_group"]).any()

    groups = {}
    for phase in PHASES + ["pooled"]:
        rows = frame if phase == "pooled" else frame.loc[frame["phase_category"].eq(phase)]
        base = rows.loc[rows["feature_group"].eq("design")].sort_values(KEYS)
        added = rows.loc[rows["feature_group"].eq("design+sponsor")].sort_values(KEYS)
        assert len(base) == len(added) and len(base) > 0
        assert base[KEYS].reset_index(drop=True).equals(added[KEYS].reset_index(drop=True))
        assert base["label"].reset_index(drop=True).equals(added["label"].reset_index(drop=True))
        assert base["label"].nunique() == 2
        groups[phase] = {
            "n": len(base),
            "completed": int(base["label"].sum()),
            "design_auc": float(roc_auc_score(base["label"], base["probability"])),
            "sponsor_auc": float(roc_auc_score(added["label"], added["probability"])),
        }
    return {
        "outcome": outcome,
        "source": str(source.relative_to(ROOT)),
        "source_sha256": actual_hash,
        "source_manifest_sha256": digest(directory / "manifest.json"),
        "years": [2016, 2017, 2018, 2019],
        "model": "random_forest",
        "groups": groups,
    }


def render_svg(data: dict) -> str:
    config = CONFIGS[data["outcome"]]
    navy, teal, muted, line = "#17354A", "#087F70", "#587080", "#D9E4E8"
    white, pale, amber = "#FFFFFF", "#F0F7F5", "#C5672F"
    x0, x1 = 355, 991
    scale = lambda v: x0 + (v - 0.5) / 0.4 * (x1 - x0)
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="802" viewBox="0 0 1280 802" role="img" aria-labelledby="chart-title chart-desc">',
        f'<title id="chart-title">{escaped(config["title"])}</title>',
        f'<desc id="chart-desc">Horizontal AUC dot plot comparing design-only with design plus prior sponsor history on the same 2016–2019 validation trials for each pure phase. {escaped(config["note"])}</desc>',
        f'<rect width="1280" height="802" fill="{white}"/>',
        f'<text x="64" y="75" font-family="Arial,sans-serif" font-size="19" font-weight="700" fill="{teal}">Leo / Giannis · historical trial forecasts</text>',
        f'<text x="64" y="130" font-family="Arial,sans-serif" font-size="39" font-weight="700" fill="{navy}">{escaped(config["title"])}</text>',
        f'<text x="64" y="168" font-family="Arial,sans-serif" font-size="20" fill="{muted}">{escaped(config["subtitle"])}</text>',
        f'<line x1="64" x2="1216" y1="202" y2="202" stroke="{line}" stroke-width="2"/>',
        f'<circle cx="72" cy="242" r="7" fill="{white}" stroke="{navy}" stroke-width="3"/>',
        f'<text x="90" y="249" font-family="Arial,sans-serif" font-size="17" fill="{navy}">Design only</text>',
        f'<circle cx="260" cy="242" r="7" fill="{teal}"/>',
        f'<text x="278" y="249" font-family="Arial,sans-serif" font-size="17" fill="{navy}">+ earlier sponsor history</text>',
        f'<text x="1004" y="248" font-family="Arial,sans-serif" font-size="16" font-weight="700" fill="{muted}">AUC, design → + sponsor</text>',
    ]
    for tick in [0.5, 0.6, 0.7, 0.8, 0.9]:
        x = scale(tick)
        parts += [
            f'<line x1="{x:.1f}" x2="{x:.1f}" y1="286" y2="564" stroke="{line}" stroke-width="1.5"/>',
            f'<text x="{x:.1f}" y="593" text-anchor="middle" font-family="Arial,sans-serif" font-size="16" fill="{muted}">{tick:.1f}</text>',
        ]
    parts += [f'<text x="{(x0+x1)/2:.1f}" y="625" text-anchor="middle" font-family="Arial,sans-serif" font-size="16" fill="{muted}">ROC-AUC · 0.50 = chance ranking</text>']
    for i, phase in enumerate(PHASES):
        y = 336 + 103 * i
        g = data["groups"][phase]
        x_design, x_sponsor = scale(g["design_auc"]), scale(g["sponsor_auc"])
        label = phase.replace("PHASE", "Phase ")
        parts += [
            f'<text x="64" y="{y-3}" font-family="Arial,sans-serif" font-size="25" font-weight="700" fill="{navy}">{label}</text>',
            f'<text x="64" y="{y+25}" font-family="Arial,sans-serif" font-size="16" fill="{muted}">n = {g["n"]:,} labeled trials</text>',
            f'<line x1="{x_design:.1f}" x2="{x_sponsor:.1f}" y1="{y}" y2="{y}" stroke="{teal}" stroke-width="5" stroke-linecap="round"/>',
            f'<circle cx="{x_design:.1f}" cy="{y}" r="10" fill="{white}" stroke="{navy}" stroke-width="3.5"/>',
            f'<circle cx="{x_sponsor:.1f}" cy="{y}" r="9" fill="{teal}" stroke="{white}" stroke-width="2"/>',
            f'<text x="1004" y="{y+7}" font-family="Arial,sans-serif" font-size="22" font-weight="700" fill="{navy}">{g["design_auc"]:.3f} → <tspan fill="{teal}">{g["sponsor_auc"]:.3f}</tspan></text>',
        ]
    pooled = data["groups"]["pooled"]
    parts += [
        f'<rect x="64" y="652" width="1152" height="62" rx="11" fill="{pale}"/>',
        f'<text x="85" y="691" font-family="Arial,sans-serif" font-size="19" font-weight="700" fill="{navy}">All three phases · n = {pooled["n"]:,}</text>',
        f'<text x="575" y="691" font-family="Arial,sans-serif" font-size="19" fill="{navy}">Pooled AUC: {pooled["design_auc"]:.3f} → <tspan font-weight="700" fill="{teal}">{pooled["sponsor_auc"]:.3f}</tspan></text>',
        f'<text x="64" y="744" font-family="Arial,sans-serif" font-size="14" fill="{navy}">{escaped(config["note"])}</text>',
        f'<text x="64" y="773" font-family="Arial,sans-serif" font-size="13" fill="{muted}">2016–2019 development validation · saved B48 random-forest predictions · AUC measures ranking, not percent correct.</text>',
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


def gallery() -> str:
    return """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Leo / Giannis · completion questions</title>
<style>
  :root { color-scheme: light; --ink:#17354a; --muted:#587080; --teal:#087f70; }
  * { box-sizing:border-box } body { margin:0; background:#eaf1f2; color:var(--ink); font-family:Arial,Helvetica,sans-serif }
  main { max-width:1340px; margin:auto; padding:36px 24px 70px }
  h1 { margin:0 0 8px; font-size:clamp(27px,3vw,42px) }
  .intro { max-width:850px; margin:0 0 32px; color:var(--muted); font-size:18px; line-height:1.5 }
  figure { margin:0 0 28px; background:#fff; box-shadow:0 12px 32px #17354a13; border-radius:16px; overflow:hidden }
  img { display:block; width:100%; height:auto } figcaption { padding:0 5% 28px; font-size:16px; line-height:1.45 }
  .scope { max-width:960px; line-height:1.55; color:var(--muted); font-size:15px }
  @media(max-width:650px){ main{padding:20px 10px} figure{border-radius:5px} figcaption{padding:0 18px 20px} }
</style>
<main><h1>Two ways to ask whether a trial completes</h1>
<p class="intro">The dots are saved model results, split by first-public Phase 1, 2, and 3. Each row compares design information with the same model plus earlier sponsor history on identical validation trials.</p>
<figure><img src="leo-giannis-three-year-by-phase.svg" alt="Three-year documented completion ROC-AUC by phase; design-only and design plus sponsor history shown on one 0.5 to 0.9 scale."><figcaption><strong>Three-year horizon.</strong> A mature trial without documented completion by its third anniversary is negative for this specific question. That does not mean it never completed.</figcaption></figure>
<figure><img src="leo-giannis-general-completion-by-phase.svg" alt="Confirmed completion versus stopping ROC-AUC by phase; design-only and design plus sponsor history shown on the same 0.5 to 0.9 scale."><figcaption><strong>Confirmed status.</strong> Only confirmed completed and terminated or withdrawn trials enter this question; unknown outcomes are excluded.</figcaption></figure>
<p class="scope">Both are 2016–2019 development results. The two questions have different labels and trial sets, so their AUCs are not a head-to-head model comparison. These are phase slices of pooled pure-phase models, not separately fitted phase models or drug-program progression predictions. The 2024+ final holdout remains sealed.</p>
</main></html>
"""


def main() -> None:
    summary = {"kind": "descriptive_phase_slices_from_saved_B48_predictions", "charts": []}
    for outcome in CONFIGS:
        data = load(outcome)
        (OUT / CONFIGS[outcome]["file"]).write_text(render_svg(data))
        summary["charts"].append({"svg": CONFIGS[outcome]["file"], **data})
    (OUT / "leo-giannis-completion-questions.html").write_text(gallery())
    (OUT / "leo-giannis-completion-questions-data.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"charts": [c["svg"] for c in summary["charts"]], "phase_counts": [[c["groups"][p]["n"] for p in PHASES] for c in summary["charts"]]}))


if __name__ == "__main__":
    main()
