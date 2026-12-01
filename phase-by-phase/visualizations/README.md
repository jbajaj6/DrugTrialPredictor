# Visualizations

Use this page to find the **code that makes a figure**, the displayed file,
and the evidence behind it. New standalone figure builders are grouped in
[`code/`](code/). Existing generators in `src/phase_by_phase/` stay at their
original audited paths. Rendered HTML, SVG, PNG, and small JSON companions
remain in this folder because existing README links, evaluations, and saved
commands point here. The final combined repository can package selected figures
into a separate delivery folder after this extension cleanup is reviewed.

| Figure or page | Generator | Output | Input / review |
| --- | --- | --- | --- |
| Phase completion questions | [`build_phase_completion_pair.py`](code/build_phase_completion_pair.py) | Local preview: `leo-giannis-completion-questions.html` and two phase SVGs | Accepted B48 saved predictions; descriptive visualization only |
| Organization and resource EDA | [`build_organization_resource_eda.py`](code/build_organization_resource_eda.py) | Local preview: `organization-resource-eda.html` and `org-resource-*.svg` | Authenticated local development artifacts; chart builder checks input hashes |
| Model workflow explainers | [`build_model_explainers.py`](code/build_model_explainers.py) | Local preview: `leo-giannis-random-forest-workflow.svg` and `jai-benchmark-run-walkthrough.svg` | Schematics, not plots of fitted tree paths |
| Phase AUC page | [`phase_auc_report_b44.py`](../src/phase_by_phase/phase_auc_report_b44.py) | [page](phase-auc-2026-11-30-v1.html), completion and progression SVG/PNG | [B44 figure evaluation](../harness/B44_INDEPENDENT_EVALUATION.md) |
| Resource expansion | [`resource_report_b43.py`](../src/phase_by_phase/resource_report_b43.py) | [page](resource-expansion-2026-11-30.html), [data](resource-expansion-2026-11-30.json) | [B43 report evaluation](../harness/B43_REPORT_EVALUATION.md) |
| Trial text examples | [`text_examples_b42.py`](../src/phase_by_phase/text_examples_b42.py) | [reviewed page](trial-text-examples-v2.html) | [B42 evaluation](../harness/B42_INDEPENDENT_EVALUATION.md) |
| Earlier checkpoint figures | [`checkpoint_report_b37.py`](../src/phase_by_phase/checkpoint_report_b37.py) | [completion](completion-checkpoint.png), [progression](progression-checkpoint.png) | [B37 evaluation](../harness/B37_INDEPENDENT_EVALUATION.md) |

The new `code/` scripts keep output in `visualizations/` and do **not** fit
models. The first three rows are presentation builders; their generated
previews are local and are not included in this organization commit. Inspect
their source and output before treating them as final submission figures.
Other HTML pages and source previews in this folder are exploratory or
presentation aids; the [results index](../results/README.md) is the authority
for accepted numerical claims.
