"""A daily cap that says which day it is using.

The parts that are not obvious:
- A cap that is not configured is not "unlimited". An unconfigured limit must be reported as NOT READ;
  otherwise the first missing environment variable turns a cap into no cap, and the job sends everything.
- A count that cannot be read is not zero. A job that cannot count is not a job that counted nothing:
  it must refuse to act, not act on the assumption.
- A day is a boundary, not a clock. The same instant is one day in UTC and another in the store's zone.
  The answer names the boundary it used, so a count read under a different boundary cannot be trusted as
  today's count — and a count from another day is refused, not carried over.
"""

from datetime import datetime, timedelta, timezone

from .outcomes import CONFIRMED, NO_MATCH, NOT_READ, describe


def _day(value):
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc)
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def day_key(as_of, tz_offset_minutes):
    """The boundary the cap is being judged against. Naming it is the whole point."""
    if tz_offset_minutes is None:
        return None
    return _day(as_of).astimezone(timezone(timedelta(minutes=tz_offset_minutes))).date().isoformat()


def allow(count_today, cap, as_of, tz_offset_minutes, counted_for=None):
    if cap is None:
        return NOT_READ, describe(NOT_READ, "a configured daily cap", "none was given; that is not unlimited")
    if tz_offset_minutes is None:
        return NOT_READ, describe(NOT_READ, "the day boundary to judge against", "none was stated")
    if count_today is None:
        return NOT_READ, describe(NOT_READ, "today's count", "the count could not be read; nothing is claimed")
    if counted_for is not None and counted_for != day_key(as_of, tz_offset_minutes):
        return NOT_READ, describe(NOT_READ, "a count for " + day_key(as_of, tz_offset_minutes),
                                  "the count is for " + str(counted_for) + "; a stale count is not today's count")

    used = day_key(as_of, tz_offset_minutes)
    if count_today >= cap:
        return NO_MATCH, describe(NO_MATCH, "headroom under a daily cap of " + str(cap)
                                  + " for day " + used, "the count is " + str(count_today)
                                  + "; nothing is sent")
    return CONFIRMED, ("ALLOWED - day " + used + " (boundary: " + str(tz_offset_minutes)
                       + " min from UTC), count " + str(count_today) + " of " + str(cap)
                       + ", remaining " + str(cap - count_today))
