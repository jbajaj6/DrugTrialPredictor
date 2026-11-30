from collections import defaultdict
import json

import pandas as pd
import pytest

from phase_by_phase import cross_phase_completion_b45 as b


def indices(rows):
    return pd.DataFrame(rows, columns=["nct_id", "first_public_date", "pure_phase"]).assign(first_public_nct_version=0)


def names(rows):
    return pd.DataFrame(rows, columns=["nct_id", "first_public_date", "pure_phase", "candidate_key"])


def test_six_cells_and_no_name_index_preserved():
    x = indices([("A", "2010-01-01", "PHASE1"), ("B", "2011-01-01", "PHASE2"), ("C", "2012-01-01", "PHASE3")])
    p, paths, _ = b.candidate_pairs(x, names([]))
    assert len(p) == 6
    assert set(p.cell) == {a + "_TO_" + z for a, z in b.CELLS}
    assert (p[p.index_phase.eq(p.target_phase)].target_nct_id == ["A", "B", "C"]).all()
    assert p.target_nct_id.isna().sum() == 3
    assert paths.empty


def test_earliest_across_names_all_ties_dedup_and_no_outcome_selection():
    x = indices([("A", "2010-01-01", "PHASE1")])
    nt = names([("A", "2010-01-01", "PHASE1", "x"), ("A", "2010-01-01", "PHASE1", "y"),
                ("B", "2011-01-01", "PHASE2", "x"), ("B", "2011-01-01", "PHASE2", "y"),
                ("C", "2011-01-01", "PHASE2", "y"), ("D", "2012-01-01", "PHASE2", "x"),
                ("E", "2010-01-01", "PHASE2", "y")])
    p, paths, _ = b.candidate_pairs(x, nt)
    p = p[p.target_phase.eq("PHASE2")]
    assert list(p.target_nct_id) == ["B", "C"]
    assert p.base_weight.tolist() == [.5, .5]
    assert len(paths) == 3
    assert p.shared_name_count.tolist() == [2, 1]


def test_full_pre2024_target_extension_not_pre2020_only():
    x = indices([("A", "2019-12-31", "PHASE1")])
    p, _, _ = b.candidate_pairs(x, names([("A", "2019-12-31", "PHASE1", "x"), ("B", "2023-12-31", "PHASE3", "x")]))
    assert p[p.target_phase.eq("PHASE3")].target_nct_id.tolist() == ["B"]


@pytest.fixture
def db():
    with b.connect() as db:
        db.execute("CREATE TABLE targets(nct_id VARCHAR,first_public_date DATE)")
        db.execute("CREATE TABLE status_history(nct_id VARCHAR,nct_version BIGINT,post_date DATE,overall_status VARCHAR,completion_date DATE,completion_date_type VARCHAR,completion_date_precision VARCHAR,is_obsolete BOOLEAN)")
        yield db


def trial(db, nct, events, date="2010-01-15"):
    db.execute("INSERT INTO targets VALUES (?,?)", [nct, date])
    for i, event in enumerate(events):
        db.execute("INSERT INTO status_history VALUES (?,?,?,?,?,?,?,?)", [nct, i, *event])


def test_actual_date_guard_month_conservative_and_stopped(db):
    trial(db, "good", [("2011-01-01", "COMPLETED", "2010-03-05", "ACTUAL", "day", False)])
    trial(db, "estimated", [("2011-01-01", "COMPLETED", "2010-03-05", "ESTIMATED", "day", False)])
    trial(db, "month_overlap", [("2011-01-01", "COMPLETED", "2010-01-31", "ACTUAL", "month", False)])
    trial(db, "future_day", [("2011-01-01", "COMPLETED", "2011-01-02", "ACTUAL", "day", False)])
    trial(db, "future_month_end", [("2010-03-15", "COMPLETED", "2010-03-01", "ACTUAL", "month", False)])
    trial(db, "stopped", [("2011-01-01", "TERMINATED", None, None, None, False)])
    trial(db, "ongoing", [("2011-01-01", "RECRUITING", None, None, None, False)])
    b.create_labels(db)
    result = dict(db.execute("SELECT nct_id,completion_label FROM target_labels").fetchall())
    assert result == {"good": 1, "estimated": None, "month_overlap": None, "future_day": None, "future_month_end": None, "stopped": 0, "ongoing": None}


