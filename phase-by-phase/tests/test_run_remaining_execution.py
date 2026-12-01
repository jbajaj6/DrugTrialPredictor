"""Execution-clock regressions; fake children, live usage, signals and waits only."""

import json
from pathlib import Path
import runpy
import signal
import socket
import sqlite3
import subprocess
import sys
import types
from unittest.mock import Mock, call

import pytest


WRAPPER = Path(__file__).resolve().parents[1] / "harness/run_remaining_execution.py"
RESERVE = {"reserve_percent": 7, "projected_percent": 1, "margin_percent": 1}


@pytest.mark.parametrize(
    "remaining,ticks,guard,usage_failure,kill_escalation,completes,expected",
    [
        pytest.param(5, [0, 6, 7], False, False, False, False, -15,
                     id="remaining-budget-timeout-term-cleanup"),
        pytest.param(5, [0, 6, 7], False, False, True, False, -9,
                     id="remaining-budget-timeout-kill-escalation"),
        pytest.param(None, [0, 3599, 3600], False, False, False, True, 0,
                     id="default-original-budget-success"),
        pytest.param(5000, [0, 3601, 3602], False, False, False, False, -15,
                     id="cannot-extend-original-3600-second-cap"),
        pytest.param(100, [0, 61, 61, 62, 63], True, False, False, True, 0,
                     id="fresh-outer-guard-success"),
        pytest.param(100, [0, 61, 61, 62], True, True, False, False, -15,
                     id="fresh-outer-guard-fails-closed-with-cleanup"),
    ],
)
def test_execution_deadline_and_guard_cleanup(
    tmp_path, monkeypatch, capsys,
    remaining, ticks, guard, usage_failure, kill_escalation, completes, expected,
):
    """Run the actual orchestration script, never its configured child command."""
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "phase-by-phase/data/processed/mock_supervisor"
    folder.mkdir(parents=True)
    db = sqlite3.connect(folder / "state.sqlite")
    db.executescript(
        "CREATE TABLE tasks(id TEXT PRIMARY KEY);"
        "INSERT INTO tasks VALUES('MOCK_ONLY');"
        "CREATE TABLE attempts(id INTEGER PRIMARY KEY, process_group_id INTEGER,"
        " exit_code INTEGER, failure TEXT);"
        "INSERT INTO attempts(id) VALUES(9);"
    )

    usage = {"used_percent": 46}
    events = []
    supervisor = types.ModuleType("supervisor")
    supervisor.connect = Mock(return_value=db)
    supervisor.add_task = Mock()
    supervisor.prepare_attempt = Mock(return_value=("MOCK_ONLY", 9))

    def read_usage():
        events.append("fresh_usage")
        if usage_failure and events.count("fresh_usage") == 2:
            raise RuntimeError("fresh guard failed")
        return usage.copy()

    supervisor.read_weekly_usage = Mock(side_effect=read_usage)
    supervisor.check_reserve = Mock(side_effect=lambda *_args, **_kwargs: events.append("reserve"))

    def finish(_db, attempt, code, failure):
        assert _db is db
        db.execute("UPDATE attempts SET exit_code=?,failure=? WHERE id=?",
                   (code, failure, attempt))

    supervisor.finish_attempt = Mock(side_effect=finish)
    monkeypatch.setitem(sys.modules, "supervisor", supervisor)

    process = Mock(pid=919191, returncode=0 if completes else expected)
    process.poll.side_effect = [None, 0] if completes else [None]
    if kill_escalation:
        process.wait.side_effect = [subprocess.TimeoutExpired("mock", 15), -9]

    def start_child(*_args, **_kwargs):
        events.append("mock_launch")
        return process

    popen = Mock(side_effect=start_child)
    kill = Mock()
    sleep = Mock()
    disk = Mock(return_value=types.SimpleNamespace(free=20 * 1024**3))
    monkeypatch.setattr(subprocess, "Popen", popen)
    monkeypatch.setattr(subprocess, "run", Mock(side_effect=AssertionError("No real subprocess")))
    monkeypatch.setattr(subprocess, "check_output", Mock(side_effect=AssertionError("No real subprocess")))
    monkeypatch.setattr(socket, "create_connection", Mock(side_effect=AssertionError("No network")))
    monkeypatch.setattr("os.killpg", kill)
    monkeypatch.setattr("time.monotonic", Mock(side_effect=ticks))
    monkeypatch.setattr("time.sleep", sleep)
    monkeypatch.setattr("shutil.disk_usage", disk)

    config = {"supervisor": "mock_supervisor", "task": "MOCK_ONLY",
              "description": "Mock execution-clock regression", "log": "attempt.log",
              "strategy": "mock", "args": ["NO_REAL_PROCESS"], "inner_guard": not guard}
    if remaining is not None:
        config["remaining_seconds"] = remaining
    monkeypatch.setattr(sys, "argv", [str(WRAPPER), json.dumps(config)])

    try:
        with pytest.raises(SystemExit) as exited:
            runpy.run_path(str(WRAPPER), run_name="__main__")

        assert exited.value.code == expected
        supervisor.connect.assert_called_once_with(folder / "state.sqlite")
        supervisor.add_task.assert_not_called()
        supervisor.prepare_attempt.assert_called_once_with(db, "MOCK_ONLY", "mock", folder / "attempt.log")
        assert events[:3] == ["fresh_usage", "reserve", "mock_launch"]
        assert supervisor.read_weekly_usage.call_count == (2 if guard else 1)
        assert supervisor.check_reserve.call_args_list == [call(usage, **RESERVE)] * (2 if guard and not usage_failure else 1)

        popen.assert_called_once()
        assert popen.call_args.args[0] == [sys.executable, "-u", "NO_REAL_PROCESS"]
        assert popen.call_args.kwargs["start_new_session"] is True
        assert popen.call_args.kwargs["stderr"] is subprocess.STDOUT
        supervisor.finish_attempt.assert_called_once()
        finish_args = supervisor.finish_attempt.call_args.args
        assert finish_args[:3] == (db, 9, expected)
        pid, stored_code, failure = db.execute(
            "SELECT process_group_id,exit_code,failure FROM attempts WHERE id=9"
        ).fetchone()
        assert (pid, stored_code, failure) == (process.pid, expected, finish_args[3])

        if completes:
            kill.assert_not_called()
            process.wait.assert_not_called()
            sleep.assert_called_once_with(5)
            assert failure == ""
        else:
            signals = [call(process.pid, signal.SIGTERM)]
            waits = [call(timeout=15)]
            if kill_escalation:
                signals.append(call(process.pid, signal.SIGKILL))
                waits.append(call())
            assert kill.call_args_list == signals
            assert process.wait.call_args_list == waits
            sleep.assert_not_called()
            assert ("fresh guard failed" if usage_failure else "Original cumulative task cap") in failure
        assert disk.call_count == (1 if guard and not usage_failure else 0)

        log = [json.loads(line) for line in (folder / "attempt.log").read_text().splitlines()]
        assert log[0]["initial_live_usage"] == usage
        assert len(log) == (2 if guard and not usage_failure else 1)
        output = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
        assert output[-1]["exit_code"] == expected
        assert output[-1]["failure"] == failure
    finally:
        db.close()
