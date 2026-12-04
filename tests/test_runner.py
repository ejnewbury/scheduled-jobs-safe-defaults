from safe_jobs.outcomes import NO_MATCH, NOT_READ
from safe_jobs.runner import plan

GOOD = {"job": "push-daily", "batch_size": 200, "timeout_seconds": 60,
        "dry_run": True, "catch_up": False}
INTERVAL = 60


def test_control_a_complete_set_of_settings_produces_a_plan():
    code, line = plan(GOOD, None, "2026-03-01T10:00:00Z", INTERVAL)
    assert code == 0 and "NORMAL RUN" in line and "DRY RUN" in line


def test_a_missing_setting_is_not_read_not_a_default():
    partial = dict(GOOD)
    del partial["batch_size"]
    code, line = plan(partial, None, "2026-03-01T10:00:00Z", INTERVAL)
    assert code == NOT_READ and "missing: batch_size" in line
    assert "NORMAL RUN" not in line  # it refused; it did not run with an invented value


def test_a_zero_timeout_is_refused_not_read_as_unlimited():
    code, line = plan(dict(GOOD, timeout_seconds=0), None, "2026-03-01T10:00:00Z", INTERVAL)
    assert code == NO_MATCH and "zero is not unlimited" in line


def test_a_non_number_batch_is_refused_and_named():
    code, line = plan(dict(GOOD, batch_size="all"), None, "2026-03-01T10:00:00Z", INTERVAL)
    assert code == NO_MATCH and "the value is 'all'" in line


def test_flags_that_are_not_stated_as_booleans_are_refused():
    code, line = plan(dict(GOOD, dry_run="true"), None, "2026-03-01T10:00:00Z", INTERVAL)
    assert code == NO_MATCH and "stated as booleans" in line


def test_catch_up_off_reports_the_gap_as_skipped_and_does_not_run():
    code, line = plan(GOOD, "2026-02-28T10:00:00Z", "2026-03-01T10:00:00Z", INTERVAL)
    assert code == 0 and "SKIPPED CATCH-UP" in line and "1440.0 min" in line
    assert "NORMAL RUN" not in line


def test_catch_up_on_names_the_cap_it_runs_under():
    code, line = plan(dict(GOOD, catch_up=True), "2026-02-28T10:00:00Z", "2026-03-01T10:00:00Z", INTERVAL)
    assert code == 0 and "CATCH-UP ON" in line and "capped at 200" in line


def test_settings_that_cannot_be_read_are_not_read_not_empty():
    code, line = plan(None, None, "2026-03-01T10:00:00Z", INTERVAL)
    assert code == NOT_READ and "could not be read" in line
