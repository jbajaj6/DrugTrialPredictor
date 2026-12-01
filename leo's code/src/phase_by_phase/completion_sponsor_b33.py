"""B33 completion-only development experiment with strictly historical sponsors.

No results-child inputs, significance columns, or 2024+ outcome projections.
Run `features`, then `models`; every stage refuses overwrite and authenticates
its inputs. Model cells are independent checkpoints and can be reused only
through a checksummed completed run, never by trusting a partial file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import time

# Bound BLAS/OpenMP before numpy/sklearn imports, including subprocess entry.
for _variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_variable] = "2"

import duckdb
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data/processed"
B15 = PROCESSED / "anamnesis_rolling_b15_full_v1_2026-11-25"
B12 = PROCESSED / "anamnesis_first_public_design_full_b12_guidefix_2026-11-25"
INVENTORY = PROCESSED / "anamnesis_full_source_manifest_2026-11-25.json"
PINS = {
    "b15_manifest": "11aa4e90dc5c4a0abc4cf469078c82078cf1c3b69520b6371061f5ff40fe1ca2",
    "b15_rows": "91c5bdc96a9f4fee6d53cd2d884338c614962f1b9ce1a698ad6ba9b883fe2912",
    "b12_manifest": "d5372be530387be471b5a70704ee68c0b7926b987ac12b28ec6bcb662ee17b68",
    "b12_design": "8e5e716d9d8dbe0386ef541feb93af6a25a4e53bb14aad62ebd9adc80d3b0a7a",
    "inventory": "a1b318aafc861a6948a53d74fbffabd3694e82aa986d8227ddc14187edea2219",
}
PHASES = ("PHASE1", "PHASE2", "PHASE3")
YEARS = (2016, 2017, 2018, 2019)
CAT = ("study_type", "allocation", "intervention_model", "primary_purpose", "masking", "lead_sponsor_class", "phase_membership")
NUM = ("estimated_enrollment_count", "arm_row_count", "experimental_arm_count", "placebo_arm_count", "intervention_row_count", "drug_intervention_count", "arm_intervention_link_row_count", "resolved_link_count", "unresolved_link_count", "intervention_alias_row_count", "unresolved_alias_count", "phase_row_count", "phase_missing_value_count", "arm_missing_type_count", "intervention_missing_type_count")
FLAGS = ("estimated_enrollment_missing", "phase_rows_missing", "arm_rows_missing", "intervention_rows_missing", "link_rows_missing", "alias_rows_missing")
DESIGN = CAT + NUM + FLAGS
LABEL_COLUMNS = ("nct_id", "first_public_nct_version", "first_public_date", "pure_phase", "completion_label", "completion_label_date", "reversal_date")
IDENTITY_COLUMNS = ("nct_id", "first_public_nct_version", "first_public_date", "lead_sponsor_name", "archive_left_truncated", "study_first_post_date", "adapter_core_source_file", "study_type")
SPONSOR = ("sponsor_missing", "sponsor_history_empty", "sponsor_registered", "sponsor_completed", "sponsor_stopped", "sponsor_workload", "sponsor_left_truncated", "sponsor_left_truncation_unknown", "sponsor_completed_rate_beta11", "sponsor_stopped_rate_beta11")
MODELS = ("prevalence", "phase_rate", "logistic", "random_forest", "hist_gradient_boosting")
POLICY = {
    "experiment": "B33_development_adaptive_completion_only",
    "identity": "first_public_exact_trim_casefold_no_acquisition_mapping",
    "availability": "latest_public_version_strictly_before_target_first_public_date",
    "same_day_order": "highest_nct_version_within_history_NCT_day; first identity lowest version",
    "stopped": ["TERMINATED", "WITHDRAWN"],
    "prior": "fixed_Beta(1,1)_completed_vs_stopped; no_future_or_global_statistics",
    "workload": "registered_minus_currently_known_completed_minus_currently_known_stopped",
    "holdout": "sealed; B15_completion_only_pre2024_labels_reused",
    "seed": 42, "rf_trees": 1000, "rf_min_leaf": 5, "rf_jobs": 2,
    "hgb_iterations": 200, "hgb_lr": .05, "hgb_leaves": 15, "hgb_min_leaf": 20, "hgb_l2": 1,
    "class_weight": None, "support": [100, 50, 10],
    "duckdb_memory": "2GB", "threads": 2, "spill": False,
}


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def quote(value: object) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, default=str, allow_nan=False) + "\n")


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET memory_limit='2GB'")
    con.execute("SET threads=2")
    con.execute("SET max_temp_directory_size='0B'")
    return con


