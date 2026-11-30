"""B45 auditable six-cell completion data and independently gated fixed models.

Linkage/labels/fold keys are audit sidecars, never predictors. Exact recorded
names are uncertain candidate links. The later-trial cohort is selected using
future observation and is not a population advancement estimand.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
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

import duckdb
import pandas as pd

from .drug_level_candidates import normalize_drug_name

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data/processed"
B38 = PROCESSED / "b38_features_2026-11-27_v1"
B26 = PROCESSED / "b26_full_2026-11-27_v2"
B12 = PROCESSED / "anamnesis_first_public_design_full_b12_guidefix_2026-11-25"
CLEAN = PROCESSED / "anamnesis_full_b11a_repair2_2026-11-25"
INVENTORY = PROCESSED / "anamnesis_full_source_manifest_2026-11-25.json"
PHASES = ("PHASE1", "PHASE2", "PHASE3")
CELLS = tuple((a, b) for i, a in enumerate(PHASES) for b in PHASES[i:])
KEYS = ("nct_id", "first_public_nct_version", "first_public_date")
CAT = ("study_type", "allocation", "intervention_model", "primary_purpose", "masking", "lead_sponsor_class", "phase_membership")
NUM = ("estimated_enrollment_count", "arm_row_count", "experimental_arm_count", "placebo_arm_count", "intervention_row_count", "drug_intervention_count", "arm_intervention_link_row_count", "resolved_link_count", "unresolved_link_count", "intervention_alias_row_count", "unresolved_alias_count", "phase_row_count", "phase_missing_value_count", "arm_missing_type_count", "intervention_missing_type_count")
FLAGS = ("estimated_enrollment_missing", "phase_rows_missing", "arm_rows_missing", "intervention_rows_missing", "link_rows_missing", "alias_rows_missing")
SPONSOR = ("sponsor_missing", "sponsor_history_empty", "sponsor_registered", "sponsor_completed", "sponsor_stopped", "sponsor_workload", "sponsor_left_truncated", "sponsor_left_truncation_unknown", "sponsor_completed_rate_beta11", "sponsor_stopped_rate_beta11")
FEATURES = CAT + NUM + FLAGS + SPONSOR
PINS = {
    B38 / "manifest.json": "25e35d6e20420350867ecb70b670e04b0326e1f46db9f86da9503e381a6fafad",
    B26 / "manifest.json": "981a3820c29c0af99ee70437ab256c89e0898dc18c1c421773dd1f485956ff97",
    B12 / "manifest.json": "d5372be530387be471b5a70704ee68c0b7926b987ac12b28ec6bcb662ee17b68",
    CLEAN / "manifest.json": "1234ea8f82e60f077820db9c877d2a951b6281f6dea88e873a131b7396e35cbf",
    INVENTORY: "a1b318aafc861a6948a53d74fbffabd3694e82aa986d8227ddc14187edea2219",
    Path(__file__).with_name("drug_level_candidates.py"): "062eb5aec3aab88fbcb91e469793f0b0b1e238f031f1102d6230d0ec5977bbdd",
}
POLICY = {
    "task": "B45_six_conditional_completion_cells_development_adaptive_data_gate",
    "index": "authenticated_B38_all_112938_keys_then_pure_phase_no_arm_filter",
    "later_target": "minimum_strictly_later_first_public_date_across_all_shared_recorded_names_all_date_ties",
    "own_target": "same_index_NCT",
    "identity": "B26_B18_normalized_recorded_DRUG_name_candidate_not_verified_drug_or_program",
    "label": "B33_first_later_terminal_actual_conservative_completion_date_guard_reversals_unknown",
    "cutoff": "strictly_before_2024-01-01_no_2024plus_status_projection",
    "estimand": "conditional_on_observed_later_linked_trial_with_known_completion_future_cohort_selection",
    "unknown": "no_name_no_later_trial_ongoing_unreported_censored_invalid_actual_date_reversal_never_failure",
    "folds": [2016, 2017, 2018, 2019],
    "purge": "all_index_and_target_names_and_shared_index_or_target_NCT_against_all_validation_rows_then_transitive_component_sensitivity",
    "weights": "base_1_over_all_tied_targets_then_known_fold_1_over_known_targets_per_index",
    "support": "100_distinct_train_indices_50_distinct_validation_indices_10_distinct_indices_per_class_per_partition",
    "uncertainty": "future_models_must_cluster_by_transitive_name_NCT_component_not_independent_pair_rows",
    "models": "data_stage_never_fits_separate_independent_gate_fixed_RF1000_HGB200_unchanged_B33_settings",
    "features": list(FEATURES),
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def q(value) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def dump(path: Path, value) -> None:
    path.write_text(json.dumps(value, sort_keys=True, indent=2, default=str) + "\n")


def connect():
    db = duckdb.connect()
    db.execute("SET memory_limit='2GiB'")
    db.execute("SET threads=2")
    db.execute("SET max_temp_directory_size='0B'")
    db.execute("SET preserve_insertion_order=false")
    return db


def authenticate() -> tuple[dict, list[Path]]:
    """Hash all used inputs before any row projection; never trust a mutable path."""
    hashes = {}
    def check(path, expected):
        value = sha(path)
        if value != expected:
            raise ValueError(f"Input SHA mismatch: {path}")
        hashes[str(path)] = value
    for path, expected in PINS.items():
        check(path, expected)
    for directory, key, names in (
        (B38, "output_sha256", ["feature_rows.parquet", "input_keys.parquet"]),
        (B26, "output_sha256", ["name_trials.parquet"]),
        (B12, "output_sha256", ["first_public_design_summary.parquet"]),
        (CLEAN, "output_files_sha256", ["interventions_clean.parquet"]),
    ):
        m = json.loads((directory / "manifest.json").read_text())
        for name in names:
            check(directory / name, m[key][name])
    inventory = json.loads(INVENTORY.read_text())
    source_root = Path(inventory["source_root"])
    source_root.resolve().relative_to((ROOT / "data/raw/anamnesis").resolve())
    files = []
    for item in inventory["tables"]["core"]["files"]:
        path = source_root / item["relative_path"]
        path.resolve().relative_to(source_root.resolve())
        check(path, item["sha256"])
        files.append(path)
    return {"sha256": hashes, "source_commit": inventory["source_commit"],
            "source_inventory_totals": inventory["totals"],
            "core_source_rows": inventory["tables"]["core"]["rows"]}, files


def candidate_pairs(indices: pd.DataFrame, name_trials: pd.DataFrame):
    """Avoid global name Cartesian joins; bisect sorted name/phase date lists."""
    lookup = defaultdict(lambda: defaultdict(set))
    names_by_nct = defaultdict(set)
    for row in name_trials.itertuples(index=False):
        when = pd.Timestamp(row.first_public_date)
        lookup[(row.candidate_key, row.pure_phase)][when].add(row.nct_id)
        names_by_nct[row.nct_id].add(row.candidate_key)
    sorted_dates = {key: sorted(value) for key, value in lookup.items()}
    records, support = [], []
    for row in indices.sort_values("nct_id").itertuples(index=False):
        date = pd.Timestamp(row.first_public_date)
        for _, target_phase in (c for c in CELLS if c[0] == row.pure_phase):
            cell = row.pure_phase + "_TO_" + target_phase
            targets = defaultdict(set)
            target_date = date
            if target_phase == row.pure_phase:
                targets[row.nct_id] = set()
            else:
                earliest = []
                for name in sorted(names_by_nct[row.nct_id]):
                    dates = sorted_dates.get((name, target_phase), [])
                    pos = bisect_right(dates, date)
                    if pos < len(dates):
                        earliest.append((dates[pos], name))
                if earliest:
                    target_date = min(d for d, _ in earliest)
                    # Retain every support name for every tied selected target.
                    for name in sorted(names_by_nct[row.nct_id]):
                        for target in lookup.get((name, target_phase), {}).get(target_date, []):
                            targets[target].add(name)
            for target in sorted(targets) or [None]:
                record = {"cell": cell, "index_nct_id": row.nct_id,
                          "index_phase": row.pure_phase, "target_phase": target_phase,
                          "index_date": date, "target_nct_id": target,
                          "target_date": target_date if target else pd.NaT,
                          "tied_target_count": len(targets),
                          "base_weight": 1 / len(targets) if targets else 0,
                          "shared_name_count": len(targets[target]) if target else 0,
                          "link_state": "own_trial" if target_phase == row.pure_phase else
                          "observed_candidate" if target else "no_later_trial" if names_by_nct[row.nct_id] else "no_candidate_name"}
                records.append(record)
                for name in sorted(targets[target]) if target else []:
                    support.append({"cell": cell, "index_nct_id": row.nct_id,
                                    "target_nct_id": target, "candidate_key": name})
    return pd.DataFrame(records), pd.DataFrame(support, columns=["cell", "index_nct_id", "target_nct_id", "candidate_key"]), names_by_nct


def components(names_by_nct: dict) -> dict:
    """Transitive trial/name components, including multi-name bridge trials."""
    parent = {}
    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for nct in sorted(names_by_nct):
        trial = "trial:" + nct
        for name in sorted(names_by_nct[nct]):
            a, b = find(trial), find("name:" + name)
            if a != b:
                parent[max(a, b)] = min(a, b)
    return {nct: find("trial:" + nct) for nct in names_by_nct}


def create_labels(db):
    """Input tables: targets and prefiltered status_history. B33 policy verbatim."""
    db.execute("""CREATE TABLE first_terminal AS SELECT * EXCLUDE(rn) FROM (
        SELECT h.*,t.first_public_date,row_number() OVER
        (PARTITION BY h.nct_id ORDER BY h.post_date,h.nct_version) rn
        FROM status_history h JOIN targets t USING(nct_id)
        WHERE h.post_date>t.first_public_date AND h.is_obsolete IS DISTINCT FROM TRUE
          AND upper(h.overall_status) IN ('COMPLETED','TERMINATED','WITHDRAWN')) WHERE rn=1""")
    db.execute("""CREATE TABLE reversals AS SELECT t.nct_id,min(h.post_date) reversal_date
        FROM first_terminal t JOIN status_history h USING(nct_id)
        WHERE h.post_date>t.post_date AND h.is_obsolete IS DISTINCT FROM TRUE
          AND (upper(h.overall_status) IN ('RECRUITING','ACTIVE_NOT_RECRUITING','NOT_YET_RECRUITING','ENROLLING_BY_INVITATION','SUSPENDED')
            OR (upper(t.overall_status)='COMPLETED' AND upper(h.overall_status) IN ('TERMINATED','WITHDRAWN'))
            OR (upper(t.overall_status) IN ('TERMINATED','WITHDRAWN') AND upper(h.overall_status)='COMPLETED')) GROUP BY 1""")
    db.execute("""CREATE TABLE target_labels AS SELECT t.nct_id,t.first_public_date target_date,
        f.post_date completion_label_date,f.nct_version terminal_version,
        f.overall_status first_terminal_status,r.reversal_date,
        CASE WHEN upper(f.overall_status) IN ('TERMINATED','WITHDRAWN') THEN 0
          WHEN upper(f.overall_status)='COMPLETED' AND upper(f.completion_date_type)='ACTUAL'
            AND CASE WHEN f.completion_date_precision='month' THEN date_trunc('month',f.completion_date)
                     WHEN f.completion_date_precision='day' THEN f.completion_date END>t.first_public_date
            AND CASE WHEN f.completion_date_precision='month' THEN last_day(f.completion_date)
                     WHEN f.completion_date_precision='day' THEN f.completion_date END<=f.post_date THEN 1
          ELSE NULL END completion_label
        FROM targets t LEFT JOIN first_terminal f USING(nct_id) LEFT JOIN reversals r USING(nct_id)""")


def label_as_of(frame, cutoff):
    cutoff = pd.Timestamp(cutoff)
    event = pd.to_datetime(frame.completion_label_date)
    reversal = pd.to_datetime(frame.reversal_date)
    good = frame.completion_label.notna() & (event > pd.to_datetime(frame.index_date)) & (event < cutoff) & (reversal.isna() | (reversal >= cutoff))
    return frame.completion_label.where(good)


def prepare_fold(pairs, names_by_nct, year, cell, mode="name_nct"):
    """Purge against ALL validation indices/targets, not only favorable known labels."""
    if mode not in ("name_nct", "component"):
        raise ValueError("Unknown purge mode")
    part = pairs[pairs.cell.eq(cell)].copy()
    cutoff = pd.Timestamp(f"{year}-01-01")
    dates = pd.to_datetime(part.index_date)
    tr = part[(dates >= "2005-01-01") & (dates < cutoff)].copy()
    va = part[(dates >= cutoff) & (dates < pd.Timestamp(f"{year+1}-01-01"))].copy()
    val_ncts = set(va.index_nct_id) | set(va.target_nct_id.dropna())
    val_names = set().union(*(names_by_nct[n] for n in val_ncts)) if val_ncts else set()
    val_components = set(va.component_id)
    def reason(r):
        ncts = {r.index_nct_id, r.target_nct_id} - {None}
        if ncts & val_ncts:
            return "shared_index_or_target_nct"
        if any(names_by_nct[n] & val_names for n in ncts):
            return "shared_recorded_name"
        if mode == "component" and r.component_id in val_components:
            return "transitive_component"
        return "retained"
    tr["purge_reason"] = [reason(r) for r in tr.itertuples(index=False)]
    purge = tr.loc[tr.purge_reason.ne("retained"), ["index_nct_id", "target_nct_id", "purge_reason"]].copy()
    tr = tr[tr.purge_reason.eq("retained")].copy()
    for frame, date in ((tr, cutoff), (va, pd.Timestamp("2024-01-01"))):
        frame["label"] = label_as_of(frame, date)
        known = frame.label.notna()
        counts = frame.loc[known].groupby("index_nct_id").size()
        frame["sample_weight"] = frame.index_nct_id.map(1 / counts).where(known, 0)
    return tr, va, purge


def support_summary(tr, va):
    summary = {}
    for key, frame in (("train", tr), ("validation", va)):
        known = frame[frame.label.notna()]
        summary.update({f"{key}_pairs": len(frame), f"{key}_indices": frame.index_nct_id.nunique(),
                        f"{key}_known_pairs": len(known), f"{key}_known_indices": known.index_nct_id.nunique(),
                        f"{key}_unknown_pairs": int(frame.label.isna().sum()),
                        f"{key}_unknown_only_indices": frame.index_nct_id.nunique() - known.index_nct_id.nunique(),
                        f"{key}_groups": known.component_id.nunique()})
        for label in (0, 1):
            summary[f"{key}_class{label}_indices"] = known[known.label.eq(label)].index_nct_id.nunique()
    summary["estimable"] = summary["train_known_indices"] >= 100 and summary["validation_known_indices"] >= 50 and all(summary[f"{key}_class{label}_indices"] >= 10 for key in ("train", "validation") for label in (0, 1))
    summary["decision"] = "support_only_independent_data_gate_required_no_fits" if summary["estimable"] else "not_estimable_support_threshold"
    return summary


def build(out: Path, pilot: int = 0):
    if out.resolve().parent != PROCESSED.resolve() or not out.name.startswith("b45_"):
        raise ValueError("Require fresh data/processed/b45_* output")
    if out.exists():
        raise FileExistsError(out)
    started = time.monotonic()
    auth, core_files = authenticate()
    out.mkdir()
    dump(out / "authenticated_inputs.json", auth)
    with connect() as db:
        columns = ",".join(KEYS + ("pure_phase",) + FEATURES)
        # No B38 label, finance, raw sponsor identity, or target field is projected.
        db.execute(f"CREATE TABLE inherited AS SELECT {columns} FROM read_parquet({q(B38/'feature_rows.parquet')})")
        inherited_count = db.execute("SELECT count(*),count(DISTINCT nct_id) FROM inherited").fetchone()
        if inherited_count != (112938, 112938):
            raise ValueError("Inherited B38 key population mismatch")
        db.execute("CREATE TABLE index_features AS SELECT * FROM inherited WHERE pure_phase IN ('PHASE1','PHASE2','PHASE3') ORDER BY nct_id" + (f" LIMIT {pilot}" if pilot else ""))
        db.execute(f"COPY index_features TO {q(out/'index_features.parquet')} (FORMAT PARQUET)")
        indices = db.execute("SELECT nct_id,first_public_nct_version,first_public_date,pure_phase FROM index_features").df()
        # Only key/date/phase provenance before cutoff; no future target design.
        db.execute(f"""CREATE TABLE first_public_keys AS SELECT nct_id,
            first_public_nct_version,first_public_date,
            CASE WHEN upper(replace(replace(phase_membership,' ',''),'_','')) IN ('PHASE1','PHASE2','PHASE3')
            THEN upper(replace(replace(phase_membership,' ',''),'_','')) END pure_phase,
            archive_left_truncated,first_public_core_is_obsolete
            FROM read_parquet({q(B12/'first_public_design_summary.parquet')})
            WHERE first_public_date<DATE '2024-01-01'""")
        db.execute(f"""CREATE TABLE name_rows AS SELECT i.nct_id,i.nct_version,i.ord,
            i.intervention_name,k.first_public_date,k.pure_phase,
            i.adapter_version_public_date,i.is_obsolete
            FROM read_parquet({q(CLEAN/'interventions_clean.parquet')}) i
            JOIN first_public_keys k ON i.nct_id=k.nct_id AND i.nct_version=k.first_public_nct_version
            WHERE upper(i.intervention_type)='DRUG' AND k.pure_phase IS NOT NULL""")
        if db.execute("SELECT count(*) FROM name_rows WHERE adapter_version_public_date IS DISTINCT FROM first_public_date").fetchone()[0]:
            raise ValueError("First-public intervention date/version mismatch")
        db.create_function("b45_name", normalize_drug_name, ["VARCHAR"], "VARCHAR", null_handling="special")
        db.execute("""CREATE TABLE name_trials AS SELECT b45_name(intervention_name) candidate_key,
            nct_id,nct_version,first_public_date,pure_phase,count(*) intervention_rows,
            bool_or(is_obsolete) has_obsolete_source_row,
            bool_or(regexp_matches(coalesce(intervention_name,''),'(?i)([+/&]|\\b(and|plus|combination)\\b)')) possible_combination_string,
            list(ord ORDER BY ord) intervention_ordinals
            FROM name_rows GROUP BY 1,2,3,4,5 HAVING candidate_key IS NOT NULL""")
        # Exact extension, not a modified name policy: reproduce old B26 links.
        old = f"read_parquet({q(B26/'name_trials.parquet')})"
        mismatch = db.execute(f"""SELECT count(*) FROM (
            (SELECT candidate_key,nct_id,nct_version,pure_phase,checkpoint_date FROM {old}
             EXCEPT SELECT candidate_key,nct_id,nct_version,pure_phase,first_public_date FROM name_trials)
            UNION ALL
            (SELECT n.candidate_key,n.nct_id,n.nct_version,n.pure_phase,n.first_public_date FROM name_trials n
             SEMI JOIN (SELECT DISTINCT nct_id FROM {old}) o USING(nct_id)
             EXCEPT SELECT candidate_key,nct_id,nct_version,pure_phase,checkpoint_date FROM {old}))""").fetchone()[0]
        if mismatch:
            raise ValueError(f"B26 first-public name replay mismatch: {mismatch}")
        name_trials = db.execute("SELECT candidate_key,nct_id,first_public_date,pure_phase FROM name_trials ORDER BY nct_id,candidate_key").df()
        pairs, paths, names_by_nct = candidate_pairs(indices, name_trials)
        comp = components(names_by_nct)
        pairs["component_id"] = pairs.index_nct_id.map(comp).fillna("missing:")
        no_name = pairs.component_id.eq("missing:")
        pairs.loc[no_name, "component_id"] = "trial:" + pairs.loc[no_name, "index_nct_id"]
        paths.to_parquet(out / "pair_name_paths.parquet", index=False)
        db.register("pair_input", pairs)
        db.execute("""CREATE TABLE targets AS SELECT k.nct_id,k.first_public_date,k.first_public_nct_version
            FROM first_public_keys k SEMI JOIN
            (SELECT DISTINCT target_nct_id nct_id FROM pair_input WHERE target_nct_id IS NOT NULL) p USING(nct_id)""")
        # Stage KEYS+DATES first. Only target NCTs and pre2024 versions can then
        # enter the explicit status projection. No results/2024+ status access.
        db.execute("CREATE TABLE status_history(nct_id VARCHAR,nct_version BIGINT,post_date DATE,overall_status VARCHAR,completion_date DATE,completion_date_type VARCHAR,completion_date_precision VARCHAR,is_obsolete BOOLEAN,source_file VARCHAR)")
        for source in core_files:
            db.execute(f"""CREATE TABLE eligible_core_keys AS SELECT c.nct_id,c.nct_version,
                CAST(c.last_update_post_date AS DATE) post_date FROM read_parquet({q(source)}) c
                SEMI JOIN targets t USING(nct_id) WHERE c.last_update_post_date<DATE '2024-01-01'""")
            db.execute(f"""INSERT INTO status_history SELECT c.nct_id,c.nct_version,k.post_date,
                c.overall_status,c.completion_date,c.completion_date_type,c.completion_date_precision,c.is_obsolete,{q(source.name)}
                FROM read_parquet({q(source)}) c JOIN eligible_core_keys k USING(nct_id,nct_version)
                WHERE c.last_update_post_date<DATE '2024-01-01'""")
            db.execute("DROP TABLE eligible_core_keys")
        if db.execute("SELECT count(*) FROM (SELECT nct_id,nct_version FROM status_history GROUP BY ALL HAVING count(*)>1)").fetchone()[0]:
            raise ValueError("Duplicate source status version")
        create_labels(db)
        labels = db.execute("SELECT * FROM target_labels").df().rename(columns={"nct_id": "target_nct_id"}).drop(columns="target_date")
        pairs = pairs.merge(labels, on="target_nct_id", how="left", validate="many_to_one")
        pairs["evaluation_label"] = label_as_of(pairs, "2024-01-01")
        pairs.to_parquet(out / "pairs.parquet", index=False)
        for table in ("name_trials", "targets", "status_history", "target_labels", "first_public_keys"):
            db.execute(f"COPY {table} TO {q(out/(table+'.parquet'))} (FORMAT PARQUET)")
        latest = db.execute("""SELECT * EXCLUDE(rn) FROM (SELECT *,row_number() OVER
            (PARTITION BY nct_id ORDER BY post_date DESC,nct_version DESC) rn FROM status_history) WHERE rn=1""").df()
        latest.to_parquet(out / "latest_pre2024_status_audit.parquet", index=False)
        # Full names/ambiguities are audit sidecars, never included in FEATURES.
        ambiguity = db.execute("""SELECT n.nct_id,count(*) distinct_names,
            bool_or(n.possible_combination_string) possible_combination_string,
            bool_or(n.has_obsolete_source_row) has_obsolete_source_row,
            max(f.fanout) max_name_trial_fanout FROM name_trials n
            JOIN (SELECT candidate_key,count(*) fanout FROM name_trials GROUP BY 1) f USING(candidate_key) GROUP BY 1""").df()
        ambiguity.to_parquet(out / "name_ambiguity_audit.parquet", index=False)
        summaries = []
        folds = out / "folds"
        folds.mkdir()
        for year in POLICY["folds"]:
            for a, b in CELLS:
                cell = a + "_TO_" + b
                for mode in ("name_nct", "component"):
                    tr, va, purge = prepare_fold(pairs, names_by_nct, year, cell, mode)
                    info = {"year": year, "cell": cell, "purge_mode": mode,
                            "purged_pairs": len(purge), "purged_indices": purge.index_nct_id.nunique(),
                            **support_summary(tr, va)}
                    summaries.append(info)
                    keycols = ["cell", "index_nct_id", "target_nct_id", "component_id", "label", "sample_weight"]
                    prefix = f"{year}_{cell}_{mode}"
                    tr[keycols].to_parquet(folds / (prefix + "_train.parquet"), index=False)
                    va[keycols].to_parquet(folds / (prefix + "_validation.parquet"), index=False)
                    purge.to_parquet(folds / (prefix + "_purge.parquet"), index=False)
        dump(out / "fold_support.json", summaries)
        pd.DataFrame(summaries).to_csv(out / "fold_support.csv", index=False)
        funnel = pairs.groupby("cell").apply(lambda x: pd.Series({"indices": x.index_nct_id.nunique(), "pair_rows": len(x), "linked_pairs": int(x.target_nct_id.notna().sum()), "known_pairs": int(x.evaluation_label.notna().sum()), "known_indices": x.loc[x.evaluation_label.notna(), "index_nct_id"].nunique(), "no_later_or_name_indices": x.loc[x.target_nct_id.isna(), "index_nct_id"].nunique(), "multiple_tie_indices": x.loc[x.tied_target_count.gt(1), "index_nct_id"].nunique()}), include_groups=False).reset_index().to_dict("records")
        counts = {"inherited_key_rows": inherited_count[0], "pilot_limit": pilot,
                  "index_rows": len(indices), "index_no_arm_rows": int(db.execute("SELECT count(*) FROM index_features WHERE arm_rows_missing").fetchone()[0]),
                  "index_phase_counts": indices.pure_phase.value_counts().to_dict(),
                  "first_public_pre2024_rows": db.execute("SELECT count(*) FROM first_public_keys").fetchone()[0],
                  "name_trial_rows": len(name_trials), "name_trials_registered_2020_2023": int((pd.to_datetime(name_trials.first_public_date) >= "2020-01-01").sum()),
                  "b26_replay_difference_rows": mismatch, "selected_target_ncts": len(labels),
                  "selected_target_ncts_registered_2020_2023": db.execute("SELECT count(*) FROM targets WHERE first_public_date>=DATE '2020-01-01'").fetchone()[0],
                  "pre2024_status_version_rows": db.execute("SELECT count(*) FROM status_history").fetchone()[0],
                  "reversal_ncts": int(labels.reversal_date.notna().sum()),
                  "pair_name_support_paths": len(paths), "cells": funnel,
                  "estimable_primary_fold_cells": sum(s["estimable"] for s in summaries if s["purge_mode"] == "name_nct"),
                  "estimable_component_fold_cells": sum(s["estimable"] for s in summaries if s["purge_mode"] == "component"),
                  "fits": 0, "independent_data_gate": "PENDING"}
        dump(out / "counts.json", counts)
    manifest = {"kind": "B45_data_pilot" if pilot else "B45_data_full", "policy": POLICY,
                "code_sha256": sha(Path(__file__)), "authenticated": auth,
                "counts": counts, "seconds": time.monotonic() - started,
                "output_sha256": {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob("*")) if p.is_file()}}
    dump(out / "manifest.json", manifest)
    return manifest


MODEL_SETTINGS = {
    "random_forest": {"n_estimators": 1000, "min_samples_leaf": 5, "max_features": "sqrt", "random_state": 42, "n_jobs": 2, "class_weight": None},
    "hist_gradient_boosting": {"max_iter": 200, "learning_rate": .05, "max_leaf_nodes": 15, "min_samples_leaf": 20, "l2_regularization": 1, "random_state": 42, "early_stopping": False},
}
B33_CODE_SHA = "4876ef4bde879cbfcb735bf42ff58634990c14925f0526c3cd1f5a0fd21e94ed"


def verify_data(data: Path):
    manifest = json.loads((data / "manifest.json").read_text())
    if manifest["kind"] != "B45_data_full" or manifest["counts"]["pilot_limit"] != 0:
        raise ValueError("Full eligible data required before fitting; pilot is not model-ready")
    # The source code can acquire a gated model entry point after the data run;
    # frozen data-code hash stays preserved, independent approval binds both.
    if manifest["policy"]["features"] != list(FEATURES):
        raise ValueError("Frozen data feature allowlist mismatch")
    for name, expected in manifest["output_sha256"].items():
        path = data / name
        path.resolve().relative_to(data.resolve())
        if sha(path) != expected:
            raise ValueError(f"Frozen data hash mismatch: {name}")
    return manifest


def verify_approval(approval: Path, data: Path):
    value = json.loads(approval.read_text())
    if value.get("decision") != "PASS_REAL_DATA_CHECKS" or value.get("allow_model_fits") is not True:
        raise ValueError("Independent actual data AND model-code approval required")
    evaluator = value.get("evaluator")
    forbidden = {"builder", "self", "coordinator", "root", "author", "moduleauthor",
                 "crosscompletionbuilderb45", "crossphasecompletionb45"}
    # Accept named independent reviewers, not a builder's self-attestation or
    # coordinator approval. Canonical agent paths cannot disguise the author.
    identity = re.sub(r"[\s_-]+", "", evaluator.strip().rstrip("/").rsplit("/", 1)[-1].casefold()) if isinstance(evaluator, str) else ""
    if value.get("independent") is not True or not identity or identity in forbidden:
        raise ValueError("Named independent evaluator required; builder/self/coordinator/module author cannot approve")
    expected = {"data_manifest_sha256": sha(data / "manifest.json"),
                "model_code_sha256": sha(Path(__file__)), "test_code_sha256": sha(ROOT / "tests/test_cross_phase_completion_b45.py")}
    if any(value.get(key) != actual for key, actual in expected.items()):
        raise ValueError("Independent approval does not bind exact data/code/tests")
    return value


def guard_resources(out: Path, started: float):
    if time.monotonic() - started >= 3600:
        raise TimeoutError("B45 fixed model-run 3600sec cap")
    if shutil.disk_usage(out).free < 8 * 1024 ** 3:
        raise RuntimeError("B45 free disk below 8GiB; preserve all outputs and pause")
    # Existing live quota helper; failures remain fail-closed.
    sys.path.insert(0, str(ROOT / "harness"))
    import supervisor
    usage = supervisor.read_weekly_usage()
    supervisor.check_reserve(usage, reserve_percent=7, projected_percent=1, margin_percent=1)
    if usage["used_percent"] >= 90:
        raise RuntimeError("Conservative mode at <=10% remaining; B45 fixed fits paused")
    with (out / "usage.jsonl").open("a") as f:
        f.write(json.dumps(usage) + "\n")
    return usage


def fixed_model(name):
    if name not in MODEL_SETTINGS:
        raise ValueError("Only fixed RF1000 and HGB200 allowed")
    source = Path(__file__).with_name("completion_sponsor_b33.py")
    if sha(source) != B33_CODE_SHA:
        raise ValueError("Approved B33 model/preprocessing helper changed")
    from .completion_sponsor_b33 import make_model
    model = make_model(name, True)
    if any(model.named_steps["model"].get_params()[key] != value for key, value in MODEL_SETTINGS[name].items()):
        raise ValueError("Fixed model settings mismatch")
    return model


def weighted_metrics(frame):
    from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
    y, p, w = frame.label.to_numpy(), frame.probability.to_numpy(), frame.sample_weight.to_numpy()
    if len(set(y)) != 2:
        return {"decision": "not_estimable_single_class"}
    return {"auc_completion": float(roc_auc_score(y, p, sample_weight=w)),
            "ap_completion": float(average_precision_score(y, p, sample_weight=w)),
            "brier": float(brier_score_loss(y, p, sample_weight=w)),
            "log_loss": float(log_loss(y, p, sample_weight=w, labels=[0, 1])),
            "pairs": len(frame), "indices": frame.index_nct_id.nunique(),
            "stopped_pairs": int(frame.label.eq(0).sum()), "completed_pairs": int(frame.label.eq(1).sum()),
            "effective_index_weight": float(w.sum()), "components": frame.component_id.nunique()}


def cluster_intervals(frame, draws=200):
    """Pointwise uncertainty resamples whole transitive name/NCT components."""
    import numpy as np
    groups = sorted(frame.component_id.unique())
    if len(groups) < 2 or frame.label.nunique() < 2:
        return {"decision": "not_estimable_group_uncertainty", "groups": len(groups)}
    rng = np.random.default_rng(42)
    values = defaultdict(list)
    for _ in range(draws):
        sampled = rng.choice(groups, len(groups), replace=True)
        multipliers = pd.Series(sampled).value_counts()
        replica = frame[frame.component_id.isin(multipliers.index)].copy()
        replica["sample_weight"] *= replica.component_id.map(multipliers)
        if replica.label.nunique() != 2:
            continue
        m = weighted_metrics(replica)
        for key in ("auc_completion", "ap_completion", "brier", "log_loss"):
            values[key].append(m[key])
    return {"method": "200_transitive_name_NCT_cluster_bootstrap_pointwise_not_multiplicity_adjusted",
            "requested_draws": draws, "valid_draws": len(values["auc_completion"]),
            "groups": len(groups), "intervals": {key: [float(v) for v in np.quantile(value, [.025, .975])] for key, value in values.items()}}


def fit_worker(cell: Path, out: Path, approval: Path, data: Path, name: str):
    """Only a cancellable child of an independently approved frozen run fits."""
    verify_approval(approval, data)
    freeze = json.loads((out / "freeze.json").read_text())
    if freeze["model_code_sha256"] != sha(Path(__file__)) or freeze["approval_sha256"] != sha(approval):
        raise ValueError("Worker freeze/approval mismatch")
    if cell.resolve().parent != out.resolve():
        raise ValueError("Worker cell outside frozen run")
    from threadpoolctl import threadpool_limits
    import joblib
    import numpy as np
    train = pd.read_parquet(cell / "training_features.parquet")
    valid = pd.read_parquet(cell / "validation_features.parquet")
    model = fixed_model(name)
    with threadpool_limits(limits=2):
        model.fit(train[list(FEATURES)], train.label.astype(int), model__sample_weight=train.sample_weight)
        probability = model.predict_proba(valid[list(FEATURES)])[:, 1]
    joblib.dump(model, cell / "model.joblib", compress=3)
    np.save(cell / "probabilities.npy", probability)


def run_worker(cell, out, approval, data, name, started):
    command = [sys.executable, "-m", "phase_by_phase.cross_phase_completion_b45", "--stage", "fit-worker",
               "--out", str(out), "--cell-path", str(cell), "--approval", str(approval), "--data", str(data), "--model", name]
    env = os.environ.copy()
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
        env[key] = "2"
    with (cell / "fit.log").open("w") as log:
        proc = subprocess.Popen(command, stdout=log, stderr=log, env=env)
        try:
            while True:
                remaining = 3600 - (time.monotonic() - started)
                if remaining <= 0:
                    raise TimeoutError("B45 fixed run time cap during fit")
                try:
                    status = proc.wait(timeout=min(30, remaining))
                except subprocess.TimeoutExpired:
                    guard_resources(out, started)
                    continue
                if status:
                    raise RuntimeError(f"B45 worker exit{status}: {cell / 'fit.log'}")
                guard_resources(out, started)
                break
        except BaseException:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            raise


def models(data: Path, approval: Path, out: Path, cells="p1p3"):
    """P1→P3 priority run or remaining five cells; no parameter/data selection."""
    import numpy as np
    if out.resolve().parent != PROCESSED.resolve() or not out.name.startswith("b45_") or out.exists():
        raise ValueError("Require fresh B45 model directory")
    manifest = verify_data(data)
    approved = verify_approval(approval, data)
    if cells not in ("p1p3", "remaining", "all"):
        raise ValueError("Fixed task subsets only")
    first = "PHASE1_TO_PHASE3"
    allcells = [first] + [a + "_TO_" + b for a, b in CELLS if a + "_TO_" + b != first]
    selected = [first] if cells == "p1p3" else allcells[1:] if cells == "remaining" else allcells
    out.mkdir()
    started = time.monotonic()
    freeze = {"model_code_sha256": sha(Path(__file__)), "test_code_sha256": sha(ROOT / "tests/test_cross_phase_completion_b45.py"),
              "data_manifest_sha256": sha(data / "manifest.json"), "data_code_sha256": manifest["code_sha256"],
              "approval_sha256": sha(approval), "approval": approved,
              "policy": POLICY, "features": list(FEATURES), "model_settings": MODEL_SETTINGS,
              "cells": selected, "purge_modes": ["name_nct", "component"], "years": POLICY["folds"],
              "data_outputs": manifest["output_sha256"], "max_seconds": 3600, "minimum_free_GiB": 8,
              "reserve_percent": 7, "conservative_pause_used_percent": 90,
              "prior_scores_seen": "B15/B33/B34/B38/B43_development_adaptive_no_final_holdout",
              "cohort_warning": POLICY["estimand"], "identity_warning": POLICY["identity"]}
    dump(out / "freeze.json", freeze)  # before any training/score
    features = pd.read_parquet(data / "index_features.parquet", columns=["nct_id"] + list(FEATURES))
    if features.nct_id.duplicated().any() or list(features.columns) != ["nct_id"] + list(FEATURES):
        raise ValueError("Index feature grain/allowlist mismatch")
    summaries = json.loads((data / "fold_support.json").read_text())
    reports, predictions = [], []
    for target in selected:
        for year in POLICY["folds"]:
            for mode in ("name_nct", "component"):
                support = next(x for x in summaries if x["year"] == year and x["cell"] == target and x["purge_mode"] == mode)
                base = {"cell": target, "year": year, "purge_mode": mode}
                if not support["estimable"]:
                    reports.append({**base, "decision": "not_estimable_support_threshold", "support": support})
                    dump(out / "reports.json", reports)
                    continue
                prefix = f"{year}_{target}_{mode}"
                partitions = []
                for part in ("train", "validation"):
                    keys = pd.read_parquet(data / "folds" / (prefix + "_" + part + ".parquet"))
                    keys = keys[keys.label.notna()].copy()
                    frame = keys.merge(features, left_on="index_nct_id", right_on="nct_id", how="left", validate="many_to_one", indicator=True)
                    if not frame._merge.eq("both").all():
                        raise ValueError("Missing index predictors")
                    partitions.append(frame.drop(columns=["nct_id", "_merge"]))
                tr, va = partitions
                for name in MODEL_SETTINGS:
                    guard_resources(out, started)
                    cell = out / (prefix + "_" + name)
                    cell.mkdir()
                    tr[["label", "sample_weight"] + list(FEATURES)].to_parquet(cell / "training_features.parquet", index=False)
                    va[list(FEATURES)].to_parquet(cell / "validation_features.parquet", index=False)
                    tr.drop(columns=list(FEATURES)).to_parquet(cell / "training_keys.parquet", index=False)
                    va.drop(columns=list(FEATURES)).to_parquet(cell / "validation_keys.parquet", index=False)
                    t = time.monotonic()
                    run_worker(cell, out, approval, data, name, started)
                    pred = va.drop(columns=list(FEATURES)).assign(probability=np.load(cell / "probabilities.npy"), model=name, year=year, purge_mode=mode)
                    pred.to_parquet(cell / "predictions.parquet", index=False)
                    report = {**base, "model": name, "support": support, "metrics": weighted_metrics(pred),
                              "uncertainty": cluster_intervals(pred), "seconds": time.monotonic() - t}
                    dump(cell / "report.json", report)
                    dump(cell / "manifest.json", {"freeze_sha256": sha(out / "freeze.json"),
                         "output_sha256": {p.name: sha(p) for p in sorted(cell.iterdir()) if p.is_file()}})
                    predictions.append(pred)
                    reports.append(report)
                    dump(out / "reports.json", reports)
                    print(json.dumps({**base, "model": name, "metrics": report["metrics"], "seconds": report["seconds"]}), flush=True)
    aggregates = []
    if predictions:
        combined = pd.concat(predictions, ignore_index=True)
        combined.to_parquet(out / "validation_predictions.parquet", index=False)
        for (target, mode, name), group in combined.groupby(["cell", "purge_mode", "model"]):
            aggregates.append({"cell": target, "purge_mode": mode, "model": name,
                               "metrics": weighted_metrics(group), "uncertainty": cluster_intervals(group),
                               "fold_years": sorted(group.year.unique().tolist())})
    dump(out / "aggregate_metrics.json", aggregates)
    value = {"kind": "B45_models", "freeze_sha256": sha(out / "freeze.json"), "reports": len(reports),
             "actual_fits": len(predictions), "seconds": time.monotonic() - started,
             "output_sha256": {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob("*")) if p.is_file()}}
    dump(out / "manifest.json", value)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("data", "models", "fit-worker"), default="data")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pilot", type=int, default=0)
    parser.add_argument("--data", type=Path)
    parser.add_argument("--approval", type=Path)
    parser.add_argument("--cells", choices=("p1p3", "remaining", "all"), default="p1p3")
    parser.add_argument("--cell-path", type=Path)
    parser.add_argument("--model", choices=tuple(MODEL_SETTINGS))
    args = parser.parse_args()
    if args.pilot < 0:
        parser.error("pilot must be nonnegative")
    if args.stage != "data" and (args.approval is None or args.data is None):
        parser.error("Model stages require independent --approval and full --data")
    if args.stage == "fit-worker":
        if args.cell_path is None or args.model is None:
            parser.error("Worker requires exact frozen cell/model")
        fit_worker(args.cell_path, args.out, args.approval, args.data, args.model)
        return
    result = build(args.out, args.pilot) if args.stage == "data" else models(args.data, args.approval, args.out, args.cells)
    print(json.dumps({"counts": result.get("counts"), "seconds": result["seconds"], "actual_fits": result.get("actual_fits", 0)}, default=str))


if __name__ == "__main__":
    main()
