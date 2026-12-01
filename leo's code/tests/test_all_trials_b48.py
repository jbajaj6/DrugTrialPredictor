"""Synthetic B48 label/firewall/history/gate and actual fixed-estimator checks."""
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd
import pytest

from phase_by_phase import all_trials_b48 as b


def labels(**changes):
    value = {"nct_id": "A", "first_public_date": "2010-01-01", "original_completion_label_date": "2012-01-01",
             "original_completion_label": 1., "original_reversal_date": None,
             "invalid_completion_date": None, "contradiction_date": None, "known_terminal_at_checkpoint": False}
    value.update(changes)
    return pd.DataFrame([value])


def test_reference_strict_cutoffs_and_unknown_zero_is_assumption():
    x = labels()
    a = b.outcomes_as_of(x, "2012-01-01").iloc[0]
    assert pd.isna(a.reference_label) and a.unknown_zero_label == 0 and a.assumed_zero
    assert a.unknown_zero_reason.startswith("assumed_zero__")
    a = b.outcomes_as_of(x, "2012-01-02").iloc[0]
    assert a.reference_label == 1 and a.unknown_zero_label == 1 and not a.assumed_zero


def test_reference_reversal_at_cutoff_allowed_but_next_day_unknown():
    x = labels(original_reversal_date="2013-01-01")
    assert b.outcomes_as_of(x, "2013-01-01").reference_label.iloc[0] == 1
    assert pd.isna(b.outcomes_as_of(x, "2013-01-02").reference_label.iloc[0])


def test_three_calendar_year_documentation_anniversary_inclusive_maturity_strict():
    x = labels(original_completion_label_date="2013-01-01")
    assert pd.isna(b.outcomes_as_of(x, "2013-01-01").three_year_label.iloc[0])
    assert b.outcomes_as_of(x, "2013-01-02").three_year_label.iloc[0] == 1
    x = labels(original_completion_label_date="2013-01-02")
    assert b.outcomes_as_of(x, "2014-01-01").three_year_label.iloc[0] == 0


def test_leap_day_horizon_clamps_calendar_not_1095_days():
    a = b.outcomes_as_of(labels(first_public_date="2012-02-29", original_completion_label_date="2015-02-28"), "2015-03-01").iloc[0]
    assert a.three_year_horizon == pd.Timestamp("2015-02-28") and a.three_year_label == 1


@pytest.mark.parametrize("field", ["original_reversal_date", "invalid_completion_date", "contradiction_date"])
def test_invalid_or_reopened_by_anniversary_unknown_not_negative(field):
    a = b.outcomes_as_of(labels(**{field: "2013-01-01"}), "2024-01-01").iloc[0]
    assert pd.isna(a.three_year_label)
    assert a.three_year_reason == "invalid_or_reopened_by_anniversary"
    a = b.outcomes_as_of(labels(**{field: "2013-01-02"}), "2024-01-01").iloc[0]
    assert a.three_year_label == 1  # post-anniversary changes cannot rewrite documentation


@pytest.mark.parametrize("status_label", [0., np.nan])
def test_valid_mature_stopped_or_ongoing_three_year_zero_not_failure(status_label):
    a = b.outcomes_as_of(labels(original_completion_label=status_label,
                                 original_completion_label_date=None if pd.isna(status_label) else "2011-01-01"), "2024-01-01").iloc[0]
    assert a.three_year_label == 0
    assert a.three_year_reason == "no_documented_completion_within_three_years"


def test_known_at_checkpoint_never_fresh_success_and_holdout_guard():
    a = b.outcomes_as_of(labels(known_terminal_at_checkpoint=True), "2024-01-01").iloc[0]
    assert pd.isna(a.reference_label) and pd.isna(a.three_year_label) and a.assumed_zero
    with pytest.raises(ValueError, match="holdout"):
        b.outcomes_as_of(labels(), "2024-01-02")


@pytest.fixture
def db():
    with b.b33.connect() as db:
        db.execute("CREATE TABLE targets(nct_id VARCHAR,first_public_nct_version BIGINT,first_public_date DATE)")
        db.execute("CREATE TABLE status_history(nct_id VARCHAR,nct_version BIGINT,post_date DATE,overall_status VARCHAR,completion_date DATE,completion_date_type VARCHAR,completion_date_precision VARCHAR,is_obsolete BOOLEAN,source_file VARCHAR)")
        yield db