def authenticate_inputs() -> tuple[dict, list[Path]]:
    """Hash every pinned file and used core part BEFORE any row read."""
    paths = {"b15_manifest": B15 / "manifest.json", "b15_rows": B15 / "development_rows.parquet", "b12_manifest": B12 / "manifest.json", "b12_design": B12 / "first_public_design_summary.parquet", "inventory": INVENTORY}
    actual = {}
    for name, path in paths.items():
        actual[name] = digest(path)
        if actual[name] != PINS[name]:
            raise ValueError(f"Pinned hash mismatch: {name}")
    inventory = json.loads(INVENTORY.read_text())
    design_manifest = json.loads(paths["b12_manifest"].read_text())
    root = Path(inventory["source_root"])
    if design_manifest["source_root"] != str(root) or inventory["source_commit"] != design_manifest["source_commit"]:
        raise ValueError("Source root/commit mismatch")
    parts = inventory["tables"]["core"]["files"]
    files = [root / part["relative_path"] for part in parts]
    if set(files) != set((root / "core").glob("*.parquet")):
        raise ValueError("Core part set mismatch")
    for part, path in zip(parts, files):
        h = digest(path)
        if h != part["sha256"] or h != design_manifest["verified_input_sha256"].get(part["relative_path"]):
            raise ValueError(f"Core hash mismatch: {path.name}")
        actual[part["relative_path"]] = h
    return {"sha256": actual, "source_root": str(root), "source_commit": inventory["source_commit"]}, files


def sponsor_key(value: object) -> str | None:
    if value is None or pd.isna(value) or not str(value).strip():
        return None
    return str(value).strip().casefold()