def test_first_terminal_no_recovery_by_selecting_later_success_and_reversals(db):
    trial(db, "reversal", [("2011-01-01", "WITHDRAWN", None, None, None, False), ("2012-01-01", "COMPLETED", "2011-10-01", "ACTUAL", "day", False)])
    trial(db, "reopened", [("2011-01-01", "COMPLETED", "2010-10-01", "ACTUAL", "day", False), ("2012-01-01", "RECRUITING", None, None, None, False)])
    b.create_labels(db)
    p = db.execute("SELECT *,DATE '2010-01-15' index_date FROM target_labels").df()
    assert b.label_as_of(p, "2012-01-01").notna().all()
    assert b.label_as_of(p, "2012-01-02").isna().all()
    assert p.set_index("nct_id").loc["reversal", "completion_label"] == 0


def test_obsolete_and_same_checkpoint_status_not_terminal(db):
    trial(db, "A", [("2010-01-15", "WITHDRAWN", None, None, None, False), ("2011-01-01", "WITHDRAWN", None, None, None, True), ("2012-01-01", "TERMINATED", None, None, None, False)])
    b.create_labels(db)
    assert db.execute("SELECT completion_label_date,terminal_version FROM target_labels").fetchone() == (pd.Timestamp("2012-01-01").date(), 2)


def test_strict_label_cutoff_and_index_date_guard():
    p = pd.DataFrame({"completion_label": [1, 1, 0], "completion_label_date": ["2016-01-01", "2015-12-31", "2010-01-01"], "index_date": ["2010-01-01"] * 3, "reversal_date": [None, "2016-01-01", None]})
    result = b.label_as_of(p, "2016-01-01")
    assert pd.isna(result[0]) and result[1] == 1 and pd.isna(result[2])


def fold_pairs():
    p = pd.DataFrame({"cell": ["PHASE1_TO_PHASE3"] * 5,
                      "index_nct_id": ["train_sharedtarget", "train_sharedname", "train_bridge", "train_safe", "validation"],
                      "target_nct_id": ["targetv", "other", "far", "safe", "targetv"],
                      "index_date": ["2010-01-01"] * 4 + ["2016-01-01"],
                      "completion_label": [1] * 5, "completion_label_date": ["2014-01-01"] * 4 + ["2020-01-01"],
                      "reversal_date": [None] * 5, "component_id": ["g"] * 3 + ["safe", "g"]})
    nt = defaultdict(set, {"validation": {"v"}, "targetv": {"v"}, "train_sharedname": {"v"}, "train_bridge": {"bridge"}, "far": {"far"}})
    return p, nt


def test_shared_target_cannot_be_own_training_index_and_unknown_validation_still_purges():
    p, nt = fold_pairs()
    p.loc[0, "index_nct_id"] = "targetv"
    p.loc[4, "completion_label"] = None
    tr, va, purge = b.prepare_fold(p, nt, 2016, "PHASE1_TO_PHASE3")
    assert set(tr.index_nct_id) == {"train_bridge", "train_safe"}
    assert set(purge.purge_reason) == {"shared_index_or_target_nct", "shared_recorded_name"}
    assert va.label.isna().all()


def test_transitive_component_sensitivity_and_no_name_union_collisions():
    p, nt = fold_pairs()
    tr, _, purge = b.prepare_fold(p, nt, 2016, "PHASE1_TO_PHASE3", "component")
    assert tr.index_nct_id.tolist() == ["train_safe"]
    assert "transitive_component" in set(purge.purge_reason)
    comp = b.components({"A": {"x"}, "B": {"x", "y"}, "C": {"y"}, "D": {"z"}})
    assert comp["A"] == comp["C"] != comp["D"]


def test_known_target_weights_normalize_per_index_not_path_count():
    p, nt = fold_pairs()
    p = pd.concat([p.iloc[[3]], p.iloc[[3]], p.iloc[[4]]], ignore_index=True)
    p.loc[1, "target_nct_id"] = "safe2"
    tr, va, _ = b.prepare_fold(p, nt, 2016, "PHASE1_TO_PHASE3")
    assert tr.sample_weight.tolist() == [.5, .5]
    assert va.sample_weight.tolist() == [1]
    p.loc[1, "completion_label"] = None
    tr, _, _ = b.prepare_fold(p, nt, 2016, "PHASE1_TO_PHASE3")
    assert tr.sample_weight.tolist() == [1, 0]


