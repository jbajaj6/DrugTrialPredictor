"""Build two static, source-grounded model explainers for the presentation."""
from __future__ import annotations

from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
INK = "#17354A"
TEAL = "#087F70"
MUTED = "#587080"
GRID = "#D9E4E8"
LIGHT = "#F0F7F5"
BLUE = "#32658D"
AMBER = "#B9652E"


def text(x, y, value, size=20, weight=400, color=INK, anchor="start"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" '
            f'font-family="Arial,Helvetica,sans-serif" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(value)}</text>')


def line(x1, y1, x2, y2, color=GRID, width=2, dash=""):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"{extra}/>'


def rect(x, y, w, h, fill="#FFFFFF", rx=14, stroke="none", sw=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def base(title, desc):
    return [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="802" viewBox="0 0 1280 802" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>',
        rect(0, 0, 1280, 802, rx=0),
        text(64, 75, "Leo / Giannis · model walkthrough", 19, 700, TEAL),
        text(64, 128, title, 39, 700),
        line(64, 169, 1216, 169),
    ]


def arrow(x1, y, x2):
    return [
        line(x1, y, x2 - 10, y, TEAL, 3),
        f'<path d="M{x2-10} {y-7} L{x2} {y} L{x2-10} {y+7}" fill="none" stroke="{TEAL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
    ]


def tree(cx, top, scale=1):
    # Abstract tree silhouettes: intentionally no split variable or vote.
    h, w = 56 * scale, 30 * scale
    return [
        line(cx, top, cx, top + h * .42, BLUE, 2.5),
        line(cx, top + h * .42, cx - w, top + h * .70, BLUE, 2.5),
        line(cx, top + h * .42, cx + w, top + h * .70, BLUE, 2.5),
        line(cx - w, top + h * .70, cx - w - 13 * scale, top + h, BLUE, 2.5),
        line(cx - w, top + h * .70, cx - w + 13 * scale, top + h, BLUE, 2.5),
        line(cx + w, top + h * .70, cx + w - 13 * scale, top + h, BLUE, 2.5),
        line(cx + w, top + h * .70, cx + w + 13 * scale, top + h, BLUE, 2.5),
        f'<circle cx="{cx}" cy="{top}" r="{7*scale}" fill="{BLUE}"/>',
    ]


def forest_explainer():
    p = base("How the random forest makes a forecast",
             "Schematic of the accepted historical Leo and Giannis pure-phase trial-completion random forest. First-public design and earlier sponsor history enter a train-only preprocessing pipeline; 1,000 trees average their completion probabilities. Tree branches shown are illustrative and not extracted from the fitted model.")
    p += [text(64, 202, "Historical completion run · pure Phase 1, 2, and 3 · 2016–2019 development validation", 19, 400, MUTED)]
    # Input lane
    p += [rect(64, 251, 308, 251, "#F2F6F7"),
          text(88, 292, "Earlier visible inputs", 24, 700),
          line(88, 308, 348, 308),
          text(88, 346, "First-public trial design", 19, 700),
          text(88, 376, "Phase, arms, planned enrollment…", 17, 400, MUTED),
          text(88, 424, "Dated sponsor history", 19, 700),
          text(88, 454, "Prior finished trials and stop rate", 17, 400, MUTED)]
    p += arrow(389, 376, 444)
    # Forest lane
    p += [rect(458, 251, 402, 251, "#F2F6F7"),
          text(482, 292, "1,000 decision trees", 24, 700),
          text(482, 321, "Different sampled rows and feature subsets", 17, 400, MUTED)]
    for x in [545, 660, 775]:
        p += tree(x, 355, .9)
    p += [text(660, 471, "Representative silhouettes · no actual paths or votes shown", 14, 400, MUTED, "middle")]
    p += arrow(876, 376, 929)
    # Output lane
    p += [rect(943, 251, 273, 251, LIGHT),
          text(967, 292, "One trial forecast", 24, 700),
          text(967, 344, "Average tree probabilities", 18, 400),
          text(967, 385, "P(completion)", 28, 700, TEAL),
          text(967, 429, "Then compare with later", 17, 400, MUTED),
          text(967, 456, "observed status", 17, 400, MUTED)]
    p += [text(64, 562, "What this saved run achieved", 24, 700),
          line(64, 579, 1216, 579),
          text(64, 624, "Design only", 19),
          text(277, 624, "0.676", 30, 700, INK)]
    p += arrow(402, 614, 459)
    p += [text(480, 624, "+ sponsor history", 19),
          text(723, 624, "0.685", 30, 700, TEAL),
          text(869, 624, "ROC-AUC", 18, 700, MUTED),
          text(64, 674, "12,324 confirmed completed/stopped validation trials · same rows in both comparisons", 18, 400, MUTED),
          rect(64, 705, 1152, 62, LIGHT, 11),
          text(85, 745, "AUC ranks pairs of trials; it is not percent correct or an individual completion probability.", 17, 400)]
    p += [text(64, 790, "Source: accepted B48 reference/pure123 saved predictions · RF settings: 1,000 trees, min leaf 5, √feature candidates.", 12, 400, MUTED), "</svg>"]
    return "\n".join(p) + "\n"


def step(x, w, head, rows, fill="#F2F6F7"):
    p = [rect(x, 250, w, 194, fill),
         text(x + 19, 285, head, 19, 700)]
    for i, row in enumerate(rows):
        p += [text(x + 19, 326 + i*28, row, 15, 400, MUTED)]
    return p


def jai_walkthrough():
    p = base("One Jai benchmark run, end to end",
             "Jai benchmark workflow from AACT data through cohort selection, training-only preprocessing, chronological split, gradient boosting comparison, and matched sponsor-history ablation. Distinct from historical Leo and Giannis rolling evaluation.")
    p += [text(64, 202, "Completion question · confirmed completed vs terminated or withdrawn", 19, 400, MUTED)]
    p += step(64, 210, "Trial records", ["AACT relational tables", "95,726 status rows", "one row per trial"])
    p += arrow(280, 350, 305)
    p += step(319, 210, "Cohort", ["Registration no later", "than 90 days after start", "73,842 retained"])
    p += arrow(535, 350, 560)
    p += step(574, 210, "Features", ["45 design inputs", "+ 3 sponsor-history", "train-only preprocessing"])
    p += arrow(790, 350, 815)
    p += step(829, 387, "Chronological evaluation", ["Choose: fit 2005–12; validate 2013–15", "Final fit: starts 2005–2015", "Test: starts 2016–2019 · n=22,078"], LIGHT)
    p += [text(64, 492, "Matched sponsor-history ablation", 25, 700),
          text(64, 525, "Same test trials · default gradient boosting · ROC-AUC", 18, 400, MUTED),
          line(64, 546, 1216, 546),
          rect(64, 576, 536, 98, "#F2F6F7", 12),
          text(86, 610, "Design only", 18, 700),
          text(86, 653, "0.656", 35, 700, INK)]
    p += arrow(616, 623, 674)
    p += [rect(690, 576, 526, 98, LIGHT, 12),
          text(713, 610, "Design + sponsor history", 18, 700),
          text(713, 653, "0.681", 35, 700, TEAL),
          text(64, 719, "Paired gain: +0.025 AUC · 95% paired interval +0.021 to +0.030", 19, 700, TEAL),
          text(64, 751, "This is Jai’s benchmark. The historical Leo/Giannis run uses first-public versions and rolling folds.", 16, 400, MUTED),
          text(64, 782, "Sources: Jai notebook cells 4, 6, 8, 46, 78; dtp/models.py and config.py · no new fit.", 12, 400, MUTED),
          "</svg>"]
    return "\n".join(p) + "\n"


def main():
    outputs = {
        "leo-giannis-random-forest-workflow.svg": forest_explainer(),
        "jai-benchmark-run-walkthrough.svg": jai_walkthrough(),
    }
    for name, value in outputs.items():
        (OUT / name).write_text(value)
    print("\n".join(outputs))


if __name__ == "__main__":
    main()