def create_events(con: duckdb.DuckDBPyConnection, identities: pd.DataFrame, core_query: str) -> None:
    """Compact per-NCT category transitions; later reversals add negative deltas.

    identities has first-public keys only. No current sponsor name is scanned.
    Core query is a pre-2020 status-only projection in production.
    """
    identities = identities.copy()
    identities["sponsor_key"] = identities.lead_sponsor_name.map(sponsor_key)
    if identities.nct_id.duplicated().any():
        raise ValueError("Duplicate first-public identity")
    con.register("identity_input", identities)
    con.execute("CREATE TABLE identities AS SELECT * FROM identity_input")
    con.execute(f"""CREATE TABLE history_versions AS
        SELECT c.nct_id,c.nct_version,c.post_date,c.overall_status,c.source_file,
               i.sponsor_key,i.first_public_date,i.first_public_nct_version,
               i.archive_left_truncated
        FROM ({core_query}) c JOIN identities i USING(nct_id)
        WHERE upper(i.study_type)='INTERVENTIONAL' AND i.sponsor_key IS NOT NULL
          AND c.post_date >= i.first_public_date AND c.post_date < DATE '2020-01-01'""")
    if con.execute("SELECT 1 FROM history_versions GROUP BY nct_id,nct_version HAVING count(*)>1 LIMIT 1").fetchone():
        raise ValueError("Duplicate historical source key")
    # Every observable history trial must have its first-public core key.
    if con.execute("""SELECT 1 FROM identities i WHERE upper(study_type)='INTERVENTIONAL'
        AND sponsor_key IS NOT NULL AND first_public_date < DATE '2020-01-01'
        AND NOT EXISTS(SELECT 1 FROM history_versions h WHERE h.nct_id=i.nct_id
            AND h.nct_version=i.first_public_nct_version AND h.post_date=i.first_public_date) LIMIT 1""").fetchone():
        raise ValueError("Missing exact first-public history key")
    con.execute("""CREATE TABLE events AS WITH daily AS (
        SELECT *,row_number() OVER(PARTITION BY nct_id,post_date ORDER BY nct_version DESC) rn
        FROM history_versions), states AS (
        SELECT * EXCLUDE(rn), CASE WHEN upper(overall_status)='COMPLETED' THEN 1 ELSE 0 END completed,
          CASE WHEN upper(overall_status) IN ('TERMINATED','WITHDRAWN') THEN 1 ELSE 0 END stopped
        FROM daily WHERE rn=1), deltas AS (
        SELECT *, row_number() OVER(PARTITION BY nct_id ORDER BY post_date,nct_version)=1 AS registration,
          completed-coalesce(lag(completed) OVER(PARTITION BY nct_id ORDER BY post_date,nct_version),0) AS completed_delta,
          stopped-coalesce(lag(stopped) OVER(PARTITION BY nct_id ORDER BY post_date,nct_version),0) AS stopped_delta
        FROM states)
        SELECT *, cast(registration AS BIGINT) AS registered_delta,
          cast(registration AND archive_left_truncated IS TRUE AS BIGINT) AS left_truncated_delta,
          cast(registration AND archive_left_truncated IS NULL AS BIGINT) AS left_unknown_delta
        FROM deltas WHERE registration OR completed_delta<>0 OR stopped_delta<>0""")
    con.execute("""CREATE TABLE sponsor_daily AS
        SELECT sponsor_key,post_date,sum(registered_delta) registered_delta,
            sum(completed_delta) completed_delta,sum(stopped_delta) stopped_delta,
            sum(left_truncated_delta) left_delta,sum(left_unknown_delta) unknown_delta,
            count(*) event_rows,
            arg_max(nct_id, struct_pack(nct:=nct_id,version:=nct_version)) latest_event_nct,
            arg_max(nct_version, struct_pack(nct:=nct_id,version:=nct_version)) latest_event_version
        FROM events GROUP BY 1,2""")
    con.execute("""CREATE TABLE sponsor_cumulative AS SELECT *,
        sum(registered_delta) OVER w AS sponsor_registered,
        sum(completed_delta) OVER w AS sponsor_completed,
        sum(stopped_delta) OVER w AS sponsor_stopped,
        sum(left_delta) OVER w AS sponsor_left_truncated,
        sum(unknown_delta) OVER w AS sponsor_left_truncation_unknown,
        sum(event_rows) OVER w AS contributing_event_rows
        FROM sponsor_daily WINDOW w AS (PARTITION BY sponsor_key ORDER BY post_date ROWS UNBOUNDED PRECEDING)""")
    if con.execute("""SELECT 1 FROM sponsor_cumulative WHERE sponsor_completed<0 OR sponsor_stopped<0
        OR sponsor_registered<sponsor_completed+sponsor_stopped LIMIT 1""").fetchone():
        raise ValueError("Invalid sponsor state partition")


def attach_sponsors(con: duckdb.DuckDBPyConnection, targets: pd.DataFrame) -> pd.DataFrame:
    if targets.nct_id.duplicated().any():
        raise ValueError("Duplicate target")
    con.register("target_input", targets)
    # This identity equality + history>=first_public + strict as-of proves self-exclusion.
    if con.execute("""SELECT 1 FROM target_input t LEFT JOIN identities i USING(nct_id)
        WHERE i.nct_id IS NULL OR t.first_public_date IS DISTINCT FROM i.first_public_date
        OR t.first_public_nct_version IS DISTINCT FROM i.first_public_nct_version LIMIT 1""").fetchone():
        raise ValueError("Target not at its exact first-public checkpoint; self exclusion unproven")
    rows = con.execute("""SELECT t.*,i.lead_sponsor_name,i.sponsor_key,
        i.archive_left_truncated AS target_archive_left_truncated,
        i.study_first_post_date AS target_study_first_post_date,
        i.adapter_core_source_file AS target_core_source_file,
        c.post_date AS sponsor_latest_availability,c.latest_event_nct,c.latest_event_version,
        c.contributing_event_rows,
        c.sponsor_registered,c.sponsor_completed,c.sponsor_stopped,
        c.sponsor_left_truncated,c.sponsor_left_truncation_unknown
        FROM target_input t JOIN identities i USING(nct_id)
        ASOF LEFT JOIN sponsor_cumulative c ON i.sponsor_key=c.sponsor_key
          AND t.first_public_date>c.post_date ORDER BY t.nct_id""").df()
    rows["sponsor_missing"] = rows.sponsor_key.isna().astype("int8")
    missing = rows.sponsor_missing.astype(bool)
    counts = ("sponsor_registered", "sponsor_completed", "sponsor_stopped", "sponsor_left_truncated", "sponsor_left_truncation_unknown", "contributing_event_rows")
    for col in counts:
        rows.loc[~missing, col] = rows.loc[~missing, col].fillna(0)
    rows["sponsor_history_empty"] = (rows.sponsor_registered == 0).astype(float).where(~missing)
    rows["sponsor_workload"] = rows.sponsor_registered - rows.sponsor_completed - rows.sponsor_stopped
    denominator = rows.sponsor_completed + rows.sponsor_stopped + 2
    rows["sponsor_completed_rate_beta11"] = (rows.sponsor_completed + 1) / denominator
    rows["sponsor_stopped_rate_beta11"] = (rows.sponsor_stopped + 1) / denominator
    latest = pd.to_datetime(rows.sponsor_latest_availability)
    if (latest.notna() & (latest >= pd.to_datetime(rows.first_public_date))).any():
        raise ValueError("Future/same-day sponsor information")
    return rows