def test_support_counts_distinct_indices_not_ties():
    p, nt = fold_pairs()
    tr, va, _ = b.prepare_fold(p, nt, 2016, "PHASE1_TO_PHASE3")
    tr = pd.concat([tr] * 100, ignore_index=True)
    summary = b.support_summary(tr, va)
    assert not summary["estimable"]
    assert summary["train_known_indices"] == 2


def test_predictor_firewall_and_no_fit_entrypoint():
    assert set(b.FEATURES) == set(b.CAT + b.NUM + b.FLAGS + b.SPONSOR)
    assert not any(any(s in x for s in ("target", "finance", "completion", "name", "status", "date", "fanout")) for x in b.FEATURES)
    assert not hasattr(b, "make_model")


def test_fresh_output_scope_guard(tmp_path):
    with pytest.raises(ValueError, match="fresh"):
        b.build(tmp_path / "wrong")


def test_gate_rejects_missing_approval_and_unbound_data_code(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / "manifest.json").write_text("{}")
    approval = tmp_path / "approval.json"
    approval.write_text(json.dumps({"decision": "PASS_SYNTHETIC", "allow_model_fits": True}))
    with pytest.raises(ValueError, match="actual data"):
        b.verify_approval(approval, data)
    approval.write_text(json.dumps({"decision": "PASS_REAL_DATA_CHECKS", "allow_model_fits": True,
                                    "independent": True, "evaluator": "independent_test_reviewer"}))
    with pytest.raises(ValueError, match="exact data/code/tests"):
        b.verify_approval(approval, data)


def test_full_data_gate_rejects_pilot_and_changed_artifact(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({"kind": "B45_data_pilot", "counts": {"pilot_limit": 300}}))
    with pytest.raises(ValueError, match="Full eligible"):
        b.verify_data(tmp_path)
    path.write_text(json.dumps({"kind": "B45_data_full", "counts": {"pilot_limit": 0}, "policy": {"features": list(b.FEATURES)}, "output_sha256": {"rows.parquet": "wrong"}}))
    (tmp_path / "rows.parquet").write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash mismatch"):
        b.verify_data(tmp_path)


def test_fixed_estimators_and_train_only_preprocessing():
    for name, expected in b.MODEL_SETTINGS.items():
        model = b.fixed_model(name)
        params = model.named_steps["model"].get_params()
        assert all(params[k] == v for k, v in expected.items())
        assert set(sum([cols for _, _, cols in model.named_steps["preprocess"].transformers], [])) == set(b.FEATURES)
        assert not hasattr(model.named_steps["preprocess"], "transformers_")
    with pytest.raises(ValueError, match="fixed"):
        b.fixed_model("tuned")


def test_weighted_metric_and_component_uncertainty_not_pair_independence():
    p = pd.DataFrame({"index_nct_id": ["A", "A", "B", "C"], "component_id": ["g1", "g1", "g2", "g3"],
                      "label": [1, 0, 1, 0], "sample_weight": [.5, .5, 1, 1], "probability": [.8, .2, .7, .3]})
    m = b.weighted_metrics(p)
    assert m["auc_completion"] == 1
    assert m["effective_index_weight"] == 3
    assert m["indices"] == 3 and m["pairs"] == 4
    ci = b.cluster_intervals(p, draws=10)
    assert ci["groups"] == 3 and ci["requested_draws"] == 10
    assert ci["valid_draws"] <= 10
    assert ci["intervals"]["auc_completion"] == [1., 1.]


def test_disk_guard_fails_before_quota_read(tmp_path, monkeypatch):
    from collections import namedtuple
    Usage = namedtuple("Usage", "total used free")
    monkeypatch.setattr(b.shutil, "disk_usage", lambda _: Usage(10, 9, 1))
    with pytest.raises(RuntimeError, match="8GiB"):
        b.guard_resources(tmp_path, b.time.monotonic())


