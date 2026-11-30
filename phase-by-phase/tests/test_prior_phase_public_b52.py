"""B52 actual SQL temporal/attribution/result safety checks; no real-data fit."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from phase_by_phase import prior_phase_public_b52 as b


def adapter(nct="P", version=0, date="2015-01-01"):
    return {"nct_id": nct, "nct_version": version, "is_obsolete": False,
            "adapter_source_file": "synthetic", "adapter_version_public_date": pd.Timestamp(date),
            "adapter_core_is_obsolete": False, "adapter_version_key_resolved": True}


def protocol(nct="P", version=0, date="2015-01-01", names=("drug alpha",), role="EXPERIMENTAL", reciprocal=True):
    shared = adapter(nct, version, date)
    arms = pd.DataFrame([{**shared, "ord": 0, "arm_label": "Active A", "arm_type": role, "description": "10mg daily"}])
    interventions = pd.DataFrame([{**shared, "ord": i, "intervention_name": name, "intervention_type": "DRUG", "description": "recorded dose"} for i, name in enumerate(names)])
    links = pd.DataFrame([{**shared, "source": source, "arm_group_ord": 0, "intervention_ord": i, "adapter_link_status": "resolved"}
                          for i in range(len(names)) for source in (("intervention", "arm_group") if reciprocal else ("intervention",))])
    return {"arms": arms, "interventions": interventions, "links": links,
            "aliases": pd.DataFrame([{**shared, "intervention_ord": 0, "other_name": "audit alias never joined"}])}


def put(db, name, frame):
    db.register("fixture", frame)
    db.execute(f"CREATE TABLE {name} AS SELECT * FROM fixture")
    db.unregister("fixture")


@pytest.fixture
def db():
    with b.connect() as db:
        yield db


@pytest.mark.parametrize("value", ["placebo", "saline control", "study drug", "sodium chloride", None, ""])
def test_generic_control_names_excluded_without_chemical_merging(value):
    assert b.candidate_name(value) is None


def test_whole_name_normalization_no_alias_salt_dose_or_combination_splitting():
    assert b.candidate_name("Drug-Alpha 10mg") == "drug alpha 10mg"
    assert b.candidate_name("Alpha + Beta") == "alpha beta"
    assert b.candidate_name("alpha hydrochloride") != b.candidate_name("alpha")


@pytest.mark.parametrize("names,role,reciprocal,eligible,reason", [
    (("drug alpha",), "EXPERIMENTAL", True, True, "reciprocal_single_experimental_candidate_unverified"),
    (("drug alpha",), "EXPERIMENTAL", False, False, "one_sided_or_invalid_edge"),
    (("drug alpha",), "ACTIVE_COMPARATOR", True, False, "nonexperimental_or_unknown_arm"),
    (("alpha + beta",), "EXPERIMENTAL", True, False, "combination_string_no_ingredient_credit"),
    (("alpha", "beta"), "EXPERIMENTAL", True, False, "multi_drug_arm_or_direction_conflict"),
    (("study drug",), "EXPERIMENTAL", True, False, "control_generic_or_empty_name"),
])
def test_actual_sql_reciprocal_attribution_and_exclusions_preserved(db, names, role, reciprocal, eligible, reason):
    for table, rows in protocol(names=names, role=role, reciprocal=reciprocal).items():
        put(db, "prior_" + table, rows)
    b.create_exposures(db, "prior")
    found = db.execute("SELECT primary_candidate,attribution_reason FROM prior_exposure").fetchall()
    assert len(found) == len(names)
    assert all(bool(flag) == eligible and why == reason for flag, why in found)


def test_actual_sql_shared_candidate_control_is_attribution_unknown_not_bad_trial(db):
    rows = protocol()
    rows["arms"] = pd.concat([rows["arms"], rows["arms"].assign(ord=1, arm_type="ACTIVE_COMPARATOR", arm_label="Control")])
    rows["links"] = pd.concat([rows["links"], rows["links"].assign(arm_group_ord=1)])
    for table, f in rows.items():
        put(db, "prior_" + table, f)
    b.create_exposures(db, "prior")
    f = db.execute("SELECT * FROM prior_exposure").df()
    assert len(f) == 2 and not f.primary_candidate.any()
    assert "shared_with_nonexperimental_attribution_unknown_not_bad_trial" in set(f.attribution_reason)


def test_actual_sql_latest_whole_record_strict_day_highest_tie_nonobsolete_and_no_self(db):
    put(db, "targets", pd.DataFrame({"nct_id": ["T"], "first_public_nct_version": [0],
        "first_public_date": pd.to_datetime(["2016-01-01"]), "phase_category": ["PHASE3"]}))
    put(db, "target_exposure", pd.DataFrame({"nct_id": ["T"], "nct_version": [0], "candidate_key": ["alpha"], "primary_candidate": [True]}))
    put(db, "discovery", pd.DataFrame({"nct_id": ["P", "T"], "first_public_date": pd.to_datetime(["2000-01-01"] * 2), "candidate_key": ["alpha"] * 2}))
    put(db, "core_keys", pd.DataFrame({"nct_id": ["P"] * 5, "nct_version": [0, 1, 2, 3, 4],
        "public_date": pd.to_datetime(["2000-01-01", "2015-01-01", "2015-01-01", "2015-12-01", "2016-01-01"]),
        "is_obsolete": [False, False, False, True, False]}))
    b.choose_records(db, 2016)
    f = db.execute("SELECT * FROM selected_year").df()
    assert len(f) == 1 and f.prior_nct_id.iloc[0] == "P" and f.prior_version.iloc[0] == 2
    assert f.prior_public_date.iloc[0] < f.checkpoint_date.iloc[0]


def test_actual_scoped_projection_keys_dates_before_results_and_mismatch_fails(db, tmp_path):
    put(db, "allowed", pd.DataFrame({"nct_id": ["P"], "nct_version": [1], "public_date": pd.to_datetime(["2015-01-01"])}))
    source = pd.DataFrame({"nct_id": ["P", "P", "TARGET", "P"], "nct_version": [1, 0, 0, 2],
        "adapter_version_public_date": pd.to_datetime(["2015-01-01", "2014-01-01", "2016-01-01", "2024-01-01"]),
        "result_text": ["allowed", "stale_retracted", "own_result_forbidden", "sealed_2024_forbidden"]})
    path = tmp_path / "child.parquet"
    source.to_parquet(path, index=False)
    b.scoped_clean(db, path, "child", "allowed")
    assert db.execute("SELECT result_text FROM child").fetchall() == [("allowed",)]
    db.execute("DROP TABLE child")
    source.loc[0, "adapter_version_public_date"] = pd.Timestamp("2016-01-01")
    source.to_parquet(path, index=False)
    with pytest.raises(ValueError, match="date mismatch"):
        b.scoped_clean(db, path, "child", "allowed")
    assert db.execute("SELECT count(*) FROM information_schema.tables WHERE table_name IN ('child','child_allowed_keys')").fetchone()[0] == 0


@pytest.mark.parametrize("reverse", [False, True])
def test_same_key_wrong_date_payload_never_materialized_even_with_valid_row(db, tmp_path, reverse):
    put(db, "allowed", pd.DataFrame({"nct_id": ["P"], "nct_version": [1], "public_date": pd.to_datetime(["2015-01-01"])}))
    rows = pd.DataFrame({"nct_id": ["P", "P"], "nct_version": [1, 1],
        "adapter_version_public_date": pd.to_datetime(["2015-01-01", "2016-01-01"]),
        "result_text": ["allowed", "FUTURE_PAYLOAD_SYNTHETIC"]})
    if reverse:
        rows = rows.iloc[::-1]
    rows.to_parquet(tmp_path / "rows.parquet", index=False)
    with pytest.raises(ValueError, match="before value use"):
        b.scoped_clean(db, tmp_path / "rows.parquet", "child", "allowed")
    assert db.execute("SELECT count(*) FROM information_schema.tables WHERE table_name IN ('child','child_allowed_keys')").fetchone()[0] == 0


@pytest.mark.parametrize("other_type,other_name", [("DRUG", "study drug"), ("DRUG", "placebo"), ("BIOLOGICAL", "beta"),
                                                  ("PROCEDURE", "surgery"), (None, "unreported therapy")])
@pytest.mark.parametrize("reverse", [False, True])
def test_all_therapeutic_and_unknown_cointerventions_guard_before_drug_filter(db, other_type, other_name, reverse):
    rows = protocol(names=("alpha", other_name))
    rows["interventions"].loc[1, "intervention_type"] = other_type
    for table, frame in rows.items():
        put(db, "prior_" + table, frame.iloc[::-1].reset_index(drop=True).copy() if reverse else frame)
    b.create_exposures(db, "prior")
    f = db.execute("SELECT * FROM prior_exposure").df()
    assert len(f) == 2 and not f.primary_candidate.any()
    alpha = f.loc[f.intervention_name.eq("alpha")].iloc[0]
    assert alpha.unknown_or_nondrug_cointervention
    assert alpha.attribution_reason == "unknown_or_nondrug_cointervention_attribution_unknown"


def test_explicit_placebo_in_separate_control_arm_not_cocredit_or_false_combination(db):
    rows = protocol(names=("alpha", "placebo"))
    rows["arms"] = pd.concat([rows["arms"], rows["arms"].assign(ord=1, arm_label="Placebo", arm_type="PLACEBO_COMPARATOR")])
    rows["links"].loc[rows["links"].intervention_ord.eq(1), "arm_group_ord"] = 1
    for table, frame in rows.items():
        put(db, "prior_" + table, frame)
    b.create_exposures(db, "prior")
    f = db.execute("SELECT * FROM prior_exposure").df().set_index("intervention_name")
    assert f.loc["alpha", "primary_candidate"] and not f.loc["placebo", "primary_candidate"]
    assert not f.loc["alpha", "unknown_or_nondrug_cointervention"]


@pytest.mark.parametrize("value,valid", [("<0.05", True), ("≥ .01", True), ("1e-3", True), ("0", True), ("1", True),
                                         ("NS", False), ("p=.01", False), ("-0.1", False), ("1.1", False), (None, False), ("nan", False)])
def test_pvalue_availability_not_efficacy_grade(value, valid):
    assert b.valid_pvalue(value) == valid


def result_fixtures(db):
    put(db, "result_keys", pd.DataFrame({"nct_id": ["P", "RETRACTED"], "nct_version": [2, 3], "public_date": pd.to_datetime(["2015-01-01"] * 2)}))
    put(db, "results_outcome_measures", pd.DataFrame({"nct_id": ["P", "P"], "nct_version": [2, 2], "outcome_ord": [0, 1], "type": ["PRIMARY", "SECONDARY"], "is_obsolete": [False] * 2}))
    put(db, "results_outcome_analyses", pd.DataFrame({"nct_id": ["P", "P"], "nct_version": [2, 2], "outcome_ord": [0, 1], "p_value": ["NS", ".001"], "is_obsolete": [False] * 2}))
    put(db, "results_outcome_measurements", pd.DataFrame({"nct_id": ["P", "P"], "nct_version": [2, 2], "outcome_ord": [0, 0], "value": ["12", "unreported"], "is_obsolete": [False] * 2}))
    arms = protocol(version=2)["arms"]
    arms = pd.concat([arms, arms.assign(ord=1, arm_label="Duplicate"), arms.assign(ord=2, arm_label="Duplicate"), arms.assign(ord=3, arm_label="Invalid")])
    put(db, "prior_arms", arms)
    put(db, "results_adverse_event_groups", pd.DataFrame({"nct_id": ["P"] * 3, "nct_version": [2] * 3,
        "group_id": ["G0", "G1", "G2"], "title": ["active a", "Duplicate", "Invalid"],
        "serious_num_affected": [2, 1, 11], "serious_num_at_risk": [10, 10, 10], "is_obsolete": [False] * 3}))


def test_actual_sql_primary_reporting_no_secondary_grade_and_unique_group_total_safety(db):
    result_fixtures(db)
    b.result_summary(db)
    f = db.execute("SELECT * FROM result_coverage ORDER BY nct_id").df().set_index("nct_id")
    assert f.loc["P", "primary_headers"] == f.loc["P", "primary_analyses"] == f.loc["P", "quantitative_values"] == 1
    assert f.loc["P", "valid_pvalues"] == 0  # secondary .001 is not a primary p value
    assert pd.isna(f.loc["RETRACTED", "primary_headers"])  # no stale-version result carried forward
    s = db.execute("SELECT * FROM safety_arm_totals").df()
    assert len(s) == 1 and s.sae_total_rate.iloc[0] == .2
    assert s.serious_num_affected.iloc[0] == 2  # not a sum across event categories


def test_all_target_retention_inapplicable_unknown_and_scoped_zero_counts():
    targets = pd.DataFrame({"nct_id": ["P1", "P2", "P3", "MISSING", "NOARM"], "first_public_nct_version": [0] * 5,
        "first_public_date": pd.to_datetime(["2016-01-01"] * 5), "phase_category": ["PHASE1", "PHASE2", "PHASE3", "MISSING_PHASE", "PHASE3"]})
    exposures = pd.DataFrame({"nct_id": ["P1", "P2", "P3"], "primary_candidate": [True] * 3})
    empty = pd.DataFrame(columns=["target_nct_id"] + list(b.SUMMARY_FIELDS)).rename(columns={c: "b52_p1_" + c for c in b.SUMMARY_FIELDS})
    empty2 = pd.DataFrame(columns=["target_nct_id"] + ["b52_p2_" + c for c in b.SUMMARY_FIELDS])
    f = b.assemble_features(targets, exposures, {1: empty, 2: empty2}).set_index("nct_id")
    assert len(f) == 5 and f.loc["P2", "b52_p1_eligible_trials"] == 0
    assert pd.isna(f.loc["P2", "b52_p1_actual_enrollment_mean"])
    assert f.loc["P3", "b52_p2_eligible_trials"] == 0
    assert f.loc[["P1", "MISSING", "NOARM"], "b52_p1_eligible_trials"].isna().all()
    assert f.loc["P2", "b52_p2_applicable"] == 0 and pd.isna(f.loc["P2", "b52_p2_eligible_trials"])


def test_pair_selected_version_must_retain_name_and_current_phase_governs(db, tmp_path):
    source = pd.DataFrame({"target_nct_id": ["P2", "P3", "P3"], "target_version": [0] * 3,
        "checkpoint_date": pd.to_datetime(["2016-01-01"] * 3), "target_phase": ["PHASE2", "PHASE3", "PHASE3"],
        "candidate_key": ["alpha", "alpha", "renamed"], "target_primary": [True] * 3,
        "prior_nct_id": ["P"] * 3, "prior_version": [2] * 3, "prior_public_date": pd.to_datetime(["2015-01-01"] * 3)})
    source.to_parquet(tmp_path / "pairs.parquet", index=False)
    put(db, "selected_phases", pd.DataFrame({"nct_id": ["P"], "nct_version": [2], "selected_phase": ["PHASE2"]}))
    put(db, "prior_exposure", pd.DataFrame({"nct_id": ["P"], "nct_version": [2], "candidate_key": ["alpha"],
        "intervention_ord": [0], "arm_group_ord": [0], "primary_candidate": [True], "attribution_reason": ["eligible"]}))
    b.create_pair_audit(db, tmp_path / "pairs.parquet")
    f = db.execute("SELECT * FROM pair_audit").df()
    assert f.eligible_contribution.sum() == 1
    assert set(f.pair_reason) == {"wrong_selected_prior_phase_for_target", "eligible_exact_recorded_name_candidate_not_verified_identity", "name_not_retained_in_latest_whole_record"}


def test_predictors_numeric_only_no_pvalue_cut_or_text_and_base_frozen():
    assert b.sha(Path(b.base.__file__)) == b.B48_SHA
    assert not any(any(word in x for word in ("text", "title", "key", "date", "nct", "significant", "benefit")) for x in b.FEATURES)
    assert b.POLICY["settings"] == {"memory": "2GiB", "threads": 2, "spill": False, "network": False, "real_fits": 0}
    assert b.feature_parity()["primary_models_not_yet_implemented"]


def test_named_independent_exact_data_base_code_test_gate(tmp_path, monkeypatch):
    data, baseline = tmp_path / "data", tmp_path / "base"
    data.mkdir()
    baseline.mkdir()
    (data / "manifest.json").write_text("{\"synthetic\":1}")
    (baseline / "manifest.json").write_text("{\"synthetic\":2}")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_prior_phase_public_b52.py").write_text("synthetic binding")
    monkeypatch.setattr(b, "ROOT", tmp_path)
    value = {"task": "B52_PREFIT", "decision": "PASS_REAL_DATA_CHECKS", "allow_model_fits": True,
             "independent": True, "evaluator": "independent_b50", "data_manifest_sha256": b.sha(data / "manifest.json"),
             "base_data_manifest_sha256": b.sha(baseline / "manifest.json"), "base_code_sha256": b.B48_SHA,
             "model_code_sha256": b.sha(Path(b.__file__)), "test_code_sha256": b.sha(tmp_path / "tests/test_prior_phase_public_b52.py")}
    path = tmp_path / "approval.json"
    path.write_text(json.dumps(value))
    assert b.gate(path, data, baseline) == value
    for name in ("self", "builder", "coordinator", "Prior_Phase_Public_B52", "/root/cross_completion_builder_b45", "", None):
        path.write_text(json.dumps({**value, "evaluator": name}))
        with pytest.raises(ValueError, match="independent"):
            b.gate(path, data, baseline)
    for field in ("base_code_sha256", "data_manifest_sha256", "base_data_manifest_sha256", "model_code_sha256", "test_code_sha256"):
        path.write_text(json.dumps({**value, field: "tamper"}))
        with pytest.raises(ValueError, match="exact"):
            b.gate(path, data, baseline)


def test_complete_synthetic_data_writer_broad_discovery_latest_record_no_stale_results(tmp_path, monkeypatch):
    """Run the actual data stage with112938 synthetic clean keys, no real data."""
    clean, results, design, processed, data = [tmp_path / x for x in ("clean", "results", "design", "processed", "base")]
    for path in (clean, results, design, processed, data):
        path.mkdir()
    monkeypatch.setattr(b, "B11", clean)
    monkeypatch.setattr(b, "RESULTS", results)
    monkeypatch.setattr(b, "B12", design)
    monkeypatch.setattr(b, "PROCESSED", processed)
    targets = pd.DataFrame({"nct_id": ["T"] + [f"Z{i:06d}" for i in range(112937)],
        "first_public_nct_version": [0] * 112938, "first_public_date": pd.to_datetime(["2016-01-01"] * 112938),
        "phase_category": ["PHASE2"] + ["PHASE4"] * 112937})
    targets.to_parquet(data / "feature_rows.parquet", index=False)
    first = targets[b.base.KEYS].copy()
    first = pd.concat([first, pd.DataFrame({"nct_id": ["P"], "first_public_nct_version": [0], "first_public_date": pd.to_datetime(["2000-01-01"])})], ignore_index=True)
    first.to_parquet(design / "first_public_design_summary.parquet", index=False)
    proto = [protocol("T", 0, "2016-01-01"), protocol("P", 0, "2000-01-01"),
             protocol("P", 1, "2015-01-01"), protocol("P", 2, "2016-01-01")]
    for table, filename in b.PROTOCOL.items():
        pd.concat([x[table] for x in proto], ignore_index=True).to_parquet(clean / filename, index=False)
    core = pd.DataFrame({"nct_id": ["P"] * 3, "nct_version": [0, 1, 2],
        "last_update_post_date": pd.to_datetime(["2000-01-01", "2015-01-01", "2016-01-01"]), "is_obsolete": [False] * 3,
        "overall_status": ["RECRUITING", "COMPLETED", "TERMINATED"], "enrollment_count": [100, 80, 70],
        "enrollment_type": ["ESTIMATED", "ACTUAL", "ACTUAL"], "allocation": ["RANDOMIZED"] * 3,
        "intervention_model": ["PARALLEL"] * 3, "masking": ["NONE"] * 3, "primary_purpose": ["TREATMENT"] * 3,
        "brief_title": ["raw title"] * 3, "brief_summary": ["raw prose"] * 3, "detailed_description": ["raw detail"] * 3})
    core.to_parquet(tmp_path / "core.parquet", index=False)
    # Initial mixed phase is not an exclusion; the selected whole record isP1.
    pd.DataFrame({"nct_id": ["P"] * 4, "nct_version": [0, 0, 1, 2], "phase": ["PHASE1", "PHASE2", "PHASE1", "PHASE2"],
                  "is_obsolete": [False] * 4}).to_parquet(tmp_path / "phases.parquet", index=False)
    pd.DataFrame({"nct_id": ["P"], "nct_version": [1], "condition": ["raw condition"]}).to_parquet(tmp_path / "conditions.parquet", index=False)
    old = adapter("P", 0, "2000-01-01")
    schemas = {
        "results_outcome_measures": {"outcome_ord": 0, "type": "PRIMARY", "title": "stale result"},
        "results_outcome_analyses": {"outcome_ord": 0, "analysis_ord": 0, "p_value": ".001"},
        "results_outcome_analysis_groups": {"outcome_ord": 0, "analysis_ord": 0, "group_id": "G"},
        "results_outcome_groups": {"outcome_ord": 0, "group_id": "G", "title": "Active A"},
        "results_outcome_measurements": {"outcome_ord": 0, "group_id": "G", "value": "10"},
        "results_adverse_events": {"description": "stale safety prose"},
        "results_adverse_event_groups": {"group_id": "G", "title": "Active A", "serious_num_affected": 2, "serious_num_at_risk": 10},
        "results_adverse_serious_events": {"event_ord": 0, "term": "raw repeated event"},
        "results_adverse_serious_event_stats": {"event_ord": 0, "group_id": "G", "num_affected": 2, "num_at_risk": 10}}
    for table, columns in schemas.items():
        pd.DataFrame([{**old, **columns}]).to_parquet(results / (table + "_clean.parquet"), index=False)
    monkeypatch.setattr(b, "authenticate", lambda _: ({"input_sha256": {"fixture": "synthetic_only"}},
        {t: [tmp_path / (t + ".parquet")] for t in ("core", "phases", "conditions")}))
    out = processed / "b52_synthetic"
    result = b.build_data(data, out, pilot_per_year=1)
    assert result["kind"] == "B52_data_pilot" and result["coverage"]["target_keys"] == 2
    assert result["coverage"]["discovery_pre2005_trials"] == 1
    assert result["coverage"]["selected_versions"] == result["coverage"]["result_allowed_versions"] == 1
    features = pd.read_parquet(out / "feature_rows.parquet").set_index("nct_id")
    assert features.loc["T", "b52_p1_eligible_trials"] == features.loc["T", "b52_p1_eligible_arms"] == 1
    assert features.loc["T", "b52_p1_actual_enrollment_mean"] == 80
    assert features.loc["T", "b52_p1_primary_header_trials"] == 0  # latest record has no result
    assert pd.isna(features.loc["T", "b52_p1_sae_total_rate_mean"])
    assert pd.read_parquet(out / "cache/results_outcome_measures.parquet").empty
    assert pd.read_parquet(out / "selected_version_keys.parquet").nct_version.tolist() == [1]
    assert all(b.sha(out / name) == digest for name, digest in result["output_sha256"].items())
    with pytest.raises(FileExistsError):
        b.build_data(data, out, pilot_per_year=1)