def finish_manifest(out: Path, metadata: dict) -> dict:
    metadata = {**metadata, "policy": POLICY, "code_sha256": digest(Path(__file__)),
                "output_sha256": {str(p.relative_to(out)): digest(p) for p in sorted(out.rglob("*")) if p.is_file() and p != out / "manifest.json"}}
    write_json(out / "manifest.json", metadata)
    return metadata


def verify_stage(path: Path, kind: str, require_code: bool = True) -> dict:
    metadata = json.loads((path / "manifest.json").read_text())
    if metadata["kind"] != kind or metadata["policy"] != POLICY:
        raise ValueError("Cache kind/policy mismatch")
    if require_code and metadata["code_sha256"] != digest(Path(__file__)):
        raise ValueError("Cache code mismatch")
    for name, h in metadata["output_sha256"].items():
        if digest(path / name) != h:
            raise ValueError(f"Cache hash mismatch: {name}")
    return metadata


def build_features(out: Path, pilot: int = 0) -> dict:
    if out.exists():
        raise FileExistsError(out)
    started = time.monotonic()
    authenticated, files = authenticate_inputs()
    out.mkdir(parents=True)
    write_json(out / "authenticated_inputs.json", authenticated)
    con = connect()
    try:
        # Explicit projections: B15 significance fields are NEVER requested.
        columns = LABEL_COLUMNS + DESIGN
        rows = pd.read_parquet(B15 / "development_rows.parquet", columns=list(columns))
        counts = {"inherited_b15_rows": len(rows)}
        dates = pd.to_datetime(rows.first_public_date)
        rows = rows[(dates >= "2005-01-01") & (dates < "2020-01-01")].copy()
        counts["date_eligible"] = len(rows)
        counts["excluded_outside_2005_2019"] = counts["inherited_b15_rows"] - len(rows)
        counts["excluded_mixed_or_missing_phase"] = int((~rows.pure_phase.isin(PHASES)).sum())
        rows = rows[rows.pure_phase.isin(PHASES)].copy()
        counts["pure_phase_rows"] = len(rows)
        if pilot:
            rows["checkpoint_year"] = pd.to_datetime(rows.first_public_date).dt.year
            rows = rows.sort_values("nct_id").groupby(["pure_phase", "checkpoint_year"], group_keys=False).head(pilot).drop(columns="checkpoint_year")
        counts["selected_target_rows"] = len(rows)
        identities = pd.read_parquet(B12 / "first_public_design_summary.parquet", columns=list(IDENTITY_COLUMNS))
        # Only first-public metadata; all historical interventional trials including non-drug.
        identities = identities[pd.to_datetime(identities.first_public_date) < "2020-01-01"].copy()
        locations = "[" + ",".join(quote(p) for p in files) + "]"
        core_query = f"""SELECT nct_id,nct_version,CAST(last_update_post_date AS DATE) post_date,
            overall_status,filename source_file FROM read_parquet({locations},filename=true)
            WHERE last_update_post_date < DATE '2020-01-01'"""
        create_events(con, identities, core_query)
        rows = attach_sponsors(con, rows)
        for flag in FLAGS:
            if rows[flag].isna().any():
                raise ValueError(f"Missing inherited flag: {flag}")
            rows[flag] = rows[flag].astype("int8")
        rows.to_parquet(out / "feature_rows.parquet", index=False)
        for table in ("events", "sponsor_cumulative"):
            con.execute(f"COPY (SELECT * FROM {table} ORDER BY sponsor_key,post_date" + (",nct_id,nct_version" if table == "events" else "") + f") TO {quote(out / (table+'.parquet'))} (FORMAT PARQUET, COMPRESSION ZSTD)")
        counts.update({"history_interventional_trials": int(con.execute("SELECT count(DISTINCT nct_id) FROM history_versions").fetchone()[0]),
                       "history_versions": int(con.execute("SELECT count(*) FROM history_versions").fetchone()[0]),
                       "status_event_rows": int(con.execute("SELECT count(*) FROM events").fetchone()[0]),
                       "reversal_event_rows": int(con.execute("SELECT count(*) FROM events WHERE completed_delta<0 OR stopped_delta<0").fetchone()[0]),
                       "target_no_arm_rows": int((rows.arm_row_count == 0).sum()),
                       "target_missing_sponsor": int(rows.sponsor_missing.sum()),
                       "target_no_history": int((rows.sponsor_registered == 0).sum()),
                       "target_left_truncated": int(rows.target_archive_left_truncated.fillna(False).sum())})
        write_json(out / "counts.json", counts)
        return finish_manifest(out, {"kind": "features", "authenticated": authenticated, "pilot_per_phase_year": pilot, "counts": counts, "seconds": time.monotonic()-started, "features": list(DESIGN+SPONSOR)})
    finally:
        con.close()


