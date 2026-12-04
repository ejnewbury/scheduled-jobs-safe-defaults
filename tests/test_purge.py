from safe_jobs.outcomes import NO_MATCH, NOT_READ
from safe_jobs.purge import plan_purge

CUTOFF = "2026-02-01T00:00:00Z"
LIMIT = 3


def rows():
    return [
        {"id": "r1", "at": "2026-01-10T00:00:00Z", "state": "done", "verified": True},
        {"id": "r2", "at": "2026-01-10T00:00:00Z", "state": "claimed", "done": False, "verified": True},
        {"id": "r3", "at": "2026-01-10T00:00:00Z", "state": "done", "verified": False},
        {"id": "r4", "at": "2026-03-01T00:00:00Z", "state": "done", "verified": True},
    ]


def test_control_old_verified_work_is_planned_and_named():
    code, line = plan_purge(rows(), CUTOFF, LIMIT)
    plan_line = line.split("\n")[0]
    assert code == 0 and plan_line == "PLAN 1 to remove: r1"
    assert "r2" not in plan_line and "r3" not in plan_line


def test_a_cutoff_that_is_not_stated_is_not_everything():
    code, line = plan_purge(rows(), None, LIMIT)
    assert code == NOT_READ and "no cutoff is not" in line


def test_in_flight_work_is_held_not_deleted():
    code, line = plan_purge(rows(), CUTOFF, LIMIT)
    assert "HELD r2" in line and "in flight" in line
    assert "REFUSED 2" in line


def test_an_unverified_backup_is_held_even_when_it_is_old():
    code, line = plan_purge(rows(), CUTOFF, LIMIT)
    assert "HELD r3" in line and "never verified" in line


def test_the_plan_is_capped_and_what_is_left_over_is_named():
    many = [{"id": "x" + str(i), "at": "2026-01-01T00:00:00Z", "state": "done", "verified": True}
            for i in range(6)]
    code, line = plan_purge(many, CUTOFF, LIMIT)
    assert code == 0 and "PLAN 3 to remove" in line and "LEFT FOR THE NEXT RUN 3" in line
    assert "x3" in line and "x5" in line


def test_rows_that_are_not_past_the_cutoff_are_not_in_the_plan():
    code, line = plan_purge(rows(), CUTOFF, LIMIT)
    assert "r4" not in line


def test_a_batch_limit_that_is_not_positive_is_refused():
    code, line = plan_purge(rows(), CUTOFF, 0)
    assert code == NO_MATCH and "the value is 0" in line


def test_unreadable_rows_are_not_read_not_an_empty_table():
    code, line = plan_purge(None, CUTOFF, LIMIT)
    assert code == NOT_READ and "could not be read" in line
    assert code != plan_purge([], CUTOFF, LIMIT)[0]
