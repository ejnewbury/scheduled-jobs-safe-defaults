"""The CLI's exit code must name the weakest fact it printed.

The red case here is the one the process itself can get wrong: a fact the CLI prints on its own authority
(an unreadable state file) was not counted, and the calls that need it were unguarded, so the run printed
the absence and then crashed. Printing a fact and exiting with a different one is the same defect the
library exists to prevent.
"""
import json
import os

import run
from safe_jobs.outcomes import CONFIRMED, NO_MATCH, NOT_READ


def write(tmp, name, value):
    with open(os.path.join(str(tmp), name), "w", encoding="utf-8") as fh:
        json.dump(value, fh)


def base(tmp, monkeypatch):
    monkeypatch.setenv("SJ_JOB", "push-daily")
    monkeypatch.setenv("SJ_BATCH_SIZE", "200")
    monkeypatch.setenv("SJ_TIMEOUT_SECONDS", "60")
    monkeypatch.setenv("SJ_DRY_RUN", "true")
    monkeypatch.setenv("SJ_CATCH_UP", "false")
    monkeypatch.setenv("SJ_DAILY_CAP", "10")
    monkeypatch.setenv("SJ_TZ_OFFSET_MINUTES", "0")
    write(tmp, "claims.json", {})
    write(tmp, "count.json", 3)
    write(tmp, "rows.json", [{"id": "row-1", "at": "2026-01-10T00:00:00Z", "state": "done", "verified": True}])
    write(tmp, "sent.json", {})
    write(tmp, "state.json", {"job": "push-daily", "as_of": "2026-03-01T10:00:00Z", "lease_minutes": 30,
                              "interval_minutes": 60, "recipient": "someone@example.com",
                              "cutoff": "2026-02-01T00:00:00Z", "batch_limit": 3,
                              "counted_for": "2026-03-01", "last_run": "2026-03-01T09:55:00Z"})


def test_control_every_answer_is_a_fact_and_the_exit_is_zero(tmp_path, monkeypatch, capsys):
    base(tmp_path, monkeypatch)
    code = run.main(["run.py", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == CONFIRMED and "NOT READ" not in out and "NO MATCH" not in out


def test_a_refused_answer_exits_two(tmp_path, monkeypatch, capsys):
    base(tmp_path, monkeypatch)
    write(tmp_path, "count.json", 10)  # at the cap: looked, nothing to send
    code = run.main(["run.py", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == NO_MATCH and "the count is 10" in out


def test_the_fact_the_cli_prints_itself_is_counted_like_any_other(tmp_path, monkeypatch, capsys):
    base(tmp_path, monkeypatch)
    os.remove(os.path.join(str(tmp_path), "state.json"))  # every part can still be asked; the state cannot
    code = run.main(["run.py", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == NOT_READ and "NOT READ" in out
    assert "cannot be answered" in out  # it names what it could not read, and does not crash


def test_a_part_answer_that_cannot_be_read_exits_three(tmp_path, monkeypatch, capsys):
    base(tmp_path, monkeypatch)
    monkeypatch.delenv("SJ_DAILY_CAP", raising=False)
    code = run.main(["run.py", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == NOT_READ and "not unlimited" in out


def test_no_arguments_is_not_read_not_zero(tmp_path, monkeypatch):
    assert run.main(["run.py"]) == NOT_READ
