# Evaluation and limits

## What was checked

| Evidence | Recorded result |
| --- | --- |
| Fixed pooled development sweep | **432 accepted model cells** across core, prior evidence, resources, and combined inputs |
| Independent numerical review | Reloaded saved models, predictions, keys, labels, hashes, and metrics |
| Focused current-source suite | **247 passed** at the final recorded checkpoint |
| Last recorded whole suite | **978 passed, two known B35 failures**; not a whole-suite pass |
| Final outcome holdout | **Sealed**; no Leo/Giannis final-test result |

Full evidence: [B50 independent evaluation](https://github.com/jbajaj6/DrugTrialPredictor/blob/169212a0e85c702816b5faff010aa2bde79511d6/phase-by-phase/harness/B50_ALL_TRIALS_EVALUATION.md),
[run ledger](https://github.com/jbajaj6/DrugTrialPredictor/blob/169212a0e85c702816b5faff010aa2bde79511d6/phase-by-phase/harness/TASK_LEDGER.md),
and [historical source decisions](https://github.com/jbajaj6/DrugTrialPredictor/blob/169212a0e85c702816b5faff010aa2bde79511d6/phase-by-phase/HISTORICAL_DATA_DECISIONS.md).

## What the results do not establish

- **No direct Jai-versus-Leo gain:** populations, targets, and splits differ.
- **No clinical efficacy claim:** completion and a small-p-value proxy do not
  adjudicate benefit.
- **No proven historical identity:** company and drug-name matches can be
  retrospective or ambiguous; annual resource vintages may be revised.
- **No final-test claim:** development comparisons were inspected; the sealed
  holdout cannot be used to select a favorable model.

B35 operations/text and unaccepted B54/B55 drafts are outside this curated
result set. The [archive branch](https://github.com/jbajaj6/DrugTrialPredictor/tree/leo/giannis-research-archive)
retains the published B35 history. Uncommitted B54/B55 drafts remain in the
separate local research worktree; none is a final submission claim.