def known_as_of(rows: pd.DataFrame, cutoff: str) -> pd.Series:
    event = pd.to_datetime(rows.completion_label_date)
    reversal = pd.to_datetime(rows.reversal_date)
    good = rows.completion_label.notna() & (event > pd.to_datetime(rows.first_public_date)) & (event < pd.Timestamp(cutoff)) & (reversal.isna() | (reversal >= pd.Timestamp(cutoff)))
    return rows.completion_label.where(good)


def fold_rows(rows: pd.DataFrame, year: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    if year not in YEARS:
        raise ValueError("Unsupported year")
    date = pd.to_datetime(rows.first_public_date)
    cutoff = f"{year}-01-01"
    train = rows[(date >= "2005-01-01") & (date < cutoff)].copy()
    valid = rows[(date >= cutoff) & (date < f"{year+1}-01-01")].copy()
    train["label"] = known_as_of(train, cutoff)
    valid["label"] = known_as_of(valid, "2024-01-01")
    if set(train.nct_id) & set(valid.nct_id):
        raise ValueError("Train/validation overlap")
    return train, valid


def make_model(name: str, sponsor: bool) -> Pipeline:
    numeric = NUM + FLAGS + (SPONSOR if sponsor else ())
    preprocess = ColumnTransformer([
        ("numeric", Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)), ("scale", StandardScaler())]), list(numeric)),
        ("categorical", Pipeline([("impute", SimpleImputer(strategy="constant", fill_value="__MISSING__", keep_empty_features=True)), ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), list(CAT)),
    ], remainder="drop", sparse_threshold=0)
    if name == "logistic":
        estimator = LogisticRegression(C=1, max_iter=1000, random_state=42, class_weight=None)
    elif name == "random_forest":
        estimator = RandomForestClassifier(n_estimators=1000, min_samples_leaf=5, max_features="sqrt", random_state=42, n_jobs=2, class_weight=None)
    elif name == "hist_gradient_boosting":
        estimator = HistGradientBoostingClassifier(max_iter=200, learning_rate=.05, max_leaf_nodes=15, min_samples_leaf=20, l2_regularization=1, random_state=42, early_stopping=False)
    else:
        raise ValueError(name)
    return Pipeline([("preprocess", preprocess), ("model", estimator)])


def score(y: np.ndarray, p: np.ndarray) -> dict:
    return {"auc_completion": float(roc_auc_score(y, p)), "ap_completion": float(average_precision_score(y,p)), "auc_stopping": float(roc_auc_score(1-y,1-p)), "ap_stopping": float(average_precision_score(1-y,1-p)), "brier": float(brier_score_loss(y,p)), "log_loss": float(log_loss(y,p,labels=[0,1]))}


