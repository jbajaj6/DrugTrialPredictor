"""B52 dated prior-phase candidate evidence; data only, no efficacy grading.

Frozen B48 is imported read-only. Every target survives, including unavailable
links/results. Text is retained, never embedded or fitted by this adapter.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import time

import duckdb
import numpy as np
import pandas as pd

from . import all_trials_b48 as base
from .drug_level_candidates import normalize_drug_name

ROOT = base.ROOT
PROCESSED = base.PROCESSED
B48_SHA = "eecb31cbb562af7079e60b305019220fb605416a8da068cd801c67a6ef4b3ab9"
B12, B11, INVENTORY = base.B12, base.B11, base.INVENTORY
RESULTS = PROCESSED / "anamnesis_full_b11b_2026-11-25"
B26 = PROCESSED / "b26_full_2026-11-27_v2"
PINS = {Path(base.__file__): B48_SHA,
        B12 / "manifest.json": "d5372be530387be471b5a70704ee68c0b7926b987ac12b28ec6bcb662ee17b68",
        B11 / "manifest.json": "1234ea8f82e60f077820db9c877d2a951b6281f6dea88e873a131b7396e35cbf",
        RESULTS / "manifest.json": "ac4ab7c684bea7867a3814d06dfb031e0ada7883cd18444950e4d09c594e4889",
        B26 / "manifest.json": "981a3820c29c0af99ee70437ab256c89e0898dc18c1c421773dd1f485956ff97",
        INVENTORY: "a1b318aafc861a6948a53d74fbffabd3694e82aa986d8227ddc14187edea2219",
        Path(base.__file__).with_name("drug_level_candidates.py"): "062eb5aec3aab88fbcb91e469793f0b0b1e238f031f1102d6230d0ec5977bbdd"}
PROTOCOL = {"arms": "arms_clean.parquet", "interventions": "interventions_clean.parquet",
            "links": "arm_intervention_links.parquet", "aliases": "intervention_aliases_clean.parquet"}
RESULT_TABLES = ("results_outcome_measures", "results_outcome_analyses", "results_outcome_analysis_groups",
                 "results_outcome_groups", "results_outcome_measurements", "results_adverse_events",
                 "results_adverse_event_groups", "results_adverse_serious_events", "results_adverse_serious_event_stats")
GENERIC = frozenset({"drug", "study drug", "study medication", "investigational drug", "investigational product",
                     "experimental drug", "chemotherapy", "treatment", "standard therapy", "standard treatment",
                     "sodium chloride", "0 9 sodium chloride", "normal saline"})
KNOWN_STATUS = ("NOT_YET_RECRUITING", "RECRUITING", "ENROLLING_BY_INVITATION", "ACTIVE_NOT_RECRUITING", "SUSPENDED",
                "COMPLETED", "TERMINATED", "WITHDRAWN", "AVAILABLE", "NO_LONGER_AVAILABLE", "TEMPORARILY_NOT_AVAILABLE", "APPROVED_FOR_MARKETING")
SUMMARY_FIELDS = ("eligible_trials", "eligible_arms", "recorded_regimens", "design_patterns",
                  "actual_enrollment_known_trials", "actual_enrollment_mean", "status_known_trials",
                  "completed_fraction_known_status", "stopped_fraction_known_status",
                  "primary_header_trials", "primary_analysis_trials", "valid_pvalue_trials",
                  "quantitative_primary_trials", "sae_total_rate_arms", "sae_total_rate_mean")
FEATURES = ("b52_p1_applicable", "b52_p2_applicable", "b52_target_primary_name_available") + tuple(
    f"b52_p{phase}_{field}" for phase in (1, 2) for field in SUMMARY_FIELDS)
POLICY = {"task": "B52_prior_public_evidence_data", "base_code_sha256": B48_SHA,
          "targets": "all112938_B48_keys_no_link_arm_result_resource_filter",
          "discovery": "B12_all_first_public_pre2020_B11_exact_first_version_DRUG_names_includes_pre2005_mixed_initial_phase_not_exhaustive_later_introduced_names",
          "identity": "B18_normalized_exact_recorded_whole_names_candidate_not_verified_ingredient_regimen_indication_no_alias_expansion",
          "roles": "resolved_reciprocal_experimental_one_canonical_DRUG_no_control_unknown_role_sharing_no_combination_direction_conflict_or_unknown_DRUG_nondrug_cointervention",
          "version": "latest_nonobsolete_last_update_public_day_strict_before_target_highest_version_tie_selected_phase_purity_not_initial_phase",
          "phase": "P2_uses_selected_P1_P3_uses_selected_P1_P2_other_targets_retained_unavailable",
          "results": "selected_exact_version_only_no_stale_carry_keys_dates_materialize_before_projection_no_self_or_2024plus",
          "safety": "unique_exact_casefold_trim_arm_label_group_title_bijection_valid_group_total_affected_atrisk_never_sum_event_categories",
          "features": list(FEATURES), "missing": "unavailable_unknown_not_clinical_failure_counts_are_scoped_reporting_coverage_not_efficacy",
          "known_statuses": list(KNOWN_STATUS),
          "text": "selected_original_protocol_conditions_results_safety_retained_no_NLP_no_pvalue_success_grade",
          "settings": {"memory": "2GiB", "threads": 2, "spill": False, "network": False, "real_fits": 0}}

sha, dump, q = base.sha, base.dump, base.q


def connect():
    db = duckdb.connect()
    db.execute("SET memory_limit='2GiB'")
    db.execute("SET threads=2")
    db.execute("SET preserve_insertion_order=false")
    db.execute("SET temp_directory=''")
    db.create_function("b52_name", candidate_name, ["VARCHAR"], "VARCHAR", null_handling="special")
    db.create_function("b52_fold", fold_name, ["VARCHAR"], "VARCHAR", null_handling="special")
    return db


def candidate_name(value):
    key = normalize_drug_name(value)
    return None if key in GENERIC else key


def fold_name(value):
    return value.casefold().strip() or None if value is not None else None


def fresh(out):
    if out.resolve().parent != PROCESSED.resolve() or not out.name.startswith("b52_"):
        raise ValueError("Require fresh data/processed/b52_* output")
    out.mkdir(exist_ok=False)


def authenticate(data):
    used = {}
    def check(path, expected):
        if sha(path) != expected:
            raise ValueError("Pinned B52 input mismatch: " + str(path))
        used[str(path)] = expected
    for p, expected in PINS.items():
        check(p, expected)
    dm = base.verify(data)
    if dm["kind"] != "B48_data" or dm["counts"]["selected_keys"] != 112938:
        raise ValueError("B52 requires full frozen B48 cleaned data")
    used[str(data / "manifest.json")] = sha(data / "manifest.json")
    for directory, field, names in (
        (B12, "output_sha256", ["first_public_design_summary.parquet"]),
        (B11, "output_files_sha256", list(PROTOCOL.values())),
        (RESULTS, "output_files_sha256", [x + "_clean.parquet" for x in RESULT_TABLES]),
    ):
        m = json.loads((directory / "manifest.json").read_text())
        for name in names:
            check(directory / name, m[field][name])
    inventory = json.loads(INVENTORY.read_text())
    root = Path(inventory["source_root"])
    root.resolve().relative_to((ROOT / "data/raw/anamnesis").resolve())
    paths = {}
    for table in ("core", "phases", "conditions"):
        paths[table] = []
        for part in inventory["tables"][table]["files"]:
            path = root / part["relative_path"]
            path.resolve().relative_to(root.resolve())
            check(path, part["sha256"])
            paths[table].append(path)
    return {"input_sha256": used, "base_data_manifest_sha256": sha(data / "manifest.json"),
            "source_commit": inventory["source_commit"], "source_inventory_rows": {t: inventory["tables"][t]["rows"] for t in paths}}, paths


def unique(db, table, columns):
    names = ",".join(columns)
    if db.execute(f"SELECT count(*) FROM {table} WHERE " + " OR ".join(c + " IS NULL" for c in columns)).fetchone()[0]:
        raise ValueError("Missing natural key: " + table)
    if db.execute(f"SELECT count(*) FROM (SELECT {names} FROM {table} GROUP BY ALL HAVING count(*)>1)").fetchone()[0]:
        raise ValueError("Duplicate natural key: " + table)


def export(db, table, path):
    db.execute(f"COPY (SELECT * FROM {table}) TO {q(path)} (FORMAT PARQUET,COMPRESSION ZSTD,ROW_GROUP_SIZE 16384)")


def scoped_clean(db, path, table, key_table):
    """Only keys/date are inspected until the allowed version scope is materialized."""
    excluded = db.execute(f"""SELECT count(*) FROM read_parquet({q(path)}) c
        JOIN {key_table} k USING(nct_id,nct_version)
        WHERE c.adapter_version_public_date IS DISTINCT FROM k.public_date
          OR c.adapter_version_public_date>=DATE '2024-01-01'""").fetchone()[0]
    if excluded:
        raise ValueError("Selected child public date mismatch before value use: " + table)
    db.execute(f"""CREATE TABLE child_allowed_keys AS SELECT DISTINCT c.nct_id,c.nct_version,c.adapter_version_public_date public_date
        FROM read_parquet({q(path)}) c JOIN {key_table} k USING(nct_id,nct_version)
        WHERE c.adapter_version_public_date=k.public_date
          AND c.adapter_version_public_date<DATE '2024-01-01'""")
    db.execute(f"""CREATE TABLE {table} AS SELECT c.* FROM read_parquet({q(path)}) c
        SEMI JOIN child_allowed_keys k ON c.nct_id=k.nct_id AND c.nct_version=k.nct_version
          AND c.adapter_version_public_date=k.public_date
        WHERE c.adapter_version_public_date<DATE '2024-01-01'""")
    db.execute("DROP TABLE child_allowed_keys")


def create_exposures(db, prefix):
    """Conservative B24-style reciprocal attribution; retain every exclusion."""
    for child in ("arms", "interventions"):
        unique(db, prefix + "_" + child, ["nct_id", "nct_version", "ord"])
    db.execute(f"""CREATE TABLE {prefix}_edges AS SELECT l.nct_id,l.nct_version,l.arm_group_ord,l.intervention_ord,
        bool_or(l.source='intervention') has_intervention,bool_or(l.source='arm_group') has_arm_group,
        bool_and(coalesce(l.adapter_link_status='resolved' AND l.is_obsolete IS FALSE
          AND l.adapter_core_is_obsolete IS FALSE AND l.adapter_version_key_resolved IS TRUE,false)) valid_link
        FROM {prefix}_links l WHERE l.arm_group_ord IS NOT NULL AND l.intervention_ord IS NOT NULL GROUP BY 1,2,3,4""")
    db.execute(f"""CREATE TABLE {prefix}_exposure AS WITH raw AS (
        SELECT i.nct_id,i.nct_version,i.ord intervention_ord,i.intervention_name,i.intervention_type,
        CASE WHEN upper(i.intervention_type)='DRUG' THEN b52_name(i.intervention_name) END candidate_key,
        a.ord arm_group_ord,a.arm_label,a.arm_type,
        e.has_intervention,e.has_arm_group,e.valid_link,
        i.is_obsolete IS FALSE AND i.adapter_core_is_obsolete IS FALSE AND i.adapter_version_key_resolved IS TRUE
          AND coalesce(a.is_obsolete IS FALSE AND a.adapter_core_is_obsolete IS FALSE AND a.adapter_version_key_resolved IS TRUE,false) valid_children,
        regexp_matches(coalesce(i.intervention_name,''),'(?i)([+/&]|\\b(and|plus|combination)\\b)') combination_string
        FROM {prefix}_interventions i LEFT JOIN {prefix}_edges e ON i.nct_id=e.nct_id AND i.nct_version=e.nct_version AND i.ord=e.intervention_ord
        LEFT JOIN {prefix}_arms a ON a.nct_id=e.nct_id AND a.nct_version=e.nct_version AND a.ord=e.arm_group_ord
      ), flags AS (SELECT *,count(DISTINCT candidate_key) OVER(PARTITION BY nct_id,nct_version,arm_group_ord) arm_candidate_names,
        bool_or(candidate_key IS NULL) OVER(PARTITION BY nct_id,nct_version,arm_group_ord) unknown_or_nondrug_cointervention,
        bool_or(arm_type IS NULL OR upper(arm_type)<>'EXPERIMENTAL') OVER(PARTITION BY nct_id,nct_version,candidate_key) shared_nonexperimental,
        bool_or(NOT coalesce(has_intervention AND has_arm_group AND valid_link AND valid_children,false))
          OVER(PARTITION BY nct_id,nct_version,candidate_key) uncertain_candidate_edge
        FROM raw)
      SELECT *,coalesce(candidate_key IS NOT NULL AND NOT combination_string AND arm_candidate_names=1 AND NOT unknown_or_nondrug_cointervention
          AND upper(arm_type)='EXPERIMENTAL' AND NOT shared_nonexperimental AND NOT uncertain_candidate_edge,false) primary_candidate,
        CASE WHEN upper(intervention_type)<>'DRUG' OR intervention_type IS NULL THEN 'nondrug_or_unknown_type_retained_not_ingredient_attributed'
          WHEN candidate_key IS NULL THEN 'control_generic_or_empty_name'
          WHEN combination_string THEN 'combination_string_no_ingredient_credit'
          WHEN arm_group_ord IS NULL THEN 'no_resolved_arm'
          WHEN upper(arm_type)<>'EXPERIMENTAL' OR arm_type IS NULL THEN 'nonexperimental_or_unknown_arm'
          WHEN arm_candidate_names<>1 THEN 'multi_drug_arm_or_direction_conflict'
          WHEN unknown_or_nondrug_cointervention THEN 'unknown_or_nondrug_cointervention_attribution_unknown'
          WHEN shared_nonexperimental THEN 'shared_with_nonexperimental_attribution_unknown_not_bad_trial'
          WHEN uncertain_candidate_edge THEN 'one_sided_or_invalid_edge'
          ELSE 'reciprocal_single_experimental_candidate_unverified' END attribution_reason
      FROM flags""")


def choose_records(db, year):
    """Narrow year partition, latest whole record BEFORE inspecting outcomes."""
    db.execute(f"""CREATE TABLE seeds AS SELECT DISTINCT t.nct_id target_nct_id,
        t.first_public_nct_version target_version,t.first_public_date checkpoint_date,t.phase_category target_phase,
        e.candidate_key,bool_or(e.primary_candidate) OVER(PARTITION BY t.nct_id,e.candidate_key) target_primary,
        p.nct_id prior_nct_id
        FROM targets t JOIN target_exposure e ON t.nct_id=e.nct_id AND t.first_public_nct_version=e.nct_version
        JOIN discovery p USING(candidate_key)
        WHERE year(t.first_public_date)={int(year)} AND t.phase_category IN ('PHASE2','PHASE3')
          AND p.nct_id<>t.nct_id AND p.first_public_date<t.first_public_date AND e.candidate_key IS NOT NULL""")
    db.execute("""CREATE TABLE selected_year AS WITH candidates AS (
        SELECT DISTINCT target_nct_id,prior_nct_id,checkpoint_date FROM seeds
      ), ranked AS (SELECT c.*,k.nct_version,k.public_date,
        row_number() OVER(PARTITION BY c.target_nct_id,c.prior_nct_id ORDER BY k.public_date DESC,k.nct_version DESC) rn
        FROM candidates c JOIN core_keys k ON c.prior_nct_id=k.nct_id AND k.public_date<c.checkpoint_date
        WHERE k.is_obsolete IS FALSE)
      SELECT s.*,r.nct_version prior_version,r.public_date prior_public_date FROM seeds s JOIN ranked r
        USING(target_nct_id,prior_nct_id,checkpoint_date) WHERE rn=1""")
    unique(db, "selected_year", ["target_nct_id", "candidate_key", "prior_nct_id"])


def valid_pvalue(value):
    if value is None:
        return False
    match = re.fullmatch(r"\s*(?:<=|>=|<|>|=|≤|≥)?\s*((?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*", str(value))
    return bool(match and 0 <= float(match.group(1)) <= 1 and np.isfinite(float(match.group(1))))


def result_summary(db):
    db.create_function("b52_valid_p", valid_pvalue, ["VARCHAR"], "BOOLEAN", null_handling="special")
    db.execute("""CREATE TABLE primary_headers AS SELECT * FROM results_outcome_measures
        WHERE upper(type)='PRIMARY' AND is_obsolete IS FALSE""")
    db.execute("""CREATE TABLE result_coverage AS WITH headers AS (
        SELECT nct_id,nct_version,count(*) primary_headers FROM primary_headers GROUP BY 1,2
      ), analyses AS (SELECT a.nct_id,a.nct_version,count(*) primary_analyses,
        count(*) FILTER(WHERE b52_valid_p(a.p_value)) valid_pvalues FROM results_outcome_analyses a
        JOIN primary_headers h USING(nct_id,nct_version,outcome_ord) WHERE a.is_obsolete IS FALSE GROUP BY 1,2
      ), quantitative AS (SELECT m.nct_id,m.nct_version,count(*) quantitative_values
        FROM results_outcome_measurements m JOIN primary_headers h USING(nct_id,nct_version,outcome_ord)
        WHERE m.is_obsolete IS FALSE AND isfinite(try_cast(m.value AS DOUBLE)) GROUP BY 1,2)
      SELECT k.*,h.primary_headers,a.primary_analyses,a.valid_pvalues,m.quantitative_values
        FROM result_keys k LEFT JOIN headers h USING(nct_id,nct_version)
        LEFT JOIN analyses a USING(nct_id,nct_version) LEFT JOIN quantitative m USING(nct_id,nct_version)""")
    # These are unique group-level totals, not per-event category rows. Require
    # a bijective literal arm-label match, including nonexperimental competing
    # arm labels in the ambiguity test. Descriptions never infer equivalence.
    db.execute("""CREATE TABLE safety_arm_totals AS WITH arm_names AS (
        SELECT *,count(*) OVER(PARTITION BY nct_id,nct_version,b52_fold(arm_label)) label_count FROM prior_arms
        WHERE is_obsolete IS FALSE
      ), group_names AS (SELECT *,count(*) OVER(PARTITION BY nct_id,nct_version,b52_fold(title)) title_count
        FROM results_adverse_event_groups WHERE is_obsolete IS FALSE)
      SELECT a.nct_id,a.nct_version,a.ord arm_group_ord,g.group_id,g.serious_num_affected,g.serious_num_at_risk,
        g.serious_num_affected::DOUBLE/g.serious_num_at_risk sae_total_rate
        FROM arm_names a JOIN group_names g ON a.nct_id=g.nct_id AND a.nct_version=g.nct_version
          AND b52_fold(a.arm_label)=b52_fold(g.title)
        WHERE a.label_count=1 AND g.title_count=1 AND upper(a.arm_type)='EXPERIMENTAL'
          AND g.serious_num_at_risk>0 AND g.serious_num_affected BETWEEN 0 AND g.serious_num_at_risk""")


def create_pair_audit(db, pairs_path):
    db.execute(f"CREATE VIEW selected_pairs AS SELECT * FROM read_parquet({q(pairs_path)})")
    db.execute("""CREATE TABLE pair_audit AS SELECT s.*,p.selected_phase prior_phase,
        e.intervention_ord prior_intervention_ord,e.arm_group_ord prior_arm_group_ord,
        e.primary_candidate prior_primary,e.attribution_reason prior_attribution_reason,
        coalesce(s.target_primary AND e.primary_candidate AND
          ((s.target_phase='PHASE2' AND p.selected_phase='PHASE1') OR
           (s.target_phase='PHASE3' AND p.selected_phase IN ('PHASE1','PHASE2'))),false) eligible_contribution,
        CASE WHEN p.selected_phase IS NULL THEN 'selected_phase_not_pure_P1_P2'
          WHEN s.target_phase='PHASE2' AND p.selected_phase<>'PHASE1' THEN 'wrong_selected_prior_phase_for_target'
          WHEN NOT s.target_primary THEN 'target_attribution_unavailable'
          WHEN e.candidate_key IS NULL THEN 'name_not_retained_in_latest_whole_record'
          WHEN NOT e.primary_candidate THEN e.attribution_reason
          ELSE 'eligible_exact_recorded_name_candidate_not_verified_identity' END pair_reason
        FROM selected_pairs s LEFT JOIN selected_phases p ON s.prior_nct_id=p.nct_id AND s.prior_version=p.nct_version
        LEFT JOIN prior_exposure e ON s.prior_nct_id=e.nct_id AND s.prior_version=e.nct_version AND s.candidate_key=e.candidate_key""")


def phase_features(db, phase):
    """Only presence/compatible summaries; never pool outcome units or p effects."""
    db.execute(f"""CREATE TABLE contributions AS SELECT DISTINCT target_nct_id,prior_nct_id,prior_version,prior_arm_group_ord
        FROM pair_audit WHERE eligible_contribution AND prior_phase='PHASE{phase}'""")
    db.execute("""CREATE TABLE trial_contributions AS SELECT DISTINCT target_nct_id,prior_nct_id,prior_version FROM contributions""")
    known_status = "upper(c.overall_status) IN (" + ",".join(q(x) for x in KNOWN_STATUS) + ")"
    trial = db.execute(f"""SELECT t.target_nct_id,count(*) eligible_trials,
        count(DISTINCT (c.allocation,c.intervention_model,c.masking,c.primary_purpose)) FILTER(
          WHERE coalesce(c.allocation,c.intervention_model,c.masking,c.primary_purpose) IS NOT NULL) design_patterns,
        count(*) FILTER(WHERE upper(c.enrollment_type)='ACTUAL' AND c.enrollment_count>=0) actual_enrollment_known_trials,
        avg(c.enrollment_count) FILTER(WHERE upper(c.enrollment_type)='ACTUAL' AND c.enrollment_count>=0) actual_enrollment_mean,
        count(*) FILTER(WHERE {known_status}) status_known_trials,
        avg((upper(c.overall_status)='COMPLETED')::INT) FILTER(WHERE {known_status}) completed_fraction_known_status,
        avg((upper(c.overall_status) IN ('TERMINATED','WITHDRAWN'))::INT) FILTER(WHERE {known_status}) stopped_fraction_known_status,
        count(*) FILTER(WHERE r.primary_headers>0) primary_header_trials,
        count(*) FILTER(WHERE r.primary_analyses>0) primary_analysis_trials,
        count(*) FILTER(WHERE r.valid_pvalues>0) valid_pvalue_trials,
        count(*) FILTER(WHERE r.quantitative_values>0) quantitative_primary_trials
        FROM trial_contributions t JOIN prior_core c ON t.prior_nct_id=c.nct_id AND t.prior_version=c.nct_version
        LEFT JOIN result_coverage r ON t.prior_nct_id=r.nct_id AND t.prior_version=r.nct_version GROUP BY 1""").df()
    arms = db.execute("""SELECT t.target_nct_id,count(*) eligible_arms,
        count(DISTINCT a.description) FILTER(WHERE trim(a.description)<>'') recorded_regimens,
        count(s.sae_total_rate) sae_total_rate_arms,avg(s.sae_total_rate) sae_total_rate_mean
        FROM contributions t JOIN prior_arms a ON t.prior_nct_id=a.nct_id AND t.prior_version=a.nct_version AND t.prior_arm_group_ord=a.ord
        LEFT JOIN safety_arm_totals s ON t.prior_nct_id=s.nct_id AND t.prior_version=s.nct_version AND t.prior_arm_group_ord=s.arm_group_ord GROUP BY 1""").df()
    db.execute("DROP TABLE contributions")
    db.execute("DROP TABLE trial_contributions")
    frame = trial.merge(arms, on="target_nct_id", how="outer", validate="one_to_one")
    return frame.rename(columns={c: f"b52_p{phase}_{c}" for c in SUMMARY_FIELDS})


def assemble_features(targets, target_exposure, summaries):
    features = targets[base.KEYS + ["phase_category"]].copy()
    available = set(target_exposure.loc[target_exposure.primary_candidate, "nct_id"])
    features["b52_target_primary_name_available"] = features.nct_id.isin(available).astype(float)
    for phase in (1, 2):
        applicable = features.phase_category.isin(("PHASE2", "PHASE3") if phase == 1 else ("PHASE3",))
        features[f"b52_p{phase}_applicable"] = applicable.astype(float)
        features = features.merge(summaries[phase].rename(columns={"target_nct_id": "nct_id"}), on="nct_id", how="left", validate="one_to_one")
        for field in SUMMARY_FIELDS:
            col = f"b52_p{phase}_{field}"
            if col not in features:
                features[col] = np.nan
            features[col] = pd.to_numeric(features[col], errors="raise").astype(float)
            usable = applicable & features.nct_id.isin(available)
            # Zero is only a scoped count of eligible/reported evidence, never
            # an unreported clinical result, enrollment, or outcome estimate.
            if field not in ("actual_enrollment_mean", "completed_fraction_known_status", "stopped_fraction_known_status", "sae_total_rate_mean"):
                features.loc[usable, col] = features.loc[usable, col].fillna(0)
            features.loc[~usable, col] = np.nan
    return features[base.KEYS + list(FEATURES)]


def feature_parity():
    return {"numeric_allowlist": list(FEATURES), "primary_models_not_yet_implemented": True,
            "scope_gaps": ["First-public-name discovery misses names introduced only in later versions; not all possible linked drugs",
                           "No certified historical alias expansion: B25 acquired zero aliases; raw selected aliases are audit-only",
                           "Reciprocal single experimental attribution is deliberately narrower than broad B26 name overlap",
                           "Exact recorded name is not verified active ingredient, formulation, indication or clinical program",
                           "Numeric outcome values/effects/units/directions remain child evidence, not pooled predictors",
                           "Missing results do not imply negative efficacy; reporting counts measure source coverage",
                           "SAE mean is an unweighted descriptive mean of uniquely matched arm total rates, not pooled drug risk; follow-up differs",
                           "No text embedding, NLP, p<.05 working-drug grader, present-day chemical or approval feature"]}


def gate(path, data, base_data):
    """Optional later execution requires a named independent exact-hash gate."""
    value = json.loads(path.read_text())
    expected = {"task": "B52_PREFIT", "decision": "PASS_REAL_DATA_CHECKS", "allow_model_fits": True,
                "data_manifest_sha256": sha(data / "manifest.json"), "base_data_manifest_sha256": sha(base_data / "manifest.json"),
                "base_code_sha256": B48_SHA, "model_code_sha256": sha(Path(__file__)),
                "test_code_sha256": sha(ROOT / "tests/test_prior_phase_public_b52.py")}
    evaluator = value.get("evaluator")
    identity = re.sub(r"[^a-z0-9]", "", evaluator.rstrip("/").split("/")[-1].casefold()) if isinstance(evaluator, str) else ""
    if sha(Path(base.__file__)) != B48_SHA or not base.named_independent(value) or identity == "priorphasepublicb52" or value.get("allow_model_fits") is not True or any(value.get(k) != v for k, v in expected.items()):
        raise ValueError("Named independent exact B52/base data/code/test approval required")
    return value


def build_data(data, out, pilot_per_year=0):
    started = time.monotonic()
    auth, paths = authenticate(data)  # hashes before all row projections
    fresh(out)
    dump(out / "authenticated_inputs.json", auth)
    for folder in ("pairs", "cache"):
        (out / folder).mkdir()
    with connect() as db:
        db.execute(f"CREATE TABLE all_targets AS SELECT {','.join(base.KEYS)},phase_category FROM read_parquet({q(data/'feature_rows.parquet')})")
        unique(db, "all_targets", ["nct_id"])
        if db.execute("SELECT count(*) FROM all_targets").fetchone()[0] != 112938:
            raise ValueError("Full B48 target key count mismatch")
        suffix = f" QUALIFY row_number() OVER(PARTITION BY year(first_public_date),phase_category ORDER BY nct_id)<={int(pilot_per_year)}" if pilot_per_year else ""
        db.execute("CREATE TABLE targets AS SELECT * FROM all_targets" + suffix)
        export(db, "targets", out / "target_keys.parquet")
        db.execute(f"""CREATE TABLE first_keys AS SELECT nct_id,first_public_nct_version nct_version,first_public_date public_date
            FROM read_parquet({q(B12/'first_public_design_summary.parquet')}) WHERE first_public_date<DATE '2020-01-01'""")
        unique(db, "first_keys", ["nct_id"])
        # Only narrow first-version drug-name discovery, never all-version
        # result/text materialization or initial pure-phase restriction.
        db.execute(f"""CREATE TABLE discovery AS SELECT DISTINCT i.nct_id,k.public_date first_public_date,b52_name(i.intervention_name) candidate_key
            FROM read_parquet({q(B11/'interventions_clean.parquet')}) i JOIN first_keys k USING(nct_id,nct_version)
            WHERE i.adapter_version_public_date=k.public_date AND upper(i.intervention_type)='DRUG'
              AND i.is_obsolete IS FALSE AND b52_name(i.intervention_name) IS NOT NULL""")
        db.execute("CREATE TABLE target_keys AS SELECT nct_id,first_public_nct_version nct_version,first_public_date public_date FROM targets WHERE phase_category IN ('PHASE2','PHASE3')")
        for table, file in PROTOCOL.items():
            scoped_clean(db, B11 / file, "target_" + table, "target_keys")
            export(db, "target_" + table, out / "cache" / ("target_" + table + ".parquet"))
            db.execute(f"DROP TABLE target_{table}")
            db.execute(f"CREATE VIEW target_{table} AS SELECT * FROM read_parquet({q(out/'cache'/('target_'+table+'.parquet'))})")
        create_exposures(db, "target")
        export(db, "target_exposure", out / "target_exposure_audit.parquet")
        db.execute("CREATE TABLE core_keys(nct_id VARCHAR,nct_version BIGINT,public_date DATE,is_obsolete BOOLEAN)")
        undated = 0
        for path in paths["core"]:
            undated += db.execute(f"SELECT count(*) FROM read_parquet({q(path)}) c SEMI JOIN discovery USING(nct_id) WHERE last_update_post_date IS NULL").fetchone()[0]
            db.execute(f"""INSERT INTO core_keys SELECT c.nct_id,c.nct_version,c.last_update_post_date,c.is_obsolete
                FROM read_parquet({q(path)}) c SEMI JOIN discovery USING(nct_id)
                WHERE c.last_update_post_date<DATE '2020-01-01'""")
        unique(db, "core_keys", ["nct_id", "nct_version"])
        db.execute("CREATE TABLE selected_keys(nct_id VARCHAR,nct_version BIGINT,public_date DATE)")
        year_counts = []
        for year in range(2005, 2020):
            choose_records(db, year)
            year_counts.append({"year": year, "seed_name_pairs": db.execute("SELECT count(*) FROM seeds").fetchone()[0],
                                "selected_name_pairs": db.execute("SELECT count(*) FROM selected_year").fetchone()[0]})
            export(db, "selected_year", out / "pairs" / f"selected_{year}.parquet")
            db.execute("INSERT INTO selected_keys SELECT DISTINCT prior_nct_id,prior_version,prior_public_date FROM selected_year")
            db.execute("DROP TABLE selected_year")
            db.execute("DROP TABLE seeds")
        db.execute("CREATE TABLE dedup_keys AS SELECT DISTINCT * FROM selected_keys")
        db.execute("DROP TABLE selected_keys")
        db.execute("ALTER TABLE dedup_keys RENAME TO selected_keys")
        unique(db, "selected_keys", ["nct_id", "nct_version"])
        db.execute("DROP TABLE core_keys")
        export(db, "selected_keys", out / "selected_version_keys.parquet")
        db.execute("CREATE TABLE selected_phase_rows(nct_id VARCHAR,nct_version BIGINT,phase VARCHAR)")
        for path in paths["phases"]:
            db.execute(f"""INSERT INTO selected_phase_rows SELECT c.nct_id,c.nct_version,c.phase FROM read_parquet({q(path)}) c
                SEMI JOIN selected_keys USING(nct_id,nct_version) WHERE c.is_obsolete IS FALSE""")
        db.execute("""CREATE TABLE selected_phases AS SELECT k.nct_id,k.nct_version,
            CASE WHEN count(DISTINCT p.phase)=1 AND count(*) FILTER(WHERE p.phase IS NULL)=0
              AND max(p.phase) IN ('PHASE1','PHASE2') THEN max(p.phase) END selected_phase
            FROM selected_keys k LEFT JOIN selected_phase_rows p USING(nct_id,nct_version) GROUP BY 1,2""")
        export(db, "selected_phases", out / "selected_phase_audit.parquet")
        # Only selected pure-P1/P2 whole-record versions that can be used by at
        # least one distinct, later target are eligible result keys.
        pair_glob = out / "pairs/selected_*.parquet"
        db.execute(f"""CREATE TABLE result_keys AS SELECT DISTINCT k.* FROM selected_keys k JOIN selected_phases p USING(nct_id,nct_version)
            JOIN read_parquet({q(pair_glob)}) s ON s.prior_nct_id=k.nct_id AND s.prior_version=k.nct_version
            WHERE k.public_date<s.checkpoint_date AND k.public_date<DATE '2024-01-01' AND k.nct_id<>s.target_nct_id
              AND (p.selected_phase='PHASE1' OR (p.selected_phase='PHASE2' AND s.target_phase='PHASE3'))""")
        unique(db, "result_keys", ["nct_id", "nct_version"])
        export(db, "result_keys", out / "result_allowed_keys.parquet")
        for table, file in PROTOCOL.items():
            scoped_clean(db, B11 / file, "prior_" + table, "selected_keys")
            export(db, "prior_" + table, out / "cache" / ("prior_" + table + ".parquet"))
            db.execute(f"DROP TABLE prior_{table}")
            db.execute(f"CREATE VIEW prior_{table} AS SELECT * FROM read_parquet({q(out/'cache'/('prior_'+table+'.parquet'))})")
        create_exposures(db, "prior")
        export(db, "prior_exposure", out / "prior_exposure_audit.parquet")
        for table in RESULT_TABLES:
            scoped_clean(db, RESULTS / (table + "_clean.parquet"), table, "result_keys")
            export(db, table, out / "cache" / (table + ".parquet"))
            # Retain raw text/provenance without holding wide child payloads
            # across the remaining exports/aggregations.
            db.execute(f"DROP TABLE {table}")
            db.execute(f"CREATE VIEW {table} AS SELECT * FROM read_parquet({q(out/'cache'/(table+'.parquet'))})")
        db.execute("CREATE TABLE prior_core(nct_id VARCHAR,nct_version BIGINT,public_date DATE,overall_status VARCHAR,enrollment_count BIGINT,enrollment_type VARCHAR,allocation VARCHAR,intervention_model VARCHAR,masking VARCHAR,primary_purpose VARCHAR,brief_title VARCHAR,brief_summary VARCHAR,detailed_description VARCHAR,source_file VARCHAR)")
        for path in paths["core"]:
            db.execute(f"""INSERT INTO prior_core SELECT c.nct_id,c.nct_version,k.public_date,c.overall_status,c.enrollment_count,c.enrollment_type,
                c.allocation,c.intervention_model,c.masking,c.primary_purpose,c.brief_title,c.brief_summary,c.detailed_description,{q(path.name)}
                FROM read_parquet({q(path)}) c JOIN result_keys k USING(nct_id,nct_version)
                WHERE c.last_update_post_date=k.public_date AND c.last_update_post_date<DATE '2024-01-01' AND c.is_obsolete IS FALSE""")
        unique(db, "prior_core", ["nct_id", "nct_version"])
        if db.execute("SELECT count(*) FROM prior_core").fetchone()[0] != db.execute("SELECT count(*) FROM result_keys").fetchone()[0]:
            raise ValueError("Missing selected exact-version prior core record")
        export(db, "prior_core", out / "cache/prior_core.parquet")
        # Exact-version condition text, separate from ingredient/indication claims.
        for index, path in enumerate(paths["conditions"]):
            db.execute(f"CREATE TABLE condition_part AS SELECT c.*,{q(path.name)} source_file FROM read_parquet({q(path)}) c SEMI JOIN selected_keys USING(nct_id,nct_version)")
            export(db, "condition_part", out / "cache" / f"conditions_{index:02d}.parquet")
            db.execute("DROP TABLE condition_part")
        result_summary(db)
        export(db, "result_coverage", out / "result_coverage.parquet")
        export(db, "safety_arm_totals", out / "safety_arm_totals.parquet")
        summaries = {1: [], 2: []}
        reasons = []
        for year in range(2005, 2020):
            create_pair_audit(db, out / "pairs" / f"selected_{year}.parquet")
            export(db, "pair_audit", out / "pairs" / f"audited_{year}.parquet")
            reasons += [{"year": year, "reason": r, "rows": n, "targets": nt, "priors": np_}
                        for r, n, nt, np_ in db.execute("SELECT pair_reason,count(*),count(DISTINCT target_nct_id),count(DISTINCT prior_nct_id) FROM pair_audit GROUP BY 1").fetchall()]
            for phase in (1, 2):
                summaries[phase].append(phase_features(db, phase))
            db.execute("DROP TABLE pair_audit")
            db.execute("DROP VIEW selected_pairs")
        target_frame = db.execute("SELECT * FROM targets ORDER BY nct_id").df()
        exposure = db.execute("SELECT nct_id,primary_candidate FROM target_exposure").df()
        frames = {phase: pd.concat(parts, ignore_index=True) for phase, parts in summaries.items()}
        features = assemble_features(target_frame, exposure, frames)
        if len(features) != len(target_frame) or features.nct_id.duplicated().any():
            raise ValueError("B52 feature assembly lost target keys")
        features.to_parquet(out / "feature_rows.parquet", index=False)
        coverage = {"target_keys": len(features), "full_cleaned_keys": 112938, "pilot_per_year_phase": pilot_per_year,
                    "source_first_public_keys": db.execute("SELECT count(*) FROM first_keys").fetchone()[0],
                    "discovery_name_trial_rows": db.execute("SELECT count(*) FROM discovery").fetchone()[0],
                    "discovery_trials": db.execute("SELECT count(DISTINCT nct_id) FROM discovery").fetchone()[0],
                    "discovery_pre2005_trials": db.execute("SELECT count(DISTINCT nct_id) FROM discovery WHERE first_public_date<DATE '2005-01-01'").fetchone()[0],
                    "selected_versions": db.execute("SELECT count(*) FROM selected_keys").fetchone()[0],
                    "result_allowed_versions": db.execute("SELECT count(*) FROM result_keys").fetchone()[0],
                    "undated_core_versions_key_only": undated, "year_pairs": year_counts,
                    "target_attribution_reasons": [{"reason": r, "rows": n, "trials": nt} for r, n, nt in db.execute("SELECT attribution_reason,count(*),count(DISTINCT nct_id) FROM target_exposure GROUP BY 1").fetchall()],
                    "prior_attribution_reasons": [{"reason": r, "rows": n, "trials": nt} for r, n, nt in db.execute("SELECT attribution_reason,count(*),count(DISTINCT nct_id) FROM prior_exposure GROUP BY 1").fetchall()],
                    "pair_reason_counts": reasons,
                    "targets_with_eligible_p1": int(features.b52_p1_eligible_trials.fillna(0).gt(0).sum()),
                    "targets_with_eligible_p2": int(features.b52_p2_eligible_trials.fillna(0).gt(0).sum()),
                    "real_fits": 0}
        dump(out / "coverage.json", coverage)
    dump(out / "feature_parity.json", feature_parity())
    result = {"kind": "B52_data_pilot" if pilot_per_year else "B52_data", "policy": POLICY, "code_sha256": sha(Path(__file__)),
              "test_code_sha256": sha(ROOT / "tests/test_prior_phase_public_b52.py"), "authenticated": auth,
              "feature_allowlist": list(FEATURES), "coverage": coverage, "seconds": time.monotonic() - started,
              "output_sha256": {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob("*")) if p.is_file()}}
    dump(out / "manifest.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    data = sub.add_parser("data")
    data.add_argument("--base-data", type=Path, required=True)
    data.add_argument("--out", type=Path, required=True)
    data.add_argument("--pilot-per-year", type=int, default=0)
    args = parser.parse_args()
    if args.pilot_per_year < 0:
        parser.error("pilot must be nonnegative")
    result = build_data(args.base_data, args.out, args.pilot_per_year)
    print(json.dumps({"kind": result["kind"], "target_keys": result["coverage"]["target_keys"], "seconds": result["seconds"]}))


if __name__ == "__main__":
    main()
