# Drug Trial Predictor

**CIS 5450 final project · submission preview · December 1, 2026**

Jai's [main notebook](notebooks/drug_trial_predictor.ipynb) is the foundation.
Leo and Giannis add historical trial records, dated sponsor evidence, resource
features, and separate completion analyses. The published research history is on
[`leo/giannis-research-archive`](https://github.com/jbajaj6/DrugTrialPredictor/tree/leo/giannis-research-archive).

**Start here:** [Jai's notebook](notebooks/drug_trial_predictor.ipynb) ·
[Leo's code](leo%27s%20code/README.md) · [results and graphs](results/README.md) ·
[evaluation summary](results/EVALUATION.md).

## Objective

Predict outcomes from trial information available near the start of a study.

| Part | Question | Role |
| --- | --- | --- |
| **Jai's notebook** | Will a drug trial finish? Is a reported primary p-value below 0.05? | Main EDA, joins, preprocessing, models, tuning, and statistical comparisons. |
| **Leo/Giannis extension** | How do predictions change with first-public records, sponsor history, earlier phases, and resources? | Historical timing and additional completion comparisons. |

**Completion is not proof that a drug works.** A reported p-value is a limited
registry proxy, not a clinical efficacy verdict.

## Unit of analysis and targets

| Analysis | Row | Outcome | Evaluation |
| --- | --- | --- | --- |
| Jai Q1 | Eligible interventional drug trial | Completed vs. terminated/withdrawn | Saved 2016–2019 test |
| Jai Q2 | Completed trial with a reported primary p-value | Any reported primary p-value below 0.05 | Smaller saved test cohort |
| Leo pooled completion | First-public recorded-drug trial | Confirmed completed vs. stopped | 2016–2019 development validation |
| Leo three-year completion | First-public trial with sufficient follow-up | Completion documented by year three | 2016–2019 development validation |

**These AUCs are not head-to-head improvements.** The cohorts, outcomes, and
evaluation rules differ. Later phase registration, clinical benefit, and
approval are separate questions.

### Row counts

| Dataset | Rows | Use |
| --- | ---: | --- |
| Jai cleaned Q1 | 73,842 | Main completion notebook |
| Jai Q2 posted-p-value subset | 9,030 | Secondary proxy analysis |
| Leo first-public recorded-drug rows | 112,938 | Historical extension base |
| Leo pure Phase 1/2/3 rows | 68,623 | Phase-restricted comparison |

The filters and source snapshots differ. See the [results guide](results/README.md)
for exact run references.

## Data sources

- **Jai:** AACT/ClinicalTrials.gov, with linked NIH, attention, literature,
  ChEMBL, and FDA sources where available. The [audited main README](https://github.com/jbajaj6/DrugTrialPredictor/blob/974ba0463c02e8c35794e4fe6508bd82262a2e4e/README.md)
  gives the full inventory.
- **Leo/Giannis:** pinned ClinicalTrials.gov version history, earlier public
  trial records, SEC facts, and institutional resource data. The
  [code guide](leo%27s%20code/README.md) names the source modules.

Raw and processed data are not in Git. This preview reuses saved, independently
checked results; it did not rerun models.

## Features

| Group | Examples |
| --- | --- |
| Trial design | Phase, planned enrollment, masking, arms, outcomes, eligibility |
| Sponsor history | Previously public completed/stopped trials |
| Earlier phases | Eligible earlier-trial, arm, and reporting summaries |
| Resources | Dated company facts and institutional funding/expense proxies |

Leo's pooled comparisons start with **design + sponsor**, then add earlier-phase
evidence, resources, or both on matched evaluation rows.

## Leakage rules

- Use a trial's **first public record** for its design inputs.
- Keep its eventual status, results, final enrollment, and stopping reason out
  of its own predictors.
- Add earlier-trial evidence only when public before the target checkpoint.
- Fit preprocessing on training rows. Keep the 2024+ final outcome holdout sealed.

Some company identities and annual resource vintages are retrospective
approximations. See [evaluation limits](results/EVALUATION.md).

## Pipeline

```mermaid
flowchart LR
  A[Registry and external sources] --> B[Jai baseline notebook]
  A --> C[Leo first-public historical tables]
  C --> D[Design and sponsor history]
  D --> E[Earlier-phase evidence and resources]
  B --> F[Main notebook findings]
  D --> G[Historical completion comparisons]
  E --> G
  F --> H[Final interpretation]
  G --> H
```

## Running the code

1. Install the inherited root package and dependencies with
   `python3 -m pip install -e . -r requirements.txt`, then
   read [Jai's notebook](notebooks/drug_trial_predictor.ipynb). Its data
   acquisition needs the documented public sources or prepared caches.
2. Follow [Leo's code guide](leo%27s%20code/README.md) for the selected source,
   `PYTHONPATH`, existing frozen tests, and archived replay prerequisites.
3. Open [results](results/README.md) and [evaluation](results/EVALUATION.md)
   before interpreting a score. Model replay needs pinned local data and the
   original approval gates.

No new model job or final-holdout evaluation was run to make this preview.

## Results

| Analysis | Displayed ROC-AUC | Scope |
| --- | ---: | --- |
| Jai Q1, tuned random forest or boosting | **0.681** | Saved main-notebook completion test |
| Jai Q2, tuned random forest | **0.725** | Saved reported-p-value proxy test |
| Leo pooled confirmed completion, design + sponsor RF | **0.683** | Historical development validation |
| Leo pure Phase 1/2/3, three-year completion RF | **0.841** | Different three-year target and restricted cohort |

**Leo's added resource and earlier-phase features did not consistently improve
ranking** in the fixed pooled comparisons. See the matched table and evidence
links in [results](results/README.md).

![Leo's reviewed phase completion comparison](results/phase-auc-2026-11-30-v1-completion.svg)

*Leo/Giannis phase-completion view. Its cohort differs from Jai's test set.*

![Leo's reviewed completion model comparison](results/completion-checkpoint.png)

*Earlier confirmed-completion development comparison: AUC measures ranking;
Brier measures probability error. Open markers are design only, filled markers
add dated sponsor history. This is separate from Jai's test cohort.*

## Anticipated challenges

- **Availability:** an early event may be recorded in a later source revision.
- **Coverage:** missing outcomes, funding, or earlier trials remain unknown.
- **Identity:** matching names do not verify a molecule, company, or indication.

## Milestones

- **Done:** Jai's saved notebook; Leo's accepted pooled development sweep and
  independent numerical reviews; this curated branch preview.
- **Still required:** integrated notebook execution, final rubric review,
  presentation materials, and upload verification.

## Team

Jai, Leo, Giannis, and Samuel. Verify all four on the course submission after
the final upload.