def calibration(y: np.ndarray, p: np.ndarray) -> list[dict]:
    bins = np.minimum((p*10).astype(int),9)
    return [{"bin": i, "lower": i/10, "upper": (i+1)/10, "n": int((bins==i).sum()), "mean_probability": float(p[bins==i].mean()) if (bins==i).any() else None, "observed_completion": float(y[bins==i].mean()) if (bins==i).any() else None} for i in range(10)]


def paired_intervals(predictions: pd.DataFrame, repetitions: int = 200) -> list[dict]:
    """Fixed-seed paired sponsor-cluster bootstrap, missing identities singleton.

    Intervals are pointwise development uncertainty, not multiplicity-adjusted
    or verified-drug-cluster inference. Cluster draws retain all paired rows.
    """
    a = predictions[predictions.feature_set == "design"].sort_values("nct_id")
    b = predictions[predictions.feature_set == "design+sponsor"].sort_values("nct_id")
    if list(a.nct_id) != list(b.nct_id) or not np.array_equal(a.label,b.label):
        raise ValueError("Unmatched feature comparison")
    y, pa, pb = a.label.to_numpy(), a.probability.to_numpy(), b.probability.to_numpy()
    groups = a.sponsor_key.where(a.sponsor_key.notna(), "__MISSING__:"+a.nct_id).to_numpy()
    unique, inverse = np.unique(groups, return_inverse=True)
    indices = [np.flatnonzero(inverse == i) for i in range(len(unique))]
    rng = np.random.default_rng(42)
    draws = {name: [] for name in score(y,pa)}
    for _ in range(repetitions):
        idx = np.concatenate([indices[i] for i in rng.integers(0,len(unique),len(unique))])
        if len(np.unique(y[idx])) < 2:
            continue
        sa,sb = score(y[idx],pa[idx]),score(y[idx],pb[idx])
        for name in draws:
            draws[name].append(sb[name]-sa[name])
    sa,sb = score(y,pa),score(y,pb)
    return [{"metric":name, "delta_sponsor_minus_design":sb[name]-sa[name], "lower_95":float(np.quantile(values,.025)) if values else None, "upper_95":float(np.quantile(values,.975)) if values else None, "valid_draws":len(values), "requested_draws":repetitions, "clusters":len(unique), "cluster_unit":"first_public_sponsor_name_missing_singletons_not_verified_drugs"} for name,values in draws.items()]


def verify_reuse(path: Path, feature_hash: str) -> dict:
    """Resume authenticated completed cells from either a complete or partial run."""
    freeze = json.loads((path / "freeze.json").read_text())
    if (freeze["code_sha256"] != digest(Path(__file__)) or freeze["policy"] != POLICY
            or freeze["feature_manifest_sha256"] != feature_hash):
        raise ValueError("Model cache freeze mismatch")
    if (path / "manifest.json").exists():
        verify_stage(path, "models")
    return freeze


