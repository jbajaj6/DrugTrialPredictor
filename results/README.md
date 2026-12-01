# Results and graphs

**Read each row within its own target and cohort.** Jai's test set and Leo's
historical development sets differ. The 2024+ final outcome holdout is sealed.

## Main notebook and historical extension

| Source | Outcome | ROC-AUC | Status |
| --- | --- | ---: | --- |
| [Jai's notebook](../notebooks/drug_trial_predictor.ipynb) | Completion, tuned RF/boosting | **0.681** | Saved 2016–2019 test output |
| [Jai's notebook](../notebooks/drug_trial_predictor.ipynb) | Reported primary-p-value proxy, tuned RF | **0.725** | Saved smaller test output |
| [Leo B48/B50](EVALUATION.md) | Confirmed completion, broad design + sponsor RF | **0.683** | Accepted development validation |
| [Leo B48/B50](EVALUATION.md) | Three-year completion, pure Phase 1/2/3 RF | **0.841** | Accepted development validation; different outcome |

## Matched Leo three-year comparisons

ROC-AUC on the same evaluation rows **within each column**:

| Inputs | Broad RF | Broad boosting | Pure Phase 1/2/3 RF | Pure boosting |
| --- | ---: | ---: | ---: | ---: |
| Design + sponsor history | .7881 | .7854 | .8412 | .8411 |
| + earlier-phase evidence | .7871 | .7858 | .8409 | .8406 |
| + resources instead | .7843 | .7838 | .8391 | .8405 |
| + resources and earlier evidence | .7833 | .7857 | .8384 | .8409 |

**Finding:** the added groups did not consistently improve ranking in these
fixed development comparisons. Exact results and denominators are in the
[archived all-trials report](https://github.com/jbajaj6/DrugTrialPredictor/blob/169212a0e85c702816b5faff010aa2bde79511d6/phase-by-phase/all-trials/README.md).

## Leo/Giannis graphs

![Reviewed phase-completion comparison](phase-auc-2026-11-30-v1-completion.svg)

*Completion ranking by phase. Source and figure checks: [B44 review](https://github.com/jbajaj6/DrugTrialPredictor/blob/169212a0e85c702816b5faff010aa2bde79511d6/phase-by-phase/harness/B44_INDEPENDENT_EVALUATION.md).*

![Reviewed completion model comparison](completion-checkpoint.png)

*Earlier confirmed-completion development comparison. AUC measures ranking;
Brier measures probability error. Open markers are design only; filled markers
add dated sponsor history. [B37 figure review](https://github.com/jbajaj6/DrugTrialPredictor/blob/169212a0e85c702816b5faff010aa2bde79511d6/phase-by-phase/harness/B37_INDEPENDENT_EVALUATION.md).*

See [evaluation](EVALUATION.md) for evidence and interpretation limits.
