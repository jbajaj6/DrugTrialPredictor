"""Compact descriptive EDA from authenticated development artifacts; no fitting."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import duckdb

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed"
OUT = ROOT / "visualizations"
KEY = ["nct_id", "first_public_nct_version", "first_public_date"]
PHASES = ["PHASE1", "PHASE2", "PHASE3"]
GROUPS = ["Industry", "NIH-matched nonindustry", "Other / unmatched"]
COLORS = ["#16705D", "#315E9F", "#A75E38"]
ASSET = "b49_sec_signedlog1p_Assets"
NIH = "b49_inst_nih_funding_usd_signedlog1p"


def verified(folder: str, filename: str, columns=None) -> pd.DataFrame:
    directory = DATA / folder
    manifest = json.loads((directory / "manifest.json").read_text())
    expected = manifest["output_sha256"][filename]
    path = directory / filename
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f"Source hash mismatch: {path}")
    return pd.read_parquet(path, columns=columns)


def style():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.labelcolor": "#344553", "text.color": "#183342",
                         "axes.edgecolor": "#C7D4D7", "figure.facecolor": "white",
                         "axes.facecolor": "white", "savefig.facecolor": "white"})


def save(fig, name):
    fig.savefig(OUT / f"org-resource-{name}.svg", bbox_inches="tight", pad_inches=.22)
    plt.close(fig)


def bin_resource(frame, value, observed, name):
    available = frame.loc[frame[observed].eq(1), value]
    if available.isna().any() or len(available) < 4:
        raise ValueError(f"Insufficient observed {name} values")
    edges = np.unique(np.quantile(available, [0, .25, .5, .75, 1]))
    if len(edges) != 5:
        raise ValueError(f"{name} quartile boundaries are not distinct")
    frame[name] = pd.cut(frame[value], bins=[-np.inf, *edges[1:4], np.inf],
                         labels=["Q1 smaller", "Q2", "Q3", "Q4 larger"])
    frame.loc[frame[observed].ne(1), name] = np.nan
    return [float(x) for x in edges]


def heatmap(frame, bin_col, target, name, title, min_n=20):
    rows = PHASES if target == "completion" else ["Phase 3 proxy"]
    labels = ["Q1 smaller", "Q2", "Q3", "Q4 larger"]
    values = np.full((len(rows), 4), np.nan)
    counts = np.zeros((len(rows), 4), dtype=int)
    known = frame[frame["label"].notna()].copy()
    for i, phase in enumerate(rows):
        subset = known[known.phase_category.eq(phase)] if target == "completion" else known
        for j, q in enumerate(labels):
            cell = subset[subset[bin_col].eq(q)]
            counts[i, j] = len(cell)
            if len(cell) >= min_n:
                values[i, j] = cell.label.mean() * 100
    fig, ax = plt.subplots(figsize=(7.9, 2.7 if target == "completion" else 1.8))
    palette = plt.colormaps["YlGnBu"].copy()
    palette.set_bad("#E8EFF0")
    ax.imshow(np.ma.masked_invalid(values), cmap=palette, vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(4), labels)
    ax.set_yticks(range(len(rows)), [x.replace("PHASE", "Phase ") for x in rows])
    ax.tick_params(length=0, pad=8)
    for i in range(len(rows)):
        for j in range(4):
            value = values[i, j]
            text = f"{value:.0f}%\nn={counts[i,j]:,}" if np.isfinite(value) else f"n={counts[i,j]:,}\nlow support"
            ax.text(j, i, text, ha="center", va="center", fontsize=9,
                    color="white" if np.isfinite(value) and value > 53 else "#183342")
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlim(-.5, 3.5)
    ax.set_ylim(len(rows)-.5, -.5)
    fig.tight_layout()
    save(fig, name)
    return {"counts": counts.tolist(), "rates_pct": [[None if not np.isfinite(v) else round(float(v), 2) for v in row] for row in values]}


def main():
    style()
    feature = verified("b48_data_full_2026-11-30_v3", "feature_rows.parquet",
                       KEY + ["lead_sponsor_class", "phase_category"])
    resource = verified("b49_resources_full_2026-11-30_v1", "exact_probable_features.parquet",
                        KEY + ["b49_sec_observed_Assets", ASSET,
                               "b49_inst_nih_funding_usd_observed", NIH])
    if feature.duplicated(KEY).any() or resource.duplicated(KEY).any():
        raise ValueError("Duplicate resource or feature keys")
    # DuckDB performs the large exact-key join; pandas handles the compact plot tables.
    con = duckdb.connect(database=":memory:")
    con.register("feature", feature); con.register("resource", resource)
    full = con.execute("SELECT * FROM feature JOIN resource USING (nct_id, first_public_nct_version, first_public_date)").df()
    if len(full) != 112938:
        raise ValueError("B48/B49 cohort mismatch")
    full["group"] = "Other / unmatched"
    full.loc[full.b49_inst_nih_funding_usd_observed.eq(1) & full.lead_sponsor_class.ne("INDUSTRY"), "group"] = "NIH-matched nonindustry"
    full.loc[full.lead_sponsor_class.eq("INDUSTRY"), "group"] = "Industry"
    asset_edges = bin_resource(full, ASSET, "b49_sec_observed_Assets", "asset_quartile")
    nih_edges = bin_resource(full, NIH, "b49_inst_nih_funding_usd_observed", "nih_quartile")

    predictions = verified("b48_reference_all_core_models_2026-11-30_v1",
                           "validation_predictions.parquet")
    predictions = predictions[(predictions.model == "random_forest") &
                              (predictions.feature_group == "design+sponsor")]
    if predictions.duplicated(KEY).any() or len(predictions) != 20126:
        raise ValueError("Completion prediction support changed")
    con.register("prediction", predictions[KEY + ["phase_category", "label"]])
    con.register("resource_view", full.drop(columns="phase_category"))
    completion = con.execute("SELECT * FROM prediction JOIN resource_view USING (nct_id, first_public_nct_version, first_public_date)").df()
    if len(completion) != 20126:
        raise ValueError("Completion join lost rows")
    if completion.label.isna().any():
        raise ValueError("Unknown entered confirmed-completion analysis")

    proxy = verified("b22_full_2026-11-27_v1", "all_target_labels.parquet",
                     ["nct_id", "target_checkpoint", "target_first_public_version", "proxy_label"])
    proxy = proxy.rename(columns={"target_checkpoint": "first_public_date",
                                  "target_first_public_version": "first_public_nct_version",
                                  "proxy_label": "label"})
    proxy.first_public_date = pd.to_datetime(proxy.first_public_date)
    if proxy.duplicated(KEY).any() or len(proxy) != 19576:
        raise ValueError("Phase 3 proxy support changed")
    con.register("proxy", proxy)
    con.unregister("resource_view"); con.register("resource_view", full)
    significance = con.execute("SELECT * FROM proxy JOIN resource_view USING (nct_id, first_public_nct_version, first_public_date)").df()
    if len(significance) != len(proxy) or not significance.phase_category.eq("PHASE3").all():
        raise ValueError("Phase 3 exact-key join failed")

    fig, ax = plt.subplots(figsize=(8, 3.5))
    summary = {}
    for i, group in enumerate(GROUPS):
        vals = []
        for phase in PHASES:
            cell = completion[(completion.group == group) & (completion.phase_category == phase)]
            vals.append({"n": len(cell), "rate": float(cell.label.mean()) if len(cell) else None})
        summary[group] = vals
        ax.plot([v["rate"]*100 if v["rate"] is not None else np.nan for v in vals],
                np.arange(3)+(i-1)*.16, "o-", color=COLORS[i], lw=1.4, ms=7, label=group)
        for j, v in enumerate(vals):
            if v["n"]: ax.annotate(f"{v['rate']*100:.0f}%  n={v['n']:,}",
                                   (v["rate"]*100, j+(i-1)*.16),
                                   xytext=((-7 if i == 1 else 7), 0),
                                   textcoords="offset points", va="center",
                                   ha=("right" if i == 1 else "left"), fontsize=8)
    ax.set_yticks(range(3), ["Phase 1", "Phase 2", "Phase 3"])
    ax.invert_yaxis(); ax.set_xlim(45, 108); ax.set_xlabel("Confirmed completion among labeled validation trials (%)")
    ax.set_title("Completion by sponsor evidence and phase", loc="left", fontweight="bold", fontsize=13)
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(.5, -.21), frameon=False, fontsize=8)
    ax.grid(axis="x", color="#E3EAEB"); fig.tight_layout(); save(fig, "organization-completion")

    grouped = significance.groupby("group", observed=True).label.agg(["size", "count", "sum"]).reindex(GROUPS)
    fig, ax = plt.subplots(figsize=(8, 2.7))
    y = np.arange(3); ax.barh(y, grouped["size"], color="#E8EFF0", label="Unknown proxy")
    ax.barh(y, grouped["count"], color=COLORS, label="Determinate proxy")
    for i, (_, row) in enumerate(grouped.iterrows()):
        ax.text(row["size"]+130, i, f"{int(row['count']):,} known / {int(row['size']):,} targets", va="center", fontsize=9)
    ax.set_yticks(y, GROUPS); ax.invert_yaxis(); ax.set_xlim(0, max(grouped["size"])*1.45)
    ax.set_xlabel("Phase 3 target trials"); ax.set_title("Reported primary p-value proxy: evidence is sparse", loc="left", fontweight="bold", fontsize=13)
    ax.spines["bottom"].set_visible(False); fig.tight_layout(); save(fig, "organization-significance-support")

    maps = {}
    for resource_name, column, title in [
        ("assets", "asset_quartile", "SEC assets"),
        ("nih", "nih_quartile", "NIH funding received")]:
        maps[f"{resource_name}_completion"] = heatmap(completion, column, "completion",
            f"{resource_name}-completion", f"Confirmed completion by phase × {title} quartile")
        maps[f"{resource_name}_significance"] = heatmap(significance, column, "significance",
            f"{resource_name}-significance", f"Reported p-value proxy by {title} quartile", min_n=10)

    evidence = {"completion_validation_n": len(completion), "phase3_proxy_targets": len(significance),
                "phase3_proxy_determinate": int(significance.label.notna().sum()),
                "phase3_proxy_positive": int(significance.label.eq(1).sum()),
                "organization_completion": summary,
                "organization_proxy_support": grouped.fillna(0).astype(int).to_dict("index"),
                "quartile_edges_signedlog": {"assets": asset_edges, "nih_funding": nih_edges},
                "heatmaps": maps,
                "source_note": "B49 SEC values use retrospective current identity; NIH annual policy uses revised historical downloads, not original vintages. Observational association only."}
    (OUT / "org-resource-eda-data.json").write_text(json.dumps(evidence, indent=2) + "\n")
    cards = [("organization-completion", "Who completes?"),
             ("organization-significance-support", "How much significance evidence exists?"),
             ("assets-completion", "Company size and completion"),
             ("nih-completion", "NIH funding and completion"),
             ("assets-significance", "Company size and reported p-values"),
             ("nih-significance", "NIH funding and reported p-values")]
    html = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Organization and resource EDA</title><style>body{font:16px/1.5 system-ui,sans-serif;color:#183342;background:#F4F8F8;margin:0}main{max-width:1100px;margin:auto;padding:32px 18px 70px}h1{font-size:clamp(2rem,5vw,3.5rem);line-height:1.08;margin:.2em 0}p{max-width:850px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,470px),1fr));gap:16px;margin-top:26px}.card{background:white;border:1px solid #DCE6E7;border-radius:14px;padding:16px}.card img{width:100%;height:auto}.card h2{font-size:1.15rem;margin:0 0 8px}.note{background:#DFECEB;border-left:4px solid #16705D;padding:14px 18px;margin:22px 0}small{color:#48606B}</style><main><h1>Who has the evidence to complete?</h1><p>Exploratory views from Leo/Giannis development data. Completion and reported primary p-values answer different questions; unknown p-value proxies stay unknown.</p><div class="note"><strong>Read the denominators.</strong> Completion uses 20,126 labeled 2016–19 validation trials. The narrow Phase 3 significance proxy is determinate for only 297 of 19,576 targets. Small heatmap cells are marked low support.</div><div class="grid">'
    html += ''.join(f'<section class="card"><h2>{title}</h2><img src="org-resource-{name}.svg" alt="{title}; see data JSON for exact values"></section>' for name,title in cards)
    html += '</div><p><small>Heatmap percentages use only labeled trials; each cell shows its n. Significance cells below n=10 are suppressed, and even visible rates are too sparse for strong conclusions. “Industry” is a registry sponsor class, not a verified private-company classification. NIH-matched nonindustry is a funding-match proxy, not every institution. Assets are SEC issuer assets, not trial budgets. NIH funding is received awards, not hospital finances or a university ranking. Matched identity and revised annual source vintage limit historical claims. Observed differences are descriptive and do not establish that organization type or resources cause completion or a significant result. <a href="org-resource-eda-data.json">Exact chart values</a> · <a href="code/build_organization_resource_eda.py">Local source code</a>.</small></p></main></html>'
    (OUT / "organization-resource-eda.html").write_text(html)
    print(json.dumps({"completion_n": len(completion), "proxy_known": evidence["phase3_proxy_determinate"], "charts": len(cards)}))


if __name__ == "__main__": main()
