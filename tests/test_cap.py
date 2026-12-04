from safe_jobs.cap import allow, day_key
from safe_jobs.outcomes import NO_MATCH, NOT_READ

INSTANT = "2026-03-01T01:00:00Z"
UTC = 0
EASTERN = -300


def test_control_headroom_is_allowed_and_names_what_is_left():
    code, line = allow(4, 10, INSTANT, UTC)
    assert code == 0 and "ALLOWED" in line and "remaining 6" in line


def test_at_the_cap_is_refused_with_the_number_named():
    code, line = allow(10, 10, INSTANT, UTC)
    assert code == NO_MATCH and "the count is 10" in line and "nothing is sent" in line


def test_an_unconfigured_cap_is_not_unlimited():
    code, line = allow(1, None, INSTANT, UTC)
    assert code == NOT_READ and "not unlimited" in line


def test_a_count_that_cannot_be_read_is_not_zero():
    code, line = allow(None, 10, INSTANT, UTC)
    assert code == NOT_READ and "could not be read" in line
    assert code != allow(0, 10, INSTANT, UTC)[0]


def test_the_same_instant_is_two_different_days_under_two_boundaries():
    assert day_key(INSTANT, UTC) == "2026-03-01"
    assert day_key(INSTANT, EASTERN) == "2026-02-28"
    code, line = allow(10, 10, INSTANT, EASTERN)
    assert code == NO_MATCH and "2026-02-28" in line


def test_a_count_from_another_day_is_not_todays_count():
    code, line = allow(3, 10, INSTANT, UTC, counted_for="2026-02-28")
    assert code == NOT_READ and "stale count" in line


def test_a_boundary_that_is_not_stated_is_not_utc_by_default():
    code, line = allow(1, 10, INSTANT, None)
    assert code == NOT_READ and "boundary" in line