def trial(db, nct, events):
    db.execute("INSERT INTO targets VALUES (?,0,DATE '2010-01-15')", [nct])
    db.execute("INSERT INTO status_history VALUES (?,0,DATE '2010-01-15','RECRUITING',NULL,NULL,NULL,false,'synthetic')", [nct])
    for i, event in enumerate(events):
        db.execute("INSERT INTO status_history VALUES (?,?,?,?,?,?,?,?,?)", [nct, i + 1, *event, "synthetic"])


def test_actual_sql_first_terminal_month_guards_and_reversal(db):
    trial(db, "good", [("2011-01-01", "COMPLETED", "2010-02-01", "ACTUAL", "month", False)])
    trial(db, "month_overlap", [("2011-01-01", "COMPLETED", "2010-01-31", "ACTUAL", "month", False)])
    trial(db, "month_not_finished", [("2010-02-15", "COMPLETED", "2010-02-01", "ACTUAL", "month", False)])
    trial(db, "reopened", [("2011-01-01", "TERMINATED", None, None, None, False), ("2012-01-01", "COMPLETED", "2011-11-01", "ACTUAL", "day", False)])
    b.create_labels(db)
    rows = db.execute("SELECT * FROM label_rows").df().set_index("nct_id")
    assert rows.loc["good", "original_completion_label"] == 1
    assert pd.isna(rows.loc["month_overlap", "original_completion_label"])
    assert pd.isna(rows.loc["month_not_finished", "original_completion_label"])
    assert rows.loc["reopened", "original_completion_label"] == 0
    assert rows.loc["reopened", "original_reversal_date"] == pd.Timestamp("2012-01-01")


def test_same_post_date_contradiction_audited_for_three_year(db):
    trial(db, "A", [("2011-01-01", "COMPLETED", "2010-12-01", "ACTUAL", "day", False), ("2011-01-01", "WITHDRAWN", None, None, None, False)])
    b.create_labels(db)
    rows = db.execute("SELECT * FROM label_rows").df()
    assert rows.contradiction_date.iloc[0] == pd.Timestamp("2011-01-01")
    assert pd.isna(b.outcomes_as_of(rows, "2024-01-01").three_year_label.iloc[0])


@pytest.mark.parametrize("terminal", ["COMPLETED", "TERMINATED", "WITHDRAWN"])
@pytest.mark.parametrize("post_date", ["2010-01-14", "2010-01-15"])
def test_actual_sql_any_version_terminal_by_checkpoint_never_fresh_success(db, terminal, post_date):
    trial(db, "A", [(post_date, terminal, None, None, None, False),
                    ("2011-01-01", "COMPLETED", "2010-12-01", "ACTUAL", "day", False)])
    b.create_labels(db)
    rows = db.execute("SELECT * FROM label_rows").df()
    assert len(rows) == 1 and rows.known_terminal_at_checkpoint.iloc[0]
    a = b.outcomes_as_of(rows, "2024-01-01").iloc[0]
    assert pd.isna(a.reference_label) and pd.isna(a.three_year_label)
    assert a.reference_reason == a.three_year_reason == "terminal_already_known_at_checkpoint"
    assert a.unknown_zero_label == 0 and a.assumed_zero
    assert a.unknown_zero_reason == "assumed_zero__terminal_already_known_at_checkpoint"


@pytest.mark.parametrize("status,obsolete", [("WITHDRAWN", True), ("RECRUITING", False), ("ACTIVE_NOT_RECRUITING", False)])
def test_actual_sql_checkpoint_no_terminal_or_obsolete_terminal_not_false_blocked(db, status, obsolete):
    trial(db, "A", [("2010-01-15", status, None, None, None, obsolete),
                    ("2011-01-01", "COMPLETED", "2010-12-01", "ACTUAL", "day", False)])
    b.create_labels(db)
    rows = db.execute("SELECT * FROM label_rows").df()
    assert len(rows) == 1 and not rows.known_terminal_at_checkpoint.iloc[0]
    a = b.outcomes_as_of(rows, "2024-01-01").iloc[0]
    assert a.reference_label == a.three_year_label == a.unknown_zero_label == 1
    assert not a.assumed_zero


