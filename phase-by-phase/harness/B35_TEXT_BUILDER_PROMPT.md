# B35B: inexpensive first-public text, after independent readiness

Read local AGENTS, skill, execution/recovery/current-state files and frozen
B35 ledger. Launch only after coordinator records independently accepted
STRUCTURED_READY in the same supervisor DB and pins the accepted B35A code,
feature manifest, feature rows, historical text, metadata and model manifest.
Do not infer readiness from tests. Reuse authenticated B33/B35A and their
existing clean files; do not rebuild raw sources, fetch models or APIs, read
results/significance, use paid inference or open 2024+ outcomes.

Own only a new `src/phase_by_phase/completion_text_b35.py`, focused tests,
`harness/B35_TEXT.md` and fresh ignored b35_text* outputs. Do not edit frozen
B33/B35A source, coordinator docs, evaluator evidence or their outputs.
Follow any independent scientific-readiness limitations; do not self-clear
data-auditor concerns. B35A used one SQL engineering repair at launch; B35A
and B35B have one shared total of three targeted repairs. Reconcile latest
handoff before implementation; preserve all exact errors and stop if exhausted.

Scientific task: on exactly the B35A labeled completion trials, compare
design+sponsor+operations versus +first-public text. Reuse baseline and
operations predictions/models if all exact hashes/config/IDs/labels match;
do not wastefully refit accepted models. Also report design+sponsor and
operations estimates from accepted B35A to show the full feature ladder.
All four 2016–2019 years, each pure phase and pooled, logistic and HGB fixed
settings. No choosing best years, post-score vocabulary or parameter search.

Text documents: exactly historical `brief_title`, `brief_summary` and
`eligibility_criteria`, retain field-boundary tokens and deterministic
10,000-character cap per field. Missing text explicit; keep those trials.
No NCT/sponsor/drug keys appended, no result documents. Natural names in the
original public prose are not a new-drug-disjoint claim. Prediction checkpoint
is first public registration, not necessarily trial start or sponsor-internal
knowledge; disclose late-registration/possible narrative-result caveats.

Train-only TF-IDF unigram/bigram, max20,000 features, min_df5, then randomized
SVD32 seed42; reduce dimension only if training rank requires it, document
the deterministic fallback and zero-vocabulary behavior. Fit the vocabulary,
IDF and SVD on that cell's training rows only, never all targets/validation.
Transform validation without fit. Save vectorizer/SVD plus exact training
keys/document hashes and dense train/valid representation caches per cell,
authenticated/resumable. Reuse each cell's representation across its two
models. Explicit allowlist of numeric SVD components + accepted structured
features; exclude labels, dates/IDs and lineage from preprocessing.

Use existing unweighted logisticC1 and HGB200/lr.05/15leaves/minleaf20/l2=1,
seed42/no early stopping, two CPU threads. Train-only numeric imputation,
scaling/categoryencoding; no whole-dataset feature statistics. Budget ≤2GiB
where controlled and stage serially to avoid a giant dense text matrix.
No modern pretrained embeddings, MeMo, LLM extraction or efficacy grading.

Run focused synthetic tests first (validation-only token absent vocabulary,
SVD training keys, missing text, order/key mismatch, source pin tampering,
own-future version isolation, actual Boolean/mixed-type fit). Pilot fixed
2016 Phase3 then full supported cells; preserve original failed output and
reuse verified cells. Save fitted models, per-NCT matched predictions,
AUC/AP for completion/stopping, Brier/logloss/calibration, per-phase/year
coverage/unknown/no-arm/text-missing subgroups, 200-draw sponsor-cluster
paired percentile uncertainty (pointwise, development-adaptive, not corrected
for repeated comparisons). No AUC-as-accuracy, efficacy or final-test claim.

Run commands yourself, inspect outputs, focused/full/harness tests. Record
exact commands/exits/times, frozen settings/input/output/code hashes, repair
count, any interrupted checks, examples and observed model results in the
handoff. An independent evaluator will inspect joins/vocabulary timing,
recompute predictions/metrics and review readiness boundaries. Do not claim
acceptance from your own tests or raise the 0.80 aspiration into a promise.
