"""Presentation safeguards and exact accepted-data projection, without fitting."""
import json
from pathlib import Path

import pytest

from phase_by_phase import phase_auc_report_b44 as report


def completion_fixture():
    return [dict(scope="aggregate", subgroup="phase_category", value=phase, model=model,
                 feature_set=group, n=n, completed=n - 100, stopped=100,
                 auc_completion=.65, ap_completion=.8, brier=.1)
            for phase, n in report.COMPLETION_COUNTS.items() for model in report.MODELS
            for group in report.COMPLETION_GROUPS]


def progression_fixture():
    return [dict(cohort="broad", phase=phase, model=model, feature_group=group, n=n,
                 positive=positive, estimable=True, auc=.65, ap=.1, brier=.05)
            for phase, (n, positive) in report.PROGRESSION_COUNTS.items()
            for model in report.PROGRESSION_MODELS for group in report.PROGRESSION_GROUPS]


def authenticated_fixture(tmp_path, member, value):
    tmp_path.mkdir(exist_ok=True)
    (tmp_path / member).write_text(json.dumps(value))
    (tmp_path / "manifest.json").write_text(json.dumps({"output_sha256": {member: report.digest(tmp_path / member)}}))
    return report.digest(tmp_path / "manifest.json")


def test_authenticate_before_project(tmp_path):
    pin = authenticated_fixture(tmp_path, "metrics.json", progression_fixture())
    rows, auth = report.authenticated_member(tmp_path, "metrics.json", pin)
    assert len(report.project_progression(rows)) == 8
    assert auth["member_sha256"] == report.digest(tmp_path / "metrics.json")
    (tmp_path / "metrics.json").write_text("not even JSON")
    with pytest.raises(ValueError, match="Unauthenticated member"):
        report.authenticated_member(tmp_path, "metrics.json", pin)


def test_manifest_tamper_rejected(tmp_path):
    pin = authenticated_fixture(tmp_path, "metrics.json", [])
    (tmp_path / "manifest.json").write_text("invalid JSON")
    with pytest.raises(ValueError, match="Unauthenticated manifest"):
        report.authenticated_member(tmp_path, "metrics.json", pin)


@pytest.mark.parametrize("project,fixture", [(report.project_completion, completion_fixture), (report.project_progression, progression_fixture)])
def test_incomplete_duplicate(project, fixture):
    rows = fixture()
    assert len(project(rows)) == len(rows)
    with pytest.raises(ValueError, match="Incomplete"):
        project(rows[:-1])
    with pytest.raises(ValueError, match="Duplicate"):
        project(rows + [rows[0]])


@pytest.mark.parametrize("field,value", [("value", "PHASE4"), ("model", "new-model"),
                                        ("feature_set", "sec"), ("n", 12), ("completed", -1),
                                        ("auc_completion", None), ("auc_completion", float("nan")),
                                        ("auc_completion", 1.01), ("brier", True)])
def test_completion_unsupported(field, value):
    rows = completion_fixture()
    rows[0][field] = value
    with pytest.raises(ValueError):
        report.project_completion(rows)


@pytest.mark.parametrize("field,value", [("phase", 3), ("phase", True), ("model", "new-model"),
                                        ("feature_group", "sec"), ("n", 50), ("positive", 4),
                                        ("estimable", False), ("auc", float("inf"))])
def test_progression_unsupported(field, value):
    rows = progression_fixture()
    rows[0][field] = value
    with pytest.raises(ValueError):
        report.project_progression(rows)


def test_completion_supports_must_match():
    rows = completion_fixture()
    rows[0]["completed"] -= 1
    rows[0]["stopped"] += 1
    with pytest.raises(ValueError, match="Unmatched"):
        report.project_completion(rows)


def test_actual_accepted_values():
    c, _ = report.authenticated_member(report.COMPLETION, "subgroups.json", report.PINS["completion"])
    p, _ = report.authenticated_member(report.PROGRESSION, "metrics.json", report.PINS["progression"])
    completion, progression = report.project_completion(c), report.project_progression(p)
    assert len(completion) == 12 and len(progression) == 8
    assert {r["n"] for r in completion} == {4536, 4855, 2935}
    assert {r["n"] for r in progression} == {2412, 2338}
    observed = {(r["phase"], r["model"], r["feature_group"]): r["auc"] for r in progression}
    assert observed["Phase 1 → Phase 2", "HGB", "design_history"] == .6978682870189681
    assert observed["Phase 2 → Phase 3", "HGB", "design_history"] == .6539478573803517
    assert observed["Phase 1 → Phase 2", "RF", "design"] == .6722494340800874
    for row in completion:
        original = next(x for x in c if x.get("scope") == "aggregate" and x.get("subgroup") == "phase_category" and
                        (x["value"], x["model"], x["feature_set"]) == (row["phase"], row["source_model"], row["feature_group"]))
        assert (row["auc"], row["n"], row["positive"]) == (original["auc_completion"], original["n"], original["completed"])


def test_html_figures_sidecar_and_no_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "ROOT", tmp_path)
    (tmp_path / "data/processed").mkdir(parents=True)
    out = tmp_path / "data/processed/b44_phase_auc_report_fixture"
    prefix = tmp_path / "visualizations/phase-auc-2026-11-30-fixture"
    manifest = report.build(out, prefix)
    assert len(manifest["output_sha256"]) == 6
    for member, digest in manifest["output_sha256"].items():
        assert report.digest(tmp_path / member) == digest
    html = prefix.with_suffix(".html").read_text()
    assert report.PENDING in html
    assert "BLOCKED" in html and "NSF has zero" in html
    assert "strict original-vintage" in html.lower()
    assert "0.6978682870189681" in html
    assert html.count("<tbody>") == 1 and html.count("<td>progression /") == 8
    scores = json.loads((out / "scores.json").read_text())
    assert scores["phase1_to_phase3"]["auc"] is None
    assert scores["training_performed"] is False
    svg = Path(str(prefix) + "-progression.svg").read_text()
    assert "not estimated" in svg and "0.50" in svg and "0.6979" in svg
    original = prefix.with_suffix(".html").read_bytes()
    with pytest.raises(ValueError, match="never overwrite"):
        report.build(out, prefix)
    assert prefix.with_suffix(".html").read_bytes() == original


def test_existing_figure_prevents_output_creation(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "ROOT", tmp_path)
    (tmp_path / "data/processed").mkdir(parents=True)
    (tmp_path / "visualizations").mkdir()
    prefix = tmp_path / "visualizations/phase-auc-2026-11-30-fixture"
    Path(str(prefix) + "-completion.png").write_bytes(b"preserved")
    out = tmp_path / "data/processed/b44_phase_auc_report_fixture"
    with pytest.raises(ValueError, match="never overwrite"):
        report.build(out, prefix)
    assert not out.exists()


def test_out_of_scope_rejected(tmp_path):
    with pytest.raises(ValueError, match="scope"):
        report.build(tmp_path / "other", tmp_path / "other")