@pytest.mark.parametrize("statuses", [("COMPLETED", "WITHDRAWN"), ("WITHDRAWN", "COMPLETED"),
                                      ("COMPLETED", "RECRUITING"), ("RECRUITING", "COMPLETED"),
                                      ("TERMINATED", "ACTIVE_NOT_RECRUITING"), ("RECRUITING", "WITHDRAWN")])
def test_actual_sql_same_day_contradiction_unknown_for_reference_and_three_year(db, statuses):
    events = [("2011-01-01", status, "2010-12-01" if status == "COMPLETED" else None,
               "ACTUAL" if status == "COMPLETED" else None, "day" if status == "COMPLETED" else None, False)
              for status in statuses]
    trial(db, "A", events)
    b.create_labels(db)
    rows = db.execute("SELECT * FROM label_rows").df()
    assert rows.contradiction_date.iloc[0] == pd.Timestamp("2011-01-01")
    a = b.outcomes_as_of(rows, "2024-01-01").iloc[0]
    assert pd.isna(a.reference_label) and pd.isna(a.three_year_label)
    assert a.reference_reason == "contradictory_statuses_same_public_day"
    assert a.unknown_zero_label == 0 and a.assumed_zero
    assert a.unknown_zero_reason == "assumed_zero__contradictory_statuses_same_public_day"


def test_actual_sql_reference_contradiction_cutoff_strict_and_compatible_statuses_allowed(db):
    trial(db, "later_conflict", [("2011-01-01", "COMPLETED", "2010-12-01", "ACTUAL", "day", False),
                                  ("2012-01-01", "COMPLETED", "2010-12-01", "ACTUAL", "day", False),
                                  ("2012-01-01", "RECRUITING", None, None, None, False)])
    trial(db, "compatible_stopped", [("2011-01-01", "WITHDRAWN", None, None, None, False),
                                      ("2011-01-01", "TERMINATED", None, None, None, False)])
    trial(db, "obsolete_conflict", [("2011-01-01", "COMPLETED", "2010-12-01", "ACTUAL", "day", False),
                                    ("2011-01-01", "RECRUITING", None, None, None, True)])
    b.create_labels(db)
    rows = db.execute("SELECT * FROM label_rows").df().set_index("nct_id", drop=False)
    assert b.outcomes_as_of(rows.loc[["later_conflict"]], "2012-01-01").reference_label.iloc[0] == 1
    assert pd.isna(b.outcomes_as_of(rows.loc[["later_conflict"]], "2012-01-02").reference_label.iloc[0])
    for nct, expected in [("compatible_stopped", 0), ("obsolete_conflict", 1)]:
        a = b.outcomes_as_of(rows.loc[[nct]], "2024-01-01").iloc[0]
        assert pd.isna(a.contradiction_date) and a.reference_label == expected and not a.assumed_zero


def test_actual_status_projection_refuses_2024plus_and_other_ncts(db, tmp_path):
    db.execute("INSERT INTO targets VALUES ('A',0,DATE '2010-01-01')")
    rows = pd.DataFrame({"nct_id": ["A", "A", "A", "OTHER"], "nct_version": [0, 1, 2, 0],
        "last_update_post_date": pd.to_datetime(["2010-01-01", "2023-12-31", "2024-01-01", "2020-01-01"]),
        "overall_status": ["RECRUITING", "TERMINATED", "SEALED_NOT_PROJECTED", "OUT_OF_SCOPE"],
        "completion_date": pd.to_datetime([None] * 4), "completion_date_type": [None] * 4,
        "completion_date_precision": [None] * 4, "is_obsolete": [False] * 4})
    path = tmp_path / "synthetic_core.parquet"
    rows.to_parquet(path, index=False)
    assert b.project_status_part(db, path) == 0
    assert db.execute("SELECT overall_status FROM status_history ORDER BY nct_version").fetchall() == [("RECRUITING",), ("TERMINATED",)]