@pytest.mark.parametrize("evaluator", [None, "", "  ", "builder", "SELF", "coordinator", "module author", "module_author",
                                      "cross_completion_builder_b45", "/root/cross_completion_builder_b45", "cross_phase_completion_b45", "/root"])
def test_gate_rejects_builder_self_unnamed_or_module_author(tmp_path, evaluator):
    data = tmp_path / "data"
    data.mkdir()
    (data / "manifest.json").write_text("{}")
    value = {"decision": "PASS_REAL_DATA_CHECKS", "allow_model_fits": True, "independent": True,
             "evaluator": evaluator, "data_manifest_sha256": b.sha(data / "manifest.json"),
             "model_code_sha256": b.sha(b.Path(b.__file__)), "test_code_sha256": b.sha(b.ROOT / "tests/test_cross_phase_completion_b45.py")}
    approval = tmp_path / "approval.json"
    approval.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="Named independent"):
        b.verify_approval(approval, data)


@pytest.mark.parametrize("independent", [False, None, 1, "true"])
def test_gate_requires_literal_independence_and_exact_hashes(tmp_path, independent):
    data = tmp_path / "data"
    data.mkdir()
    (data / "manifest.json").write_text("{}")
    value = {"decision": "PASS_REAL_DATA_CHECKS", "allow_model_fits": True, "independent": independent,
             "evaluator": "/root/independent_data_evaluator", "data_manifest_sha256": b.sha(data / "manifest.json"),
             "model_code_sha256": b.sha(b.Path(b.__file__)), "test_code_sha256": b.sha(b.ROOT / "tests/test_cross_phase_completion_b45.py")}
    approval = tmp_path / "approval.json"
    approval.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="Named independent"):
        b.verify_approval(approval, data)
    value["independent"] = True
    approval.write_text(json.dumps(value))
    assert b.verify_approval(approval, data) == value  # synthetic gate fixture, never a real-data approval
    for key in ("data_manifest_sha256", "model_code_sha256", "test_code_sha256"):
        tampered = {**value, key: "wrong"}
        approval.write_text(json.dumps(tampered))
        with pytest.raises(ValueError, match="exact data/code/tests"):
            b.verify_approval(approval, data)


@pytest.mark.parametrize("name", tuple(b.MODEL_SETTINGS))
def test_actual_weighted_synthetic_fit_nullable_missing_and_unseen_category(name):
    """Actually fit BOTH fixed estimators, never any real source/target rows."""
    import numpy as np
    from threadpoolctl import threadpool_limits
    rng = np.random.default_rng(42)
    count = 80
    train = pd.DataFrame({col: rng.normal(size=count) for col in b.NUM + b.SPONSOR})
    for col in b.FLAGS:
        train[col] = pd.Series(([True, False, pd.NA, False] * 20), dtype="boolean")
    for col in b.CAT:
        train[col] = pd.Series(["train_a", "train_b", None, "train_a"] * 20, dtype="category")
    train[b.NUM[0]] = pd.Series([pd.NA] * count, dtype="Float64")
    train.loc[::5, b.NUM[1]] = np.nan
    train = train[list(b.FEATURES)]
    validation = train.iloc[:12].copy()
    for col in b.CAT:
        validation[col] = pd.Categorical(["validation_only"] * len(validation))
    label = np.tile([0, 1], count // 2)
    weight = np.tile([.25, .75, 1., 2.], count // 4)
    model = b.fixed_model(name)
    with threadpool_limits(limits=2):
        model.fit(train, label, model__sample_weight=weight)
        probability = model.predict_proba(validation)[:, 1]
    assert len(probability) == len(validation)
    assert np.isfinite(probability).all() and ((probability >= 0) & (probability <= 1)).all()
    fitted = model.named_steps["model"]
    assert all(fitted.get_params()[key] == value for key, value in b.MODEL_SETTINGS[name].items())
    assert len(fitted.estimators_) == 1000 if name == "random_forest" else fitted.n_iter_ == 200
    pre = model.named_steps["preprocess"]
    assert all("validation_only" not in categories for categories in pre.named_transformers_["categorical"].named_steps["encode"].categories_)
    assert pre.named_transformers_["numeric"].named_steps["impute"].statistics_[0] == 0  # all-missing train column retained