def evaluate(out: Path, features: Path, years: tuple[int,...] = YEARS, phases: tuple[str,...] = PHASES+("POOLED",), models: tuple[str,...] = MODELS, reuse: Path | None = None) -> dict:
    if out.exists():
        raise FileExistsError(out)
    start = time.monotonic()
    # Reauthenticate original pins before opening derived rows too.
    authenticated,_ = authenticate_inputs()
    feature_manifest = verify_stage(features, "features")
    if feature_manifest["authenticated"] != authenticated:
        raise ValueError("Derived input lineage mismatch")
    prior = verify_reuse(reuse, digest(features / "manifest.json")) if reuse else None
    rows = pd.read_parquet(features / "feature_rows.parquet")
    out.mkdir(parents=True)
    # Freeze complete design, policy, inputs and code BEFORE the first fit/score.
    freeze = {"code_sha256":digest(Path(__file__)), "feature_manifest_sha256":digest(features/"manifest.json"), "policy":POLICY, "design":list(DESIGN), "sponsor":list(SPONSOR), "years":years, "phases":phases, "models":models, "prior_scores_seen":"B15; B33 development-adaptive", "split_rule":"train first-public 2005..prior-year and labels/reversals strictly before Jan1; validation fold-year labels/reversals strictly before 2024"}
    write_json(out / "freeze.json",freeze)
    reports, all_predictions, intervals, funnel = [], [], [], []
    for year in years:
        train_all, valid_all = fold_rows(rows,year)
        for phase in phases:
            t = train_all if phase == "POOLED" else train_all[train_all.pure_phase == phase]
            v = valid_all if phase == "POOLED" else valid_all[valid_all.pure_phase == phase]
            tr, va = t[t.label.notna()].copy(),v[v.label.notna()].copy()
            counts = {f"{part}_{k}":int((frame.label==k).sum()) for part,frame in (("train",tr),("validation",va)) for k in (0,1)}
            supported = len(tr)>=100 and len(va)>=50 and all(n>=10 for n in counts.values())
            base = {"year":year,"phase":phase,"train_rows":len(tr),"validation_rows":len(va),**counts,"estimable":bool(supported)}
            funnel.append({**base,"train_checkpoint_rows":len(t),"validation_checkpoint_rows":len(v),"train_unknown":len(t)-len(tr),"validation_unknown":len(v)-len(va), "validation_label_coverage":float(len(va)/len(v)) if len(v) else None,"validation_no_arm_rows":int((va.arm_row_count==0).sum()),"validation_missing_sponsor":int(va.sponsor_missing.sum()),"validation_observation_days_min":int((pd.Timestamp('2024-01-01')-pd.to_datetime(v.first_public_date)).dt.days.min()) if len(v) else None})
            if not supported:
                reports.append({**base,"reason":"minimum_100_train_50_validation_10_per_class_not_met"})
                continue
            ytr,yva = tr.label.astype(int).to_numpy(),va.label.astype(int).to_numpy()
            for name in models:
                if name not in MODELS:
                    raise ValueError(name)
                cell = out / f"{year}_{phase}_{name}"
                if reuse and (reuse / cell.name / "manifest.json").exists():
                    old = reuse / cell.name
                    old_manifest = verify_stage(old,"cell")
                    if old_manifest["freeze_sha256"] != digest(reuse / "freeze.json"):
                        raise ValueError("Cell cache freeze mismatch")
                    import shutil
                    shutil.copytree(old,cell)
                    finish_manifest(cell,{"kind":"cell","freeze_sha256":digest(out/"freeze.json"),"reused_from":str(old.resolve()),"reused_manifest_sha256":digest(old/"manifest.json")})
                    predictions = pd.read_parquet(cell/"predictions.parquet")
                    if set(predictions.nct_id) != set(va.nct_id):
                        raise ValueError("Cached model validation identity mismatch")
                    info = json.loads((cell/"report.json").read_text())
                else:
                    cell.mkdir()
                    cell_started=time.monotonic()
                    pp, mm = [],[]
                    for feature_set in ("design","design+sponsor"):
                        if name == "prevalence":
                            p=np.repeat(ytr.mean(),len(va))
                        elif name == "phase_rate":
                            rates=tr.groupby("pure_phase").label.mean()
                            p=va.pure_phase.map(rates).fillna(ytr.mean()).to_numpy()
                        else:
                            model=make_model(name,feature_set=="design+sponsor")
                            with threadpool_limits(limits=2):
                                model.fit(tr, ytr)
                                p=model.predict_proba(va)[:,1]
                            joblib.dump(model,cell/(feature_set.replace('+','_')+".joblib"),compress=3)
                        metrics={**base,"model":name,"feature_set":feature_set,**score(yva,p),"calibration":calibration(yva,p)}
                        mm.append(metrics)
                        pp.append(pd.DataFrame({"nct_id":va.nct_id.to_numpy(),"first_public_date":va.first_public_date.to_numpy(),"year":year,"phase":phase,"trial_phase":va.pure_phase.to_numpy(),"sponsor_key":va.sponsor_key.to_numpy(),"sponsor_missing":va.sponsor_missing.to_numpy(),"arm_rows_missing":va.arm_rows_missing.to_numpy(),"label":yva,"probability":p,"model":name,"feature_set":feature_set}))
                    predictions=pd.concat(pp,ignore_index=True)
                    predictions.to_parquet(cell/"predictions.parquet",index=False)
                    info={"metrics":mm,"seconds":time.monotonic()-cell_started}
                    write_json(cell/"report.json",info)
                    finish_manifest(cell,{"kind":"cell","freeze_sha256":digest(out/"freeze.json")})
                reports.extend(info["metrics"])
                all_predictions.append(predictions)
                # Baselines have identically zero feature deltas, still save intervals.
                intervals.extend({"year":year,"phase":phase,"model":name,**i} for i in paired_intervals(predictions))
                print(json.dumps({"completed_cell":cell.name,"seconds":round(info["seconds"],2)}),flush=True)
                # Small durable progress index; no acceptance claim after a partial run.
                write_json(out/"progress.json",{"completed_cells":[str(p.name) for p in out.iterdir() if p.is_dir()],"elapsed_seconds":time.monotonic()-start})
    predictions=pd.concat(all_predictions,ignore_index=True) if all_predictions else pd.DataFrame()
    predictions.to_parquet(out/"validation_predictions.parquet",index=False)
    write_json(out/"metrics.json",reports)
    write_json(out/"paired_intervals.json",intervals)
    write_json(out/"coverage.json",funnel)
    pd.DataFrame([{k:v for k,v in item.items() if k!='calibration'} for item in reports]).to_csv(out/"experiment_table.csv",index=False)
    # Phase/year and explicit missingness subgroup diagnostics on the same predictions.
    subgroups=[]
    if len(predictions):
        for cols in (("year","phase","trial_phase","model","feature_set"),("year","phase","sponsor_missing","model","feature_set"),("year","phase","arm_rows_missing","model","feature_set")):
            for keys,group in predictions.groupby(list(cols),dropna=False):
                record=dict(zip(cols,keys));record.update(n=len(group),completed=int(group.label.sum()),stopped=int((group.label==0).sum()))
                record.update(score(group.label.to_numpy(),group.probability.to_numpy()) if group.label.nunique()==2 else {"reason":"single_class"})
                subgroups.append(record)
    write_json(out/"subgroups.json",subgroups)
    aggregate_metrics, aggregate_intervals = [], []
    if len(predictions):
        for (phase, name), group in predictions.groupby(["phase", "model"]):
            for feature_set, paired in group.groupby("feature_set"):
                if paired.nct_id.duplicated().any():
                    raise ValueError("NCT repeated across validation years")
                y, p = paired.label.to_numpy(), paired.probability.to_numpy()
                aggregate_metrics.append({"phase":phase,"model":name,"feature_set":feature_set,
                    "n":len(paired),"completed":int(y.sum()),"stopped":int((y==0).sum()),
                    **score(y,p),"calibration":calibration(y,p)})
            aggregate_intervals.extend({"phase":phase,"model":name,**interval}
                                      for interval in paired_intervals(group))
    write_json(out/"aggregate_metrics.json",aggregate_metrics)
    write_json(out/"aggregate_paired_intervals.json",aggregate_intervals)
    return finish_manifest(out,{"kind":"models","feature_manifest_sha256":digest(features/"manifest.json"),"authenticated":authenticated,"status":"development_only_completed_requested_cells_pending_independent_evaluation","seconds":time.monotonic()-start,"years":years,"phases":phases,"models":models,"metrics_rows":len(reports)})


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="stage",required=True)
    f=sub.add_parser("features");f.add_argument("--out",type=Path,required=True);f.add_argument("--pilot-per-phase-year",type=int,default=0)
    m=sub.add_parser("models");m.add_argument("--out",type=Path,required=True);m.add_argument("--features",type=Path,required=True);m.add_argument("--years",default=",".join(map(str,YEARS)));m.add_argument("--phases",default=",".join(PHASES+("POOLED",)));m.add_argument("--models",default=",".join(MODELS));m.add_argument("--reuse",type=Path)
    args=parser.parse_args()
    if args.stage=="features":
        result=build_features(args.out,args.pilot_per_phase_year)
    else:
        result=evaluate(args.out,args.features,tuple(map(int,args.years.split(','))),tuple(args.phases.split(',')),tuple(args.models.split(',')),args.reuse)
    print(json.dumps({k:v for k,v in result.items() if k not in ('output_sha256','authenticated','policy')},default=str),flush=True)


if __name__=="__main__":
    main()