def test_jai_history_missing_and_fixed_beta_not_future_global_prior():
    f = pd.DataFrame({"sponsor_missing": [0, 0, 1], "sponsor_registered": [0., 10., np.nan],
                      "sponsor_completed": [0., 4., np.nan], "sponsor_stopped": [0., 2., np.nan],
                      "sponsor_latest_availability": pd.to_datetime([None, "2009-12-31", None]),
                      "first_public_date": pd.to_datetime(["2010-01-01"] * 3)})
    r = b.jai_history(f)
    assert r.sponsor_prior_finished.iloc[:2].tolist() == [0, 6]
    assert r.sponsor_prior_stop_rate.iloc[:2].tolist() == [.5, 3 / 8]
    assert r.sponsor_first_trial.iloc[:2].tolist() == [1, 0]
    assert r.loc[2, list(b.JAI_HISTORY)].isna().all()
    f.loc[1, "sponsor_latest_availability"] = pd.Timestamp("2010-01-01")
    with pytest.raises(ValueError, match="Future/same-day"):
        b.jai_history(f)


def test_jai_design_missing_age_boolean_and_mixed_phase():
    f = pd.DataFrame({"oversight_has_dmc": [True, None, "unreported"], "healthy_volunteers": ["Yes", None, "No"],
        "minimum_age": ["6 Months", None, "18 Years"], "maximum_age": ["65 Years", "N/A", None],
        "sex": ["ALL", None, "FEMALE"], "start_date": pd.to_datetime(["2009-02-01", None, "2011-01-01"]),
        "phase_membership": ["PHASE1|PHASE2", None, "PHASE4"]})
    r = b.derive_design(f)
    assert r.jai_phase_ord.iloc[0] == 1.5 and pd.isna(r.jai_phase_ord.iloc[1])
    assert r.jai_elig_min_age_yrs.iloc[0] == .5
    assert r.jai_elig_pediatric.iloc[0] == 1 and pd.isna(r.jai_elig_pediatric.iloc[1])
    assert r.jai_has_dmc.iloc[0] == 1 and r.jai_has_dmc.iloc[1:].isna().all()


def test_all_phase_studytype_rows_preserved_and_assumption_flag_only_sensitivity():
    f = pd.DataFrame({"nct_id": ["A", "B", "C", "D"], "first_public_nct_version": [0] * 4,
                      "first_public_date": pd.to_datetime(["2010-01-01", "2016-01-01", "2016-02-01", "2016-03-01"]),
                      "phase_category": ["PHASE1", "MIXED_OTHER", "MISSING_PHASE", "PHASE4"],
                      "study_type": ["INTERVENTIONAL", "OBSERVATIONAL", "EXPANDED_ACCESS", "INTERVENTIONAL"]})
    lab = pd.concat([labels(nct_id=n, first_public_date=str(d.date()), original_completion_label=np.nan, original_completion_label_date=None)
                     for n, d in zip(f.nct_id, f.first_public_date)], ignore_index=True)
    zero = b.fold_rows(f, lab, 2016, "unknown_zero")
    assert zero["validation"].nct_id.tolist() == ["B", "C", "D"]
    assert zero["validation"].assumed_zero.all() and zero["validation"].label.eq(0).all()
    fixed = b.fold_rows(f, lab, 2016, "three_year")
    assert not fixed["validation"].assumed_zero.any()
    assert fixed["validation"].reference_unknown.all()


@pytest.mark.parametrize("name", b.MODELS)
def test_actual_fixed_fit_missing_nullable_boolean_unseen_category(name):
    from threadpoolctl import threadpool_limits
    columns = [b.CAT[0], b.JAI_CAT[0], b.JAI_NUM[0], b.JAI_NUM[1]]
    train = pd.DataFrame({columns[0]: pd.Categorical(["known_a", "known_b", None, "known_a"] * 20),
                          columns[1]: pd.Series(["ALL", pd.NA, "FEMALE", "ALL"] * 20, dtype="string"),
                          columns[2]: pd.Series([pd.NA] * 80, dtype="Float64"),
                          columns[3]: pd.Series([True, False, pd.NA, False] * 20, dtype="boolean")})
    valid = train.iloc[:12].copy()
    valid[columns[0]] = "validation_only"
    model = b.make_model(name, columns)
    with threadpool_limits(limits=2):
        model.fit(train, np.tile([0, 1], 40))
        p = model.predict_proba(valid)[:, 1]
    assert np.isfinite(p).all() and ((p >= 0) & (p <= 1)).all()
    fitted = model.named_steps["model"]
    assert all(fitted.get_params()[k] == v for k, v in b.MODEL_SETTINGS[name].items())
    if name == "random_forest":
        assert len(fitted.estimators_) == 1000
    if name == "hist_gradient_boosting":
        assert fitted.n_iter_ == 200
    assert all("validation_only" not in c for c in model.named_steps["preprocess"].named_transformers_["categorical"].named_steps["encode"].categories_)


