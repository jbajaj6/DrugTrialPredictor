"""B48 pooled all-trial historical completion experiments, independently gated.

One inherited NCT per row, all phase categories; no link/arm/resource filter.
No B38 label projection, results access, 2024+ status projection or text NLP.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

for _key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_key] = "2"

import duckdb
import numpy as np
import pandas as pd

from . import completion_sponsor_b33 as b33
from .drug_level_candidates import normalize_drug_name

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data/processed"
B38 = PROCESSED / "b38_features_2026-11-27_v1"
B33 = PROCESSED / "b33_full_features_2026-11-27_v1"
B12 = PROCESSED / "anamnesis_first_public_design_full_b12_guidefix_2026-11-25"
B11 = PROCESSED / "anamnesis_full_b11a_repair2_2026-11-25"
INVENTORY = PROCESSED / "anamnesis_full_source_manifest_2026-11-25.json"
KEYS = ["nct_id", "first_public_nct_version", "first_public_date"]
YEARS = (2016, 2017, 2018, 2019)
OUTCOMES = ("reference", "unknown_zero", "three_year")
COHORTS = ("all", "pure123")
PURE_PHASES = ("PHASE1", "PHASE2", "PHASE3")
JAI_HISTORY = ("sponsor_prior_finished", "sponsor_prior_stop_rate", "sponsor_first_trial")
JAI_CAT = ("jai_elig_gender",)
JAI_NUM = ("jai_phase_ord", "jai_has_dmc", "jai_n_collaborators", "jai_start_year", "jai_n_conditions",
           "jai_n_drug_interventions", "jai_n_primary_outcomes", "jai_n_secondary_outcomes",
           "jai_has_placebo_arm", "jai_has_active_comparator", "jai_has_no_intervention_arm",
           "jai_elig_healthy_volunteers", "jai_elig_min_age_yrs", "jai_elig_max_age_yrs", "jai_elig_pediatric")
CAT = b33.CAT + JAI_CAT
DESIGN = b33.DESIGN + JAI_CAT + JAI_NUM
GROUPS = {"design": DESIGN, "design+sponsor": DESIGN + JAI_HISTORY}
MODELS = ("logistic", "random_forest", "hist_gradient_boosting")
CHILD_COUNTS = {"collaborators": "jai_n_collaborators", "conditions": "jai_n_conditions",
                "primary_outcomes": "jai_n_primary_outcomes", "secondary_outcomes": "jai_n_secondary_outcomes"}
MODEL_SETTINGS = {
    "logistic": {"C": 1, "max_iter": 1000, "random_state": 42, "class_weight": None},
    "random_forest": {"n_estimators": 1000, "min_samples_leaf": 5, "max_features": "sqrt", "random_state": 42, "n_jobs": 2, "class_weight": None},
    "hist_gradient_boosting": {"max_iter": 200, "learning_rate": .05, "max_leaf_nodes": 15, "min_samples_leaf": 20, "l2_regularization": 1, "random_state": 42, "early_stopping": False},
}
PINS = {
    B38 / "manifest.json": "25e35d6e20420350867ecb70b670e04b0326e1f46db9f86da9503e381a6fafad",
    B33 / "manifest.json": "d904fe7a2388b47e91eaf78e760a3ec98723fee6f1dfd054e787f2a39f130dd4",
    B12 / "manifest.json": "d5372be530387be471b5a70704ee68c0b7926b987ac12b28ec6bcb662ee17b68",
    B11 / "manifest.json": "1234ea8f82e60f077820db9c877d2a951b6281f6dea88e873a131b7396e35cbf",
    INVENTORY: "a1b318aafc861a6948a53d74fbffabd3694e82aa986d8227ddc14187edea2219",
    Path(b33.__file__): "4876ef4bde879cbfcb735bf42ff58634990c14925f0526c3cd1f5a0fd21e94ed",
    Path(__file__).with_name("drug_level_candidates.py"): "062eb5aec3aab88fbcb91e469793f0b0b1e238f031f1102d6230d0ec5977bbdd",
    ROOT.parent / "src/dtp/features.py": "31de4004d0cc48ba495b19e05bfa3b679e645931bbed66df7c693382ad19a915",
    ROOT.parent / "src/dtp/config.py": "7fe3ae5c4726c3958de2972c03e7a13118805f9cb41180f875b16a43bb9c6863",
    ROOT.parent / "sql/trials.sql": "51bf198cd0dcad82d275b84d1df466e9a70c055ee7d11eb643b3df596eb61448",
    ROOT.parent / "sql/sponsor_history.sql": "dd38777c585b3d994c7ae0d0b5fd4f8c3ece027df501b49482fcbb5732ad825f",
}
POLICY = {
    "task": "B48_all_112938_own_trial_completion_development_adaptive",
    "cohort": "all_B38_first_public_2005_2019_DRUG_keys_one_NCT_all_phases_no_link_arm_resource_requirement",
    "model_cohorts": {"all": "all112938_cleaned_keys", "pure123": "68623_exact_phase_category_PHASE1_PHASE2_PHASE3_pooled_filter_both_partitions_before_label_eligibility"},
    "cohort_comparison": "same_saved_pure123_validation_predictions_diagnostic_not_overall_different_population_AUC_comparison",
    "history": "accepted_all_interventional_B33_strict_publication_before_checkpoint_no_own_event",
    "jai_history": "prior_finished_completed_plus_stopped_first_trial_registered_zero_stoprate_fixed_Beta11_not_Jai_smoothing5_global2015_prior_or_enddate_filter",
    "design": list(DESIGN), "sponsor_features": list(JAI_HISTORY),
    "reference": "B15_B33_first_later_terminal_ACTUAL_conservative_date_guard_reversals_strict_before_observation_cutoff",
    "unknown_zero": "all_reference_unknowns_assumed_zero_at_each_split_observation_cutoff_not_confirmed_stopping",
    "three_year": "public_documentation_on_or_before_calendar_3yr_anniversary_horizon_strict_before_cutoff_invalid_or_reopened_by_anniversary_unknown_postanniversary_changes_ignored",
    "outcome_firewall": "target_scoped_keys_dates_before_status_projection_strictly_pre2024_no_B38_labels_no_results",
    "folds": list(YEARS), "evaluation_cutoff": "2024-01-01", "class_support": [100, 50, 10],
    "model_settings": MODEL_SETTINGS, "preprocessing": "train_only_numeric_median_missing_indicators_scaling_unknown_safe_dense_onehot",
    "uncertainty": "200_sponsor_cluster_pointwise_bootstrap_not_multiplicity_adjusted_missing_sponsor_separate_NCT_clusters",
    "resource_scope": "retrospective_current_identity_and_institution_annual_policy_not_strict_original_vintage",
    "budget": {"seconds": 3600, "threads": 2, "minimum_free_GiB": 8, "reserve_percent": 7, "pause_used_percent": 90, "additional_spend_usd": 0},
}


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def dump(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2, default=str, allow_nan=False) + "\n")


def q(value):
    return "'" + str(value).replace("'", "''") + "'"


def fresh(out):
    if out.resolve().parent != PROCESSED.resolve() or not out.name.startswith("b48_"):
        raise ValueError("Require fresh local data/processed/b48_* output")
    out.mkdir(exist_ok=False)


def finish(out, kind, **metadata):
    result = {"kind": kind, "policy": POLICY, "code_sha256": sha(Path(__file__)), **metadata,
              "output_sha256": {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob("*")) if p.is_file() and p != out / "manifest.json"}}
    dump(out / "manifest.json", result)
    return result


def verify(directory, kind=None, require_code=True):
    m = json.loads((directory / "manifest.json").read_text())
    if kind and m.get("kind") != kind:
        raise ValueError("Artifact kind mismatch")
    if require_code and (m.get("code_sha256") != sha(Path(__file__)) or m.get("policy") != POLICY):
        raise ValueError("Frozen B48 code/policy mismatch")
    for name, h in m.get("output_sha256", {}).items():
        path = directory / name
        path.resolve().relative_to(directory.resolve())
        if sha(path) != h:
            raise ValueError("Output SHA mismatch: " + name)
    if not m.get("output_sha256"):
        raise ValueError("Missing completed output inventory")
    return m


def authenticate():
    """Authenticate all used source files before any row values are projected."""
    hashes = {}
    def check(path, expected):
        actual = sha(path)
        if actual != expected:
            raise ValueError("Pinned input mismatch: " + str(path))
        hashes[str(path)] = actual
    for p, h in PINS.items():
        check(p, h)
    for directory, inventory_key, files in (
        (B38, "output_sha256", ["feature_rows.parquet", "input_keys.parquet"]),
        (B33, "output_sha256", ["events.parquet", "sponsor_cumulative.parquet"]),
        (B12, "output_sha256", ["first_public_design_summary.parquet"]),
        (B11, "output_files_sha256", ["arms_clean.parquet", "interventions_clean.parquet"]),
    ):
        m = json.loads((directory / "manifest.json").read_text())
        for f in files:
            check(directory / f, m[inventory_key][f])
    inventory = json.loads(INVENTORY.read_text())
    source_root = Path(inventory["source_root"])
    source_root.resolve().relative_to((ROOT / "data/raw/anamnesis").resolve())
    sources = {}
    for table in ("core", *CHILD_COUNTS):
        sources[table] = []
        for item in inventory["tables"][table]["files"]:
            p = source_root / item["relative_path"]
            p.resolve().relative_to(source_root.resolve())
            check(p, item["sha256"])
            sources[table].append(p)
    return {"sha256": hashes, "source_commit": inventory["source_commit"],
            "source_tables": {t: {"rows": inventory["tables"][t]["rows"], "parts": len(sources[t])} for t in sources},
            "b38_input_keys_sha256": sha(B38 / "input_keys.parquet")}, sources


def jai_history(rows):
    rows = rows.copy()
    missing = rows.sponsor_missing.eq(1) | rows.sponsor_registered.isna()
    rows["sponsor_prior_finished"] = (rows.sponsor_completed + rows.sponsor_stopped).where(~missing)
    rows["sponsor_prior_stop_rate"] = ((rows.sponsor_stopped + 1) / (rows.sponsor_prior_finished + 2)).where(~missing)
    rows["sponsor_first_trial"] = rows.sponsor_registered.eq(0).astype(float).where(~missing)
    if ((rows.sponsor_latest_availability.notna()) & (pd.to_datetime(rows.sponsor_latest_availability) >= pd.to_datetime(rows.first_public_date))).any():
        raise ValueError("Future/same-day sponsor history")
    return rows


def parse_age(value):
    if value is None or pd.isna(value):
        return np.nan
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(Years?|Months?|Weeks?|Days?|Hours?|Minutes?)\s*", str(value), flags=re.I)
    if not m:
        return np.nan
    units = {"year": 1, "month": 1 / 12, "week": 7 / 365, "day": 1 / 365, "hour": 1 / 8760, "minute": 1 / 525600}
    return float(m[1]) * units[m[2].lower().rstrip("s")]


def nullable_boolean(values):
    def one(value):
        if value is None or pd.isna(value):
            return np.nan
        text = str(value).strip().casefold()
        if text in ("true", "yes", "t", "1", "y"):
            return 1.
        if text in ("false", "no", "f", "0", "n"):
            return 0.
        return np.nan
    return values.map(one)


def derive_design(rows):
    rows = rows.copy()
    rows["jai_has_dmc"] = nullable_boolean(rows.oversight_has_dmc)
    rows["jai_elig_healthy_volunteers"] = nullable_boolean(rows.healthy_volunteers)
    rows["jai_elig_min_age_yrs"] = rows.minimum_age.map(parse_age)
    rows["jai_elig_max_age_yrs"] = rows.maximum_age.map(parse_age)
    rows["jai_elig_pediatric"] = rows.jai_elig_min_age_yrs.lt(18).astype(float).where(rows.jai_elig_min_age_yrs.notna())
    rows["jai_elig_gender"] = rows.sex.where(rows.sex.notna())
    rows["jai_start_year"] = pd.to_datetime(rows.start_date).dt.year.astype(float)
    phase = rows.phase_membership.fillna("").str.upper().str.replace(" ", "", regex=False).str.replace("|", "/", regex=False)
    order = {"EARLY_PHASE1": .5, "PHASE1": 1., "PHASE1/PHASE2": 1.5, "PHASE2": 2., "PHASE2/PHASE3": 2.5, "PHASE3": 3., "PHASE4": 4.}
    rows["jai_phase_ord"] = phase.map(order)
    return rows


def create_labels(db):
    """Source statuses are already target-scoped, dated and strictly pre2024."""
    valid_date = """upper(h.completion_date_type)='ACTUAL'
        AND CASE WHEN h.completion_date_precision='month' THEN date_trunc('month',h.completion_date)
                 WHEN h.completion_date_precision='day' THEN h.completion_date END>t.first_public_date
        AND CASE WHEN h.completion_date_precision='month' THEN last_day(h.completion_date)
                 WHEN h.completion_date_precision='day' THEN h.completion_date END<=h.post_date"""
    db.execute(f"""CREATE TABLE first_terminal AS SELECT * EXCLUDE(rn) FROM (
        SELECT h.*,t.first_public_date,coalesce(({valid_date}),false) valid_actual_date,
        row_number() OVER(PARTITION BY h.nct_id ORDER BY h.post_date,h.nct_version) rn
        FROM status_history h JOIN targets t USING(nct_id)
        WHERE h.post_date>t.first_public_date AND h.is_obsolete IS DISTINCT FROM TRUE
          AND upper(h.overall_status) IN ('COMPLETED','TERMINATED','WITHDRAWN')) WHERE rn=1""")
    db.execute("""CREATE TABLE reversals AS SELECT t.nct_id,min(h.post_date) reversal_date
        FROM first_terminal t JOIN status_history h USING(nct_id)
        WHERE h.post_date>t.post_date AND h.is_obsolete IS DISTINCT FROM TRUE
          AND (upper(h.overall_status) IN ('RECRUITING','ACTIVE_NOT_RECRUITING','NOT_YET_RECRUITING','ENROLLING_BY_INVITATION','SUSPENDED')
            OR (upper(t.overall_status)='COMPLETED' AND upper(h.overall_status) IN ('TERMINATED','WITHDRAWN'))
            OR (upper(t.overall_status) IN ('TERMINATED','WITHDRAWN') AND upper(h.overall_status)='COMPLETED')) GROUP BY 1""")
    db.execute(f"""CREATE TABLE invalid_completion AS SELECT h.nct_id,min(h.post_date) invalid_completion_date
        FROM status_history h JOIN targets t USING(nct_id) WHERE h.post_date>t.first_public_date
          AND h.is_obsolete IS DISTINCT FROM TRUE AND upper(h.overall_status)='COMPLETED'
          AND NOT coalesce(({valid_date}),false) GROUP BY 1""")
    db.execute("""CREATE TABLE contradictions AS SELECT nct_id,min(post_date) contradiction_date FROM (
        SELECT nct_id,post_date FROM status_history WHERE is_obsolete IS DISTINCT FROM TRUE
        GROUP BY 1,2 HAVING (bool_or(upper(overall_status)='COMPLETED') AND bool_or(upper(overall_status) IN ('TERMINATED','WITHDRAWN')))
          OR (bool_or(upper(overall_status) IN ('COMPLETED','TERMINATED','WITHDRAWN'))
              AND bool_or(upper(overall_status) IN ('RECRUITING','ACTIVE_NOT_RECRUITING','NOT_YET_RECRUITING','ENROLLING_BY_INVITATION','SUSPENDED')))) GROUP BY 1""")
    # Day-level public dates cannot order versions within the checkpoint day.
    # Any eligible terminal assertion already public by that day prevents a
    # later terminal record from being forecast as a fresh outcome.
    db.execute("""CREATE TABLE checkpoint_terminal AS SELECT h.nct_id,true known_terminal_at_checkpoint
        FROM status_history h JOIN targets t USING(nct_id)
        WHERE h.post_date<=t.first_public_date AND h.is_obsolete IS DISTINCT FROM TRUE
          AND upper(h.overall_status) IN ('COMPLETED','TERMINATED','WITHDRAWN') GROUP BY 1""")
    db.execute("""CREATE TABLE label_rows AS SELECT t.nct_id,t.first_public_date,
        f.post_date original_completion_label_date,f.nct_version terminal_version,
        f.overall_status first_terminal_status,
        CASE WHEN upper(f.overall_status) IN ('TERMINATED','WITHDRAWN') THEN 0
             WHEN upper(f.overall_status)='COMPLETED' AND f.valid_actual_date THEN 1 END original_completion_label,
        r.reversal_date original_reversal_date,i.invalid_completion_date,c.contradiction_date,
        coalesce(k.known_terminal_at_checkpoint,false) AS known_terminal_at_checkpoint
        FROM targets t LEFT JOIN first_terminal f USING(nct_id) LEFT JOIN reversals r USING(nct_id)
        LEFT JOIN invalid_completion i USING(nct_id) LEFT JOIN contradictions c USING(nct_id)
        LEFT JOIN checkpoint_terminal k USING(nct_id)""")


def outcomes_as_of(labels, cutoff):
    """Return separate original/reference/assumed/horizon labels and honest reasons."""
    cutoff = pd.Timestamp(cutoff)
    if cutoff > pd.Timestamp("2024-01-01"):
        raise ValueError("Final holdout boundary")
    f = labels.copy()
    date = pd.to_datetime(f.first_public_date)
    event = pd.to_datetime(f.original_completion_label_date)
    reversal = pd.to_datetime(f.original_reversal_date)
    preknown = f.known_terminal_at_checkpoint.fillna(False).astype(bool)
    observed = event.notna() & (event > date) & (event < cutoff)
    reopened = reversal.notna() & reversal.lt(cutoff)
    contradictory = pd.to_datetime(f.contradiction_date).lt(cutoff)
    good = observed & f.original_completion_label.notna() & ~reopened & ~contradictory & ~preknown
    f["reference_label"] = f.original_completion_label.where(good)
    reason = pd.Series("no_terminal_documentation_by_cutoff", index=f.index)
    reason.loc[observed & f.original_completion_label.isna()] = "invalid_first_completed_date"
    reason.loc[good & f.original_completion_label.eq(1)] = "confirmed_completed"
    reason.loc[good & f.original_completion_label.eq(0)] = "confirmed_terminated_or_withdrawn"
    reason.loc[reopened] = "reopened_or_contradictory_after_first_terminal"
    reason.loc[contradictory] = "contradictory_statuses_same_public_day"
    reason.loc[preknown] = "terminal_already_known_at_checkpoint"
    f["reference_reason"] = reason
    f["unknown_zero_label"] = f.reference_label.fillna(0)
    f["assumed_zero"] = f.reference_label.isna()
    f["unknown_zero_reason"] = reason.where(~f.assumed_zero, "assumed_zero__" + reason)
    horizon = date + pd.DateOffset(years=3)
    mature = horizon.lt(cutoff)
    invalid = pd.to_datetime(f.invalid_completion_date).le(horizon) | pd.to_datetime(f.contradiction_date).le(horizon) | reversal.le(horizon) | preknown
    positive = observed & event.le(horizon) & f.original_completion_label.eq(1) & ~invalid
    f["three_year_horizon"] = horizon
    f["three_year_mature"] = mature
    f["three_year_label"] = pd.Series(np.nan, index=f.index)
    f.loc[mature & ~invalid, "three_year_label"] = positive.loc[mature & ~invalid].astype(int)
    f["three_year_reason"] = np.select([~mature, preknown, mature & invalid, mature & positive],
        ["incomplete_three_calendar_year_followup", "terminal_already_known_at_checkpoint", "invalid_or_reopened_by_anniversary", "documented_completion_within_three_years"],
        default="no_documented_completion_within_three_years")
    # Keep original audit fields separate. Fit/scoring only ever receives one
    # selected experiment label; original labels are never features.
    return f


def feature_parity():
    return {"available_additional": list(JAI_CAT + JAI_NUM),
            "existing_historical_aliases": {"phase": "phase_membership", "sponsor_class": "lead_sponsor_class (raw historical class, not Jai collapsed grouping)", "allocation": "allocation", "intervention_model": "intervention_model", "masking": "masking", "primary_purpose": "primary_purpose", "number_of_arms": "arm_row_count (observed child rows, not AACT reported number)"},
            "unknown_not_in_predictors": {"n_mesh_terms": "MeSH tables lack version/public-date provenance", "n_disease_areas": "no eligible dated MeSH ancestors", "disease_area": "unknown without dated MeSH ancestors", "area_*": "all 15 disease-area indicators unknown without dated MeSH ancestors", "elig_len": "no text NLP authorized", "elig_n_inclusion": "no text NLP authorized", "elig_n_exclusion": "no text NLP authorized", "elig_biomarker": "no text NLP authorized"},
            "differences": ["First-public 2005–19 checkpoint cohort, not Jai final-status/start-date/90-day-registration-lag cohort", "Estimated enrollment only; no final enrollment", "Child absence is unknown, not automatically zero", "Start year is the first-version planned/recorded start year", "All-interventional B33 public-availability history rather than retrospective end dates", "Fixed Beta(1,1) rather than smoothing5 and future-pooled2015 stopped prior", "No disease text, embeddings, science/FDA/hype or post-start site features", "Fixed new model settings, no Jai randomized search, winsorization or balanced class weights"]}


def project_status_part(db, path):
    """Materialize allowed key/date scope BEFORE projecting any outcome column."""
    undated = db.execute(f"SELECT count(*) FROM read_parquet({q(path)}) c SEMI JOIN targets USING(nct_id) WHERE last_update_post_date IS NULL").fetchone()[0]
    db.execute(f"""CREATE TABLE allowed_status_keys AS SELECT c.nct_id,c.nct_version,
        CAST(c.last_update_post_date AS DATE) post_date FROM read_parquet({q(path)}) c
        SEMI JOIN targets t USING(nct_id) WHERE c.last_update_post_date<DATE '2024-01-01'""")
    db.execute(f"""INSERT INTO status_history SELECT c.nct_id,c.nct_version,k.post_date,c.overall_status,
        c.completion_date,c.completion_date_type,c.completion_date_precision,c.is_obsolete,{q(path.name)}
        FROM read_parquet({q(path)}) c JOIN allowed_status_keys k USING(nct_id,nct_version)
        WHERE c.last_update_post_date<DATE '2024-01-01'""")
    db.execute("DROP TABLE allowed_status_keys")
    return undated


def build_data(out, pilot_per_year=0):
    started = time.monotonic()
    auth, sources = authenticate()
    fresh(out)
    dump(out / "authenticated_inputs.json", auth)
    with b33.connect() as db:
        columns = KEYS + list(b33.DESIGN) + ["pure_phase", "phase_category", "sponsor_key", "sponsor_missing", "sponsor_registered", "sponsor_completed", "sponsor_stopped", "sponsor_latest_availability"]
        # No completion_label/date/reversal/finance field is projected from B38.
        db.execute(f"CREATE TABLE inherited AS SELECT {','.join(columns)} FROM read_parquet({q(B38/'feature_rows.parquet')})")
        if db.execute("SELECT count(*),count(DISTINCT nct_id) FROM inherited").fetchone() != (112938, 112938):
            raise ValueError("B38 full cohort key mismatch")
        if db.execute("SELECT count(*) FROM inherited WHERE first_public_date<DATE '2005-01-01' OR first_public_date>=DATE '2020-01-01'").fetchone()[0]:
            raise ValueError("B38 checkpoint window mismatch")
        suffix = f" QUALIFY row_number() OVER(PARTITION BY year(first_public_date),phase_category ORDER BY nct_id)<={int(pilot_per_year)}" if pilot_per_year else ""
        db.execute("CREATE TABLE inherited_selected AS SELECT * FROM inherited" + suffix)
        db.execute("CREATE TABLE targets AS SELECT nct_id,first_public_nct_version,first_public_date FROM inherited_selected")
        rows = db.execute("SELECT * FROM inherited_selected ORDER BY nct_id").df()
        # Replay the accepted all-interventional cumulative history on exact
        # first-public identities; this is not a drug-only history rebuild.
        identity_columns = ",".join(b33.IDENTITY_COLUMNS)
        db.execute(f"CREATE TABLE identities AS SELECT {identity_columns} FROM read_parquet({q(B12/'first_public_design_summary.parquet')}) WHERE first_public_date<DATE '2020-01-01'")
        db.execute("ALTER TABLE identities ADD COLUMN sponsor_key VARCHAR")
        db.create_function("b48_sponsor_key", b33.sponsor_key, ["VARCHAR"], "VARCHAR", null_handling="special")
        db.execute("UPDATE identities SET sponsor_key=b48_sponsor_key(lead_sponsor_name)")
        db.execute(f"CREATE VIEW sponsor_cumulative AS SELECT * FROM read_parquet({q(B33/'sponsor_cumulative.parquet')})")
        replay = b33.attach_sponsors(db, rows[KEYS].copy())
        check = rows.merge(replay[KEYS + ["sponsor_registered", "sponsor_completed", "sponsor_stopped", "sponsor_latest_availability"]], on=KEYS, validate="one_to_one", suffixes=("", "_replay"))
        for col in ("sponsor_registered", "sponsor_completed", "sponsor_stopped", "sponsor_latest_availability"):
            if not (check[col].eq(check[col + "_replay"]) | (check[col].isna() & check[col + "_replay"].isna())).all():
                raise ValueError("Accepted all-interventional sponsor replay mismatch: " + col)
        rows = jai_history(rows)
        # Exact first-version core metadata. Status is a separate filtered path.
        db.execute("CREATE TABLE first_design(nct_id VARCHAR,oversight_has_dmc BOOLEAN,sex VARCHAR,healthy_volunteers VARCHAR,minimum_age VARCHAR,maximum_age VARCHAR,start_date DATE,index_source_file VARCHAR)")
        db.execute("CREATE TABLE status_history(nct_id VARCHAR,nct_version BIGINT,post_date DATE,overall_status VARCHAR,completion_date DATE,completion_date_type VARCHAR,completion_date_precision VARCHAR,is_obsolete BOOLEAN,source_file VARCHAR)")
        undated = 0
        for path in sources["core"]:
            db.execute(f"""INSERT INTO first_design SELECT c.nct_id,c.oversight_has_dmc,c.sex,c.healthy_volunteers,
                c.minimum_age,c.maximum_age,c.start_date,{q(path.name)} FROM read_parquet({q(path)}) c
                JOIN targets t ON c.nct_id=t.nct_id AND c.nct_version=t.first_public_nct_version
                  AND c.last_update_post_date=t.first_public_date WHERE c.last_update_post_date<DATE '2020-01-01'""")
            undated += project_status_part(db, path)
        if db.execute("SELECT count(*),count(DISTINCT nct_id) FROM first_design").fetchone() != (len(rows), len(rows)):
            raise ValueError("Missing/duplicate exact first-version design metadata")
        if db.execute("SELECT count(*) FROM (SELECT nct_id,nct_version FROM status_history GROUP BY ALL HAVING count(*)>1)").fetchone()[0]:
            raise ValueError("Duplicate source status version")
        rows = rows.merge(db.execute("SELECT * FROM first_design").df(), on="nct_id", how="left", validate="one_to_one")
        rows = derive_design(rows)
        for table, feature in CHILD_COUNTS.items():
            parts = "[" + ",".join(q(p) for p in sources[table]) + "]"
            counted = db.execute(f"""SELECT c.nct_id,count(*) {feature} FROM read_parquet({parts}) c
                JOIN targets t ON c.nct_id=t.nct_id AND c.nct_version=t.first_public_nct_version GROUP BY 1""").df()
            rows = rows.merge(counted, on="nct_id", how="left", validate="one_to_one")
        for table, value in (("arms_clean", "arm_type"), ("interventions_clean", "intervention_name")):
            db.execute(f"""CREATE TABLE {table}_first AS SELECT c.*,t.first_public_date FROM read_parquet({q(B11/(table+'.parquet'))}) c
                JOIN targets t ON c.nct_id=t.nct_id AND c.nct_version=t.first_public_nct_version""")
            if db.execute(f"SELECT count(*) FROM {table}_first WHERE adapter_version_public_date IS DISTINCT FROM first_public_date").fetchone()[0]:
                raise ValueError("First-public child date mismatch")
        arms = db.execute("""SELECT nct_id,CASE WHEN count(arm_type)>0 THEN max(CASE WHEN upper(arm_type)='PLACEBO_COMPARATOR' THEN 1 ELSE 0 END) END jai_has_placebo_arm,
            CASE WHEN count(arm_type)>0 THEN max(CASE WHEN upper(arm_type)='ACTIVE_COMPARATOR' THEN 1 ELSE 0 END) END jai_has_active_comparator,
            CASE WHEN count(arm_type)>0 THEN max(CASE WHEN upper(arm_type)='NO_INTERVENTION' THEN 1 ELSE 0 END) END jai_has_no_intervention_arm FROM arms_clean_first GROUP BY 1""").df()
        drugs = db.execute("""SELECT nct_id,count(DISTINCT lower(intervention_name)) jai_n_drug_interventions
            FROM interventions_clean_first WHERE upper(intervention_type)='DRUG' GROUP BY 1""").df()
        rows = rows.merge(arms, on="nct_id", how="left", validate="one_to_one").merge(drugs, on="nct_id", how="left", validate="one_to_one")
        db.create_function("b48_name", normalize_drug_name, ["VARCHAR"], "VARCHAR", null_handling="special")
        db.execute("""CREATE TABLE candidate_names AS SELECT DISTINCT nct_id,b48_name(intervention_name) candidate_key
            FROM interventions_clean_first WHERE upper(intervention_type)='DRUG' AND b48_name(intervention_name) IS NOT NULL""")
        create_labels(db)
        labels = db.execute("SELECT * FROM label_rows ORDER BY nct_id").df()
        if len(labels) != len(rows) or labels.nct_id.duplicated().any():
            raise ValueError("Label audit did not preserve selected keys")
        feature_cols = KEYS + ["phase_category", "pure_phase"] + list(DESIGN + JAI_HISTORY)
        rows[feature_cols].to_parquet(out / "feature_rows.parquet", index=False)
        rows[KEYS].to_parquet(out / "input_keys.parquet", index=False)
        audit_cols = KEYS + ["sponsor_key", "sponsor_missing", "sponsor_registered", "sponsor_completed", "sponsor_stopped", "sponsor_latest_availability", "index_source_file"]
        rows[audit_cols].to_parquet(out / "identity_history_audit.parquet", index=False)
        labels.to_parquet(out / "label_rows.parquet", index=False)
        for table in ("status_history", "candidate_names"):
            db.execute(f"COPY {table} TO {q(out/(table+'.parquet'))} (FORMAT PARQUET)")
        dump(out / "feature_parity.json", feature_parity())
        names = db.execute("SELECT * FROM candidate_names").df()
        fold_counts = []
        (out / "folds").mkdir()
        for year in YEARS:
            for outcome in OUTCOMES:
                split = fold_rows(rows[KEYS + ["phase_category", "study_type"]], labels, year, outcome)
                for part, frame in split.items():
                    frame.to_parquet(out / "folds" / f"{year}_{outcome}_{part}.parquet", index=False)
                tr, va = split["train"], split["validation"]
                info = fold_support(tr, va)
                train_names = set(names.loc[names.nct_id.isin(tr.loc[tr.label.notna(), "nct_id"]), "candidate_key"])
                valid_names = set(names.loc[names.nct_id.isin(va.loc[va.label.notna(), "nct_id"]), "candidate_key"])
                fold_counts.append({"year": year, "outcome": outcome, **info,
                    "shared_nct_count": len(set(tr.nct_id) & set(va.nct_id)),
                    "shared_candidate_name_count": len(train_names & valid_names),
                    "candidate_name_overlap_interpretation": "recorded_name_audit_not_verified_drug_identity_no_link_filter",
                    "observation_days_validation_min": int((pd.Timestamp("2024-01-01") - pd.to_datetime(va.first_public_date)).dt.days.min()) if len(va) else None,
                    "observation_days_train_max": int((pd.Timestamp(f"{year}-01-01") - pd.to_datetime(tr.first_public_date)).dt.days.max()) if len(tr) else None})
        dump(out / "fold_support.json", fold_counts)
        counts = {"inherited_keys": 112938, "selected_keys": len(rows), "pilot_per_year_phase_category": pilot_per_year,
                  "phase_counts": rows.phase_category.value_counts(dropna=False).to_dict(), "no_arm_rows": int(rows.arm_rows_missing.sum()),
                  "study_type_counts": rows.study_type.fillna("UNKNOWN").value_counts().to_dict(),
                  "missing_sponsor": int(rows.sponsor_missing.sum()), "pre2024_status_versions": db.execute("SELECT count(*) FROM status_history").fetchone()[0],
                  "undated_versions_key_only_not_status_projected": undated, "name_rows_audit_only": len(names),
                  "sponsor_history_replay": "exact_equal_to_accepted_B38_all_interventional_B33", "real_fits": 0}
        dump(out / "counts.json", counts)
    return finish(out, "B48_data_pilot" if pilot_per_year else "B48_data", authenticated=auth,
                  feature_groups={k: list(v) for k, v in GROUPS.items()}, categorical=list(CAT),
                  counts=counts, seconds=time.monotonic() - started)


def fold_rows(features, labels, year, outcome):
    if outcome not in OUTCOMES or year not in YEARS:
        raise ValueError("Unfrozen outcome/year")
    results = {}
    for part, cutoff in (("train", f"{year}-01-01"), ("validation", "2024-01-01")):
        dates = pd.to_datetime(features.first_public_date)
        mask = dates.ge("2005-01-01") & dates.lt(f"{year}-01-01") if part == "train" else dates.ge(f"{year}-01-01") & dates.lt(f"{year+1}-01-01")
        selected = features.loc[mask].copy()
        asof = outcomes_as_of(labels[labels.nct_id.isin(selected.nct_id)], cutoff)
        cols = ["nct_id", "reference_label", "reference_reason", "assumed_zero", "unknown_zero_label", "unknown_zero_reason", "three_year_label", "three_year_reason", "three_year_mature", "three_year_horizon"]
        selected = selected.merge(asof[cols], on="nct_id", how="left", validate="one_to_one")
        selected["label"] = selected[outcome + "_label"]
        selected["label_reason"] = selected[outcome + "_reason"]
        selected["reference_unknown"] = selected.reference_label.isna()
        if outcome != "unknown_zero":
            selected["assumed_zero"] = False
        selected["observation_cutoff"] = pd.Timestamp(cutoff)
        results[part] = selected.sort_values("nct_id").reset_index(drop=True)
    if set(results["train"].nct_id) & set(results["validation"].nct_id):
        raise ValueError("Shared NCT across rolling partitions")
    return results


def fold_support(train, valid):
    info = {}
    for name, f in (("train", train), ("validation", valid)):
        known = f[f.label.notna()]
        info.update({f"{name}_checkpoints": len(f), f"{name}_eligible": len(known), f"{name}_unknown": int(f.label.isna().sum()),
                     f"{name}_positive": int(known.label.eq(1).sum()), f"{name}_negative": int(known.label.eq(0).sum()),
                     f"{name}_assumed_zero": int((known.assumed_zero & known.label.eq(0)).sum()),
                     f"{name}_confirmed_subset": int(known.reference_label.notna().sum())})
    info["estimable"] = info["train_eligible"] >= 100 and info["validation_eligible"] >= 50 and all(info[f"{part}_{label}"] >= 10 for part in ("train", "validation") for label in ("positive", "negative"))
    return info


def select_cohort(rows, cohort):
    if cohort not in COHORTS:
        raise ValueError("Unfrozen model cohort")
    return rows.copy() if cohort == "all" else rows.loc[rows.phase_category.isin(PURE_PHASES)].copy()


def key_signature(rows):
    ordered = rows.sort_values(KEYS)
    records = [[str(n), int(v), pd.Timestamp(d).date().isoformat()] for n, v, d in ordered[KEYS].itertuples(index=False, name=None)]
    return hashlib.sha256(json.dumps(records, separators=(",", ":")).encode()).hexdigest()


def model_fold_keys(data, year, outcome, cohort):
    # Cohort selection precedes known-label selection, preserving the unknown
    # funnel and applying exactly the same phase rule to both partitions.
    parts = {part: select_cohort(pd.read_parquet(data / "folds" / f"{year}_{outcome}_{part}.parquet"), cohort)
             for part in ("train", "validation")}
    if any(f.nct_id.duplicated().any() for f in parts.values()) or set(parts["train"].nct_id) & set(parts["validation"].nct_id):
        raise ValueError("Duplicate/shared NCT across model cohort partitions")
    return parts


def cohort_fold_binding(parts):
    return {"support": fold_support(parts["train"], parts["validation"]),
            "eligible_key_sha256": {part: key_signature(f.loc[f.label.notna()]) for part, f in parts.items()}}


def check_worker_cohort(freeze, cohort, year, train, valid):
    if cohort not in COHORTS or freeze.get("model_cohort") != cohort or year not in freeze["years"]:
        raise ValueError("Worker frozen model cohort/year mismatch")
    if any(len(select_cohort(f, cohort)) != len(f) for f in (train, valid)) or set(train.nct_id) & set(valid.nct_id):
        raise ValueError("Worker cohort membership/shared NCT mismatch")
    binding = freeze["cohort_folds"][str(year)]
    for part, f in (("train", train), ("validation", valid)):
        if f.label.isna().any() or len(f) != binding["support"][part + "_eligible"] or key_signature(f) != binding["eligible_key_sha256"][part]:
            raise ValueError("Worker frozen cohort keys mismatch")


def canonical_features(frame, columns):
    """Stateless dtype normalization; no statistics learned outside the pipeline."""
    f = frame[list(columns)].copy()
    for col in columns:
        if col in CAT:
            f[col] = f[col].astype(object).where(f[col].notna(), np.nan)
        else:
            f[col] = pd.to_numeric(f[col], errors="raise").astype(float)
    return f


def make_model(name, columns):
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
    if name not in MODELS:
        raise ValueError("Unfrozen classifier")
    if sha(Path(b33.__file__)) != PINS[Path(b33.__file__)]:
        raise ValueError("B33 fixed estimator helper changed")
    estimator = b33.make_model(name, False).named_steps["model"]
    if any(estimator.get_params()[k] != v for k, v in MODEL_SETTINGS[name].items()):
        raise ValueError("Fixed estimator settings mismatch")
    categorical = [c for c in columns if c in CAT]
    numeric = [c for c in columns if c not in CAT]
    pre = ColumnTransformer([
        ("numeric", Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)), ("scale", StandardScaler())]), numeric),
        ("categorical", Pipeline([("impute", SimpleImputer(strategy="constant", fill_value="__MISSING__", keep_empty_features=True)), ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), categorical),
    ], remainder="drop", sparse_threshold=0)
    return Pipeline([("normalize", FunctionTransformer(canonical_features, kw_args={"columns": list(columns)}, validate=False)),
                     ("preprocess", pre), ("model", estimator)])


def resource_join(rows, resources):
    """B49 publishes alternative exact and exact-or-probable tables, not sums."""
    m = verify(resources, "B49_resources", require_code=False)
    if m.get("input_keys_sha256") != sha(B38 / "input_keys.parquet"):
        raise ValueError("B49 key lineage mismatch")
    policy = m.get("policy", {})
    if policy.get("identity_retrospective") is not True or policy.get("institutional_policy_only") is not True or policy.get("original_vintage_approved") is not False:
        raise ValueError("B49 retrospective/policy qualifications missing")
    groups = dict(GROUPS)
    mappings = {}
    for scope in ("exact", "exact_probable"):
        cols = m.get("feature_groups", {}).get(scope)
        if not isinstance(cols, list) or not cols or len(cols) != len(set(cols)) or any(not re.fullmatch(r"b49_[A-Za-z][A-Za-z0-9_]*", c) or re.search(r"(?:target|outcome|label|status|nct|confidence|candidate|raw_name|match_method|audit|entity_id|relationship|date)", c, flags=re.I) for c in cols):
            raise ValueError("Invalid B49 numeric resource allowlist")
        wide = pd.read_parquet(resources / (scope + "_features.parquet"), columns=KEYS + cols)
        if len(wide) != 112938 or wide.nct_id.duplicated().any() or wide[KEYS].isna().any().any():
            raise ValueError("B49 must retain all112938 unique exact keys")
        for col in cols:
            if not pd.api.types.is_numeric_dtype(wide[col]) and not pd.api.types.is_bool_dtype(wide[col]):
                raise ValueError("Nonnumeric B49 predictor")
            if np.isinf(wide[col].astype(float)).any():
                raise ValueError("Infinite B49 predictor")
        rename = {c: "b49_" + scope + "__" + c.removeprefix("b49_") for c in cols}
        mappings[scope] = rename
        wide = wide.rename(columns=rename)
        for f in (rows, wide):
            f["first_public_date"] = pd.to_datetime(f.first_public_date)
        joined = rows.merge(wide, on=KEYS, how="left", validate="one_to_one", indicator=True)
        if len(joined) != len(rows) or not joined._merge.eq("both").all():
            raise ValueError("B49 exact-key join dropped/mismatched an index")
        rows = joined.drop(columns="_merge")
        groups["design+sponsor+" + scope] = DESIGN + JAI_HISTORY + tuple(rename.values())
    return rows, groups, {"manifest_sha256": sha(resources / "manifest.json"), "code_sha256": m["code_sha256"],
                           "policy": policy, "column_mapping": mappings, "manifest": m}


def named_independent(value):
    name = value.get("evaluator")
    identity = "".join(c for c in name.strip().rstrip("/").rsplit("/", 1)[-1].casefold() if c.isalnum()) if isinstance(name, str) else ""
    return value.get("independent") is True and bool(identity) and identity not in {
        "self", "builder", "coordinator", "root", "author", "moduleauthor", "alltrialsb48", "alltrialsresourcesb49",
        "crosscompletionbuilderb45", "institutionbuilderb43"}


def approval_gate(path, data, groups, outcomes, years, resources=None, cohort="all"):
    value = json.loads(path.read_text())
    expected = {"task": "B48_PREFIT", "decision": "PASS_REAL_DATA_CHECKS", "allow_model_fits": True,
                "data_manifest_sha256": sha(data / "manifest.json"), "model_code_sha256": sha(Path(__file__)),
                "test_code_sha256": sha(ROOT / "tests/test_all_trials_b48.py")}
    if not named_independent(value) or value.get("allow_model_fits") is not True or any(value.get(k) != v for k, v in expected.items()):
        raise ValueError("Named independent exact data/code/test prefit approval required")
    for requested, field, allowed in ((groups, "approved_groups", set(GROUPS) | {"design+sponsor+exact", "design+sponsor+exact_probable"}),
                                      (outcomes, "approved_outcomes", set(OUTCOMES)), (years, "approved_years", set(YEARS)),
                                      ([cohort], "approved_cohorts", set(COHORTS))):
        approved = value.get(field)
        if not isinstance(approved, list) or len(approved) != len(set(approved)) or not set(approved).issubset(allowed) or not set(requested).issubset(approved):
            raise ValueError("Requested scope outside independent approval")
    if any("+exact" in g for g in groups):
        if resources is None:
            raise ValueError("Resource groups require B49 artifacts")
        rm = json.loads((resources / "manifest.json").read_text())
        if value.get("resource_manifest_sha256") != sha(resources / "manifest.json") or value.get("resource_code_sha256") != rm["code_sha256"]:
            raise ValueError("B49 manifest/code not independently approved")
        resource_code = ROOT / "src/phase_by_phase/all_trials_resources_b49.py"
        resource_test = ROOT / "tests/test_all_trials_resources_b49.py"
        if sha(resource_code) != rm["code_sha256"] or value.get("resource_test_sha256") != sha(resource_test):
            raise ValueError("B49 current code/test approval mismatch")
    return value


def resource_guard(out, started):
    if time.monotonic() - started >= 3600:
        raise TimeoutError("B48 fixed3600second run cap")
    if shutil.disk_usage(out).free < 8 * 1024 ** 3:
        raise RuntimeError("B48 below8GiB free disk; preserve outputs and stop")
    sys.path.insert(0, str(ROOT / "harness"))
    import supervisor
    usage = supervisor.read_weekly_usage()
    supervisor.check_reserve(usage, reserve_percent=7, projected_percent=1, margin_percent=1)
    if usage["used_percent"] >= 90:
        raise RuntimeError("B48 conservative quota pause")
    with (out / "usage.jsonl").open("a") as f:
        f.write(json.dumps(usage) + "\n")


def labels_text(outcome):
    return {"reference": ("confirmed_completed", "confirmed_terminated_or_withdrawn"),
            "unknown_zero": ("confirmed_completed_by_observation_cutoff", "not_confirmed_completed_including_assumed_unknown_zero"),
            "three_year": ("documented_completion_within_three_calendar_years", "no_documented_completion_within_three_calendar_years")}[outcome]


def metrics(y, probability, outcome):
    from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
    y, p = np.asarray(y, dtype=int), np.asarray(probability, dtype=float)
    positive, negative = labels_text(outcome)
    result = {"n": len(y), "positive": int((y == 1).sum()), "negative": int((y == 0).sum()),
              "positive_label": positive, "negative_label": negative}
    if not len(y) or len(set(y)) != 2:
        return {**result, "estimable": False, "reason": "no_rows_or_single_class"}
    if not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("Invalid fitted probabilities")
    calibration = []
    bins = np.minimum((p * 10).astype(int), 9)
    for i in range(10):
        mask = bins == i
        if mask.any():
            calibration.append({"bin": i, "n": int(mask.sum()), "mean_probability": float(p[mask].mean()), "observed_rate": float(y[mask].mean())})
    return {**result, "estimable": True, "roc_auc": float(roc_auc_score(y, p)), "roc_auc_negative": float(roc_auc_score(1 - y, 1 - p)),
            "ap_positive": float(average_precision_score(y, p)), "ap_negative": float(average_precision_score(1 - y, 1 - p)),
            "brier": float(brier_score_loss(y, p)), "log_loss": float(log_loss(y, p, labels=[0, 1])), "calibration": calibration}


def sponsor_intervals(frame, draws=200):
    groups = sorted(frame.uncertainty_group.unique())
    if len(groups) < 2 or frame.label.nunique() != 2:
        return {"estimable": False, "groups": len(groups)}
    rng = np.random.default_rng(42)
    positions = {g: np.flatnonzero(frame.uncertainty_group.to_numpy() == g) for g in groups}
    values = defaultdict(list)
    y, p = frame.label.to_numpy(), frame.probability.to_numpy()
    from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
    for _ in range(draws):
        idx = np.concatenate([positions[g] for g in rng.choice(groups, len(groups), replace=True)])
        yy, pp = y[idx], p[idx]
        if len(set(yy)) != 2:
            continue
        for name, value in {"roc_auc": roc_auc_score(yy, pp), "ap_positive": average_precision_score(yy, pp),
                            "ap_negative": average_precision_score(1 - yy, 1 - pp), "brier": brier_score_loss(yy, pp),
                            "log_loss": log_loss(yy, pp, labels=[0, 1])}.items():
            values[name].append(float(value))
    return {"estimable": bool(values), "method": POLICY["uncertainty"], "groups": len(groups),
            "requested_draws": draws, "valid_draws": len(values.get("roc_auc", [])),
            "intervals": {k: [float(v) for v in np.quantile(vs, [.025, .975])] for k, vs in values.items()}}


def diagnostics(pred):
    result = []
    outcome = pred.outcome.iloc[0]
    for field in ("year", "phase_category", "study_type"):
        for value, f in pred.groupby(field, dropna=False):
            result.append({"field": field, "value": str(value), "metrics": metrics(f.label, f.probability, outcome)})
    interventional = pred[pred.study_type.fillna("").str.upper().eq("INTERVENTIONAL")]
    pure = select_cohort(pred, "pure123")
    confirmed = pred[pred.reference_label.notna()]
    result.append({"field": "interventional_only_same_saved_predictions", "metrics": metrics(interventional.label, interventional.probability, outcome)})
    result.append({"field": "pure123_same_saved_validation_predictions", "key_sha256": key_signature(pure),
                   "interpretation": "common_pure_validation_population_compare_only_matching_keys_years_outcome_model_group_not_overall_different_cohort_AUC",
                   "metrics": metrics(pure.label, pure.probability, outcome)})
    result.append({"field": "confirmed_subset_same_experiment_target", "metrics": metrics(confirmed.label, confirmed.probability, outcome)})
    result.append({"field": "confirmed_subset_reference_target_diagnostic_not_primary_C_target", "metrics": metrics(confirmed.reference_label, confirmed.probability, "reference")})
    return result


def baseline_predictions(train, valid):
    prevalence = float(train.label.mean())
    usable = train.phase_category.notna() & ~train.phase_category.eq("MISSING_PHASE")
    phase_rates = train.loc[usable].groupby("phase_category").label.mean()
    return {"train_prevalence": np.full(len(valid), prevalence),
            "train_phase_category_rate": valid.phase_category.map(phase_rates).fillna(prevalence).to_numpy(dtype=float)}


def fit_worker(out, cell, data, approval, name, group, resources=None, cohort="all", year=None):
    freeze = json.loads((out / "freeze.json").read_text())
    approval_gate(approval, data, freeze["selected_groups"], freeze["outcomes"], freeze["years"], resources, cohort)
    if freeze["code_sha256"] != sha(Path(__file__)) or freeze["approval_sha256"] != sha(approval) or cell.resolve().parent != out.resolve():
        raise ValueError("Worker freeze/cell mismatch")
    check_worker_cohort(freeze, cohort, year, pd.read_parquet(cell / "training_keys.parquet"), pd.read_parquet(cell / "validation_keys.parquet"))
    from threadpoolctl import threadpool_limits
    import joblib
    columns = freeze["feature_groups"][group]
    train = pd.read_parquet(cell / "training_features.parquet")
    valid = pd.read_parquet(cell / "validation_features.parquet")
    model = make_model(name, columns)
    with threadpool_limits(limits=2):
        model.fit(train[columns], train.label.astype(int))
        p = model.predict_proba(valid[columns])[:, 1]
    joblib.dump(model, cell / "model.joblib", compress=3)
    np.save(cell / "probabilities.npy", p)


def run_worker(out, cell, data, approval, name, group, resources, started, cohort, year):
    command = [sys.executable, "-m", "phase_by_phase.all_trials_b48", "fit-worker", "--out", str(out), "--cell", str(cell),
               "--data", str(data), "--approval", str(approval), "--model", name, "--group", group,
               "--cohort", cohort, "--year", str(year)]
    if resources:
        command += ["--resources", str(resources)]
    with (cell / "fit.log").open("w") as f:
        process = subprocess.Popen(command, stdout=f, stderr=f)
        try:
            while True:
                remaining = 3600 - (time.monotonic() - started)
                if remaining <= 0:
                    raise TimeoutError("B48run time cap during cancellable fit")
                try:
                    status = process.wait(timeout=min(30, remaining))
                except subprocess.TimeoutExpired:
                    resource_guard(out, started)
                    continue
                if status:
                    raise RuntimeError(f"B48worker exit{status}: {cell/'fit.log'}")
                resource_guard(out, started)
                break
        except BaseException:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            raise


def model_run(data, approval, out, outcome, scope="core", years=YEARS, resources=None, cohort="all"):
    if outcome not in OUTCOMES or tuple(years) not in ((2016,), YEARS) or scope not in ("core", "resources", "all") or cohort not in COHORTS:
        raise ValueError("Fixed outcome/scope/years only")
    started = time.monotonic()
    dm = verify(data)
    if dm["kind"] not in ("B48_data", "B48_data_pilot"):
        raise ValueError("Not a B48 data artifact")
    if dm["kind"] == "B48_data_pilot" and (tuple(years) != (2016,) or scope != "core"):
        raise ValueError("Pilot permits only independently approved core2016 fits")
    rows = pd.read_parquet(data / "feature_rows.parquet")
    identities = pd.read_parquet(data / "identity_history_audit.parquet", columns=KEYS + ["sponsor_key"])
    rows = rows.merge(identities, on=KEYS, how="left", validate="one_to_one")
    groups, resource_metadata = dict(GROUPS), None
    if resources:
        rows, groups, resource_metadata = resource_join(rows, resources)
    selected = list(GROUPS) if scope == "core" else ["design+sponsor+exact", "design+sponsor+exact_probable"] if scope == "resources" else list(groups)
    if any(g not in groups for g in selected) or (scope in ("resources", "all") and resources is None):
        raise ValueError("Requested resource scope is not ready")
    cohort_rows = select_cohort(rows, cohort)
    if dm["kind"] == "B48_data" and (len(rows) != 112938 or len(cohort_rows) != (112938 if cohort == "all" else 68623)):
        raise ValueError("Full model cohort count mismatch")
    cohort_folds = {str(year): cohort_fold_binding(model_fold_keys(data, year, outcome, cohort)) for year in years}
    gate = approval_gate(approval, data, selected, [outcome], years, resources, cohort)
    fresh(out)
    freeze = {"policy": POLICY, "code_sha256": sha(Path(__file__)), "test_code_sha256": sha(ROOT / "tests/test_all_trials_b48.py"),
              "data_manifest_sha256": sha(data / "manifest.json"), "data_outputs": dm["output_sha256"],
              "approval_sha256": sha(approval), "approval": gate, "feature_groups": {k: list(v) for k, v in groups.items()},
              "selected_groups": selected, "outcomes": [outcome], "years": list(years), "model_settings": MODEL_SETTINGS,
              "scope": scope, "model_cohort": cohort, "cleaned_keys": len(rows), "model_cohort_keys": len(cohort_rows),
              "model_cohort_key_sha256": key_signature(cohort_rows), "cohort_folds": cohort_folds,
              "resources": resource_metadata, "baseline_models": ["train_prevalence", "train_phase_category_rate"],
              "prior_scores_seen": "B38/B43/B46_development_adaptive_no_final_holdout", "parity": feature_parity()}
    dump(out / "freeze.json", freeze)  # before any baseline prediction or fit
    reports, all_predictions, coverage = [], [], []
    for year in years:
        partitions = []
        full_keys = []
        selected_folds = model_fold_keys(data, year, outcome, cohort)
        for part in ("train", "validation"):
            keys = selected_folds[part]
            full_keys.append(keys.copy())
            keys = keys[keys.label.notna()].copy()
            if keys.nct_id.duplicated().any():
                raise ValueError("Duplicate trial rows in fitting fold")
            meta_cols = set(keys.columns) - set(KEYS)
            block = rows.drop(columns=[c for c in meta_cols if c in rows.columns])
            joined = keys.merge(block, on=KEYS, how="left", validate="one_to_one", indicator=True)
            if not joined._merge.eq("both").all():
                raise ValueError("Missing model feature key")
            joined = joined.drop(columns="_merge")
            joined["uncertainty_group"] = joined.sponsor_key.where(joined.sponsor_key.notna(), "missing_nct:" + joined.nct_id)
            partitions.append(joined)
        tr, va = partitions
        support = fold_support(*full_keys)
        coverage.append({"year": year, "outcome": outcome, **support})
        dump(out / "coverage.json", coverage)
        if not support["estimable"]:
            reports.append({"year": year, "outcome": outcome, "decision": "not_estimable_support", "support": support})
            dump(out / "reports.json", reports)
            continue
        audit_columns = KEYS + ["phase_category", "study_type", "reference_label", "reference_unknown", "assumed_zero", "three_year_mature", "label", "label_reason", "observation_cutoff", "uncertainty_group"]
        tr[audit_columns].to_parquet(out / f"{year}_training_keys.parquet", index=False)
        va[audit_columns].to_parquet(out / f"{year}_validation_keys.parquet", index=False)
        baseline_p = baseline_predictions(tr, va)
        for name, p in baseline_p.items():
            pred = va[audit_columns].assign(probability=p, outcome=outcome, model=name, feature_group="baseline", year=year)
            report = {"year": year, "outcome": outcome, "model": name, "feature_group": "baseline", "metrics": metrics(pred.label, pred.probability, outcome),
                      "uncertainty": sponsor_intervals(pred), "diagnostics": diagnostics(pred), "support": support}
            pred.to_parquet(out / f"{year}_{name}_predictions.parquet", index=False)
            reports.append(report)
            all_predictions.append(pred)
        for group in selected:
            columns = list(groups[group])
            for name in MODELS:
                resource_guard(out, started)
                cell = out / f"{year}_{outcome}_{name}_{group.replace('+','_')}"
                cell.mkdir()
                tr[columns + ["label"]].to_parquet(cell / "training_features.parquet", index=False)
                va[columns].to_parquet(cell / "validation_features.parquet", index=False)
                tr[audit_columns].to_parquet(cell / "training_keys.parquet", index=False)
                va[audit_columns].to_parquet(cell / "validation_keys.parquet", index=False)
                t = time.monotonic()
                run_worker(out, cell, data, approval, name, group, resources, started, cohort, year)
                pred = va[audit_columns].assign(probability=np.load(cell / "probabilities.npy", allow_pickle=False), outcome=outcome, model=name, feature_group=group, year=year)
                pred.to_parquet(cell / "predictions.parquet", index=False)
                report = {"year": year, "outcome": outcome, "model": name, "feature_group": group, "support": support,
                          "metrics": metrics(pred.label, pred.probability, outcome), "uncertainty": sponsor_intervals(pred),
                          "diagnostics": diagnostics(pred), "seconds": time.monotonic() - t}
                dump(cell / "report.json", report)
                dump(cell / "manifest.json", {"freeze_sha256": sha(out / "freeze.json"), "output_sha256": {p.name: sha(p) for p in sorted(cell.iterdir()) if p.is_file()}})
                reports.append(report)
                all_predictions.append(pred)
                dump(out / "reports.json", reports)
                print(json.dumps({"year": year, "outcome": outcome, "model": name, "group": group,
                                  "auc": report["metrics"].get("roc_auc"), "n": len(pred), "seconds": report["seconds"]}), flush=True)
    aggregate = []
    if all_predictions:
        combined = pd.concat(all_predictions, ignore_index=True)
        combined.to_parquet(out / "validation_predictions.parquet", index=False)
        for (name, group), pred in combined.groupby(["model", "feature_group"]):
            aggregate.append({"outcome": outcome, "model": name, "feature_group": group,
                              "fold_years": sorted(pred.year.unique().tolist()), "metrics": metrics(pred.label, pred.probability, outcome),
                              "uncertainty": sponsor_intervals(pred), "diagnostics": diagnostics(pred)})
    dump(out / "aggregate_metrics.json", aggregate)
    dump(out / "reports.json", reports)
    return finish(out, "B48_models", freeze_sha256=sha(out / "freeze.json"),
                  model_cohort=cohort, model_cohort_keys=len(cohort_rows), scope=scope,
                  actual_fits=sum(r.get("model") in MODELS for r in reports), seconds=time.monotonic() - started)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    data = sub.add_parser("data")
    data.add_argument("--out", type=Path, required=True)
    data.add_argument("--pilot-per-year", type=int, default=0)
    models = sub.add_parser("models")
    models.add_argument("--data", type=Path, required=True)
    models.add_argument("--approval", type=Path, required=True)
    models.add_argument("--out", type=Path, required=True)
    models.add_argument("--outcome", choices=OUTCOMES, required=True)
    models.add_argument("--scope", choices=("core", "resources", "all"), default="core")
    models.add_argument("--cohort", choices=COHORTS, default="all")
    models.add_argument("--pilot-year", action="store_true")
    models.add_argument("--resources", type=Path)
    worker = sub.add_parser("fit-worker")
    for name in ("out", "cell", "data", "approval"):
        worker.add_argument("--" + name, type=Path, required=True)
    worker.add_argument("--model", choices=MODELS, required=True)
    worker.add_argument("--group", required=True)
    worker.add_argument("--resources", type=Path)
    worker.add_argument("--cohort", choices=COHORTS, required=True)
    worker.add_argument("--year", type=int, choices=YEARS, required=True)
    args = parser.parse_args()
    if args.stage == "data":
        if args.pilot_per_year < 0:
            parser.error("pilot must be nonnegative")
        result = build_data(args.out, args.pilot_per_year)
    elif args.stage == "models":
        result = model_run(args.data, args.approval, args.out, args.outcome, args.scope, (2016,) if args.pilot_year else YEARS, args.resources, args.cohort)
    else:
        fit_worker(args.out, args.cell, args.data, args.approval, args.model, args.group, args.resources, args.cohort, args.year)
        return
    print(json.dumps({"kind": result["kind"], "counts": result.get("counts"), "actual_fits": result.get("actual_fits", 0), "seconds": result["seconds"]}, default=str))


if __name__ == "__main__":
    main()