@pytest.mark.parametrize("evaluator,independent", [("self", True), ("builder", True), ("coordinator", True), ("/root/cross_completion_builder_b45", True), ("all_trials_b48", True), ("", True), (None, True), ("reviewer", False), ("reviewer", 1)])
def test_named_independent_gate_rejects_self_or_unnamed(evaluator, independent):
    assert not b.named_independent({"evaluator": evaluator, "independent": independent})


def test_gate_exact_hashes_scope_and_literal_permission(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    (data / "manifest.json").write_text("{}")
    monkeypatch.setattr(b, "ROOT", tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_all_trials_b48.py").write_text("synthetic test binding")
    value = {"task": "B48_PREFIT", "decision": "PASS_REAL_DATA_CHECKS", "allow_model_fits": True,
             "independent": True, "evaluator": "independent_b50", "data_manifest_sha256": b.sha(data / "manifest.json"),
             "model_code_sha256": b.sha(Path(b.__file__)), "test_code_sha256": b.sha(tmp_path / "tests/test_all_trials_b48.py"),
             "approved_groups": list(b.GROUPS), "approved_outcomes": list(b.OUTCOMES), "approved_years": list(b.YEARS),
             "approved_cohorts": list(b.COHORTS)}
    approval = tmp_path / "approval.json"
    approval.write_text(json.dumps(value))
    assert b.approval_gate(approval, data, ["design"], ["reference"], [2016]) == value
    for field in ("data_manifest_sha256", "model_code_sha256", "test_code_sha256"):
        approval.write_text(json.dumps({**value, field: "wrong"}))
        with pytest.raises(ValueError, match="exact data/code/test"):
            b.approval_gate(approval, data, ["design"], ["reference"], [2016])
    for allowed in (None, [], ["all"], ["pure123", "pure123"], ["pure123", "PHASE4"]):
        approval.write_text(json.dumps({**value, "approved_cohorts": allowed}))
        with pytest.raises(ValueError, match="scope"):
            b.approval_gate(approval, data, ["design"], ["reference"], [2016], cohort="pure123")
    approval.write_text(json.dumps(value))
    assert b.approval_gate(approval, data, ["design"], ["reference"], [2016], cohort="pure123") == value
    approval.write_text(json.dumps({**value, "allow_model_fits": 1}))
    with pytest.raises(ValueError):
        b.approval_gate(approval, data, ["design"], ["reference"], [2016])


def test_prevalence_and_phase_baselines_are_training_only_with_missing_fallback():
    tr = pd.DataFrame({"phase_category": ["PHASE1", "PHASE1", "PHASE2", "PHASE2", "MISSING_PHASE"], "label": [1, 1, 0, 0, 0]})
    va = pd.DataFrame({"phase_category": ["PHASE1", "PHASE2", "NEW", None, "MISSING_PHASE"]})
    p = b.baseline_predictions(tr, va)
    assert p["train_prevalence"].tolist() == [.4] * 5
    assert p["train_phase_category_rate"].tolist() == [1, 0, .4, .4, .4]


def test_honest_outcome_labels_metrics_calibration_and_studytype_diagnostics():
    m = b.metrics([0, 1, 0, 1], [.1, .9, .2, .8], "unknown_zero")
    assert m["roc_auc"] == 1 and m["ap_negative"] == 1 and "assumed" in m["negative_label"]
    assert sum(x["n"] for x in m["calibration"]) == 4
    assert "no_documented" in b.metrics([0, 1], [.1, .9], "three_year")["negative_label"]
    pred = pd.DataFrame({"label": [0, 1, 0, 1], "reference_label": [np.nan, 1, 0, 1], "probability": [.1, .9, .2, .8],
        "nct_id": ["A", "B", "C", "D"], "first_public_nct_version": [0] * 4,
        "first_public_date": pd.to_datetime(["2016-01-01"] * 4),
        "outcome": ["unknown_zero"] * 4, "year": [2016] * 4, "phase_category": ["MISSING_PHASE"] * 4,
        "study_type": ["OBSERVATIONAL", "INTERVENTIONAL", "EXPANDED_ACCESS", "INTERVENTIONAL"]})
    d = b.diagnostics(pred)
    assert next(x for x in d if x["field"] == "interventional_only_same_saved_predictions")["metrics"]["n"] == 2
    assert next(x for x in d if x["field"] == "confirmed_subset_same_experiment_target")["metrics"]["n"] == 3


def cohort_fixture():
    return pd.DataFrame({"nct_id": ["A", "B", "C", "D", "E", "F"], "first_public_nct_version": [0] * 6,
        "first_public_date": pd.to_datetime(["2010-01-01"] * 3 + ["2016-01-01"] * 3),
        "phase_category": ["PHASE1", "PHASE4", "MISSING_PHASE", "PHASE2", "MIXED_OTHER", "PHASE3"],
        "study_type": ["INTERVENTIONAL", "OBSERVATIONAL", "EXPANDED_ACCESS"] * 2,
        "label": [np.nan, 0., 1., 1., 0., 0.], "assumed_zero": [False] * 6,
        "reference_label": [np.nan, 0., 1., 1., 0., 0.]})


def test_cohort_selection_both_full_folds_before_known_labels_and_no_source_mutation(tmp_path):
    rows = cohort_fixture()
    original = rows.copy(deep=True)
    (tmp_path / "folds").mkdir()
    for part, selected in (("train", rows.iloc[:3]), ("validation", rows.iloc[3:])):
        selected.to_parquet(tmp_path / "folds" / f"2016_reference_{part}.parquet", index=False)
    broad = b.model_fold_keys(tmp_path, 2016, "reference", "all")
    pure = b.model_fold_keys(tmp_path, 2016, "reference", "pure123")
    assert broad["train"].nct_id.tolist() == ["A", "B", "C"]
    assert pure["train"].nct_id.tolist() == ["A"] and pure["train"].label.isna().all()
    assert pure["validation"].nct_id.tolist() == ["D", "F"]
    support = b.cohort_fold_binding(pure)["support"]
    assert support["train_checkpoints"] == support["train_unknown"] == 1 and support["train_eligible"] == 0
    assert support["validation_eligible"] == 2 and not support["estimable"]
    pd.testing.assert_frame_equal(rows, original)
    with pytest.raises(ValueError, match="cohort"):
        b.select_cohort(rows, "phase1")
    pure["train"].assign(nct_id="D").to_parquet(tmp_path / "folds/2016_reference_train.parquet", index=False)
    with pytest.raises(ValueError, match="shared NCT"):
        b.model_fold_keys(tmp_path, 2016, "reference", "pure123")


def test_worker_cohort_freeze_membership_keys_year_and_overlap_fail_closed():
    rows = cohort_fixture()
    rows.loc[0, "label"] = rows.loc[0, "reference_label"] = 0.
    parts = {"train": b.select_cohort(rows.iloc[:3], "pure123"), "validation": b.select_cohort(rows.iloc[3:], "pure123")}
    freeze = {"model_cohort": "pure123", "years": [2016], "cohort_folds": {"2016": b.cohort_fold_binding(parts)}}
    b.check_worker_cohort(freeze, "pure123", 2016, parts["train"], parts["validation"])
    for cohort, year in [("all", 2016), ("pure123", 2017)]:
        with pytest.raises(ValueError, match="cohort/year"):
            b.check_worker_cohort(freeze, cohort, year, parts["train"], parts["validation"])
    for changed in [parts["validation"].assign(phase_category="PHASE4"),
                    parts["validation"].assign(nct_id=["A", "F"]),
                    parts["validation"].assign(nct_id=["D", "TAMPER"]),
                    parts["validation"].iloc[:1]]:
        with pytest.raises(ValueError, match="cohort"):
            b.check_worker_cohort(freeze, "pure123", 2016, parts["train"], changed)


def test_common_pure_validation_diagnostic_same_keys_probabilities_not_overall_population():
    pred = cohort_fixture().iloc[3:].assign(probability=[.8, .9, .2], outcome="reference", year=2016)
    pred["reference_label"] = pred.label
    broad = next(x for x in b.diagnostics(pred) if x["field"] == "pure123_same_saved_validation_predictions")
    restricted = next(x for x in b.diagnostics(b.select_cohort(pred, "pure123")) if x["field"] == "pure123_same_saved_validation_predictions")
    assert broad == restricted
    assert broad["metrics"]["n"] == 2 and broad["metrics"]["roc_auc"] == 1
    assert b.metrics(pred.label, pred.probability, "reference")["roc_auc"] == .5
    changed = b.select_cohort(pred, "pure123").assign(nct_id=["OTHER", "F"])
    assert next(x for x in b.diagnostics(changed) if x["field"] == "pure123_same_saved_validation_predictions")["key_sha256"] != broad["key_sha256"]


def test_model_run_freezes_cohort_count_scope_and_support_without_any_fit(tmp_path, monkeypatch):
    rows = cohort_fixture()
    data, out = tmp_path / "data", tmp_path / "models"
    (data / "folds").mkdir(parents=True)
    rows.drop(columns=["label", "assumed_zero", "reference_label"]).to_parquet(data / "feature_rows.parquet", index=False)
    rows[b.KEYS].assign(sponsor_key="synthetic_sponsor").to_parquet(data / "identity_history_audit.parquet", index=False)
    for part, selected in (("train", rows.iloc[:3]), ("validation", rows.iloc[3:])):
        selected.to_parquet(data / "folds" / f"2016_reference_{part}.parquet", index=False)
    (data / "manifest.json").write_text("{}")
    approval = tmp_path / "approval.json"
    approval.write_text("{}")
    monkeypatch.setattr(b, "verify", lambda _: {"kind": "B48_data_pilot", "output_sha256": {"fixture": "no_real_data"}})
    monkeypatch.setattr(b, "fresh", lambda path: path.mkdir())
    calls = []
    monkeypatch.setattr(b, "approval_gate", lambda *args: calls.append(args[-1]) or {"approved_cohorts": ["pure123"]})
    monkeypatch.setattr(b, "run_worker", lambda *args: pytest.fail("No fit for unsupported synthetic cohort"))
    result = b.model_run(data, approval, out, "reference", years=(2016,), cohort="pure123")
    freeze = json.loads((out / "freeze.json").read_text())
    assert calls == ["pure123"] and result["actual_fits"] == 0
    assert freeze["model_cohort"] == result["model_cohort"] == "pure123"
    assert freeze["scope"] == "core" and freeze["cleaned_keys"] == 6 and freeze["model_cohort_keys"] == 3
    support = freeze["cohort_folds"]["2016"]["support"]
    assert support["train_unknown"] == 1 and support["validation_checkpoints"] == 2


def test_uncertainty_clusters_sponsors_and_missing_sponsors_not_drug_names():
    pred = pd.DataFrame({"label": [0, 1, 0, 1], "probability": [.1, .9, .2, .8], "uncertainty_group": ["sponsor_a", "sponsor_a", "sponsor_b", "missing_nct:A"]})
    ci = b.sponsor_intervals(pred, draws=10)
    assert ci["groups"] == 3 and ci["requested_draws"] == 10
    assert ci["intervals"]["roc_auc"] == [1., 1.]


def test_predictor_firewall_parity_and_resource_scope_guard(tmp_path):
    assert len(b.JAI_HISTORY) == 3
    assert not any(re.search(r"(?:label|status|target|sponsor_key|latest|date|results_)", c) for c in b.DESIGN + b.JAI_HISTORY)
    assert "n_mesh_terms" in b.feature_parity()["unknown_not_in_predictors"]
    with pytest.raises(ValueError, match="fresh"):
        b.fresh(tmp_path / "bad")
