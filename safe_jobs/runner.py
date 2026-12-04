"""What a scheduled job is allowed to assume. It is not allowed to assume much.

The parts that are not obvious:
- A missing setting is NOT READ, not a default. `batch_size` unset is not "1" and not "all"; the job must
  refuse and name the key. Silent defaults are how a job that was meant to send 200 items sent 20,000 on
  the night a variable was not set.
- A zero timeout is not unlimited. It is a value that means something different in every runtime, so it
  is refused and the value is named.
- Catch-up after an outage is a decision, not a behaviour. When catch-up is off, the gap must be reported
  as skipped; when it is on, the plan must say it is capped by the batch size. A job that catches up
  quietly is the same job that floods a queue on the first morning after downtime.
- This module never runs anything. It returns the plan and refuses when running is not safe.
"""

from datetime import datetime, timezone

from .outcomes import CONFIRMED, NO_MATCH, NOT_READ, describe

REQUIRED = ("job", "batch_size", "timeout_seconds", "dry_run", "catch_up")


def _day(value):
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc)
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def plan(settings, last_run, as_of, interval_minutes):
    if settings is None:
        return NOT_READ, describe(NOT_READ, "a settings object", "it could not be read")

    missing = [k for k in REQUIRED if settings.get(k) is None or settings.get(k) == ""]
    if missing:
        return NOT_READ, describe(NOT_READ, "every required setting", "missing: " + ", ".join(missing)
                                  + "; a missing setting is not a default")

    batch = settings["batch_size"]
    timeout = settings["timeout_seconds"]
    if not isinstance(batch, int) or batch <= 0:
        return NO_MATCH, describe(NO_MATCH, "a positive batch size", "the value is " + repr(batch))
    if not isinstance(timeout, int) or timeout <= 0:
        return NO_MATCH, describe(NO_MATCH, "a bounded positive timeout", "the value is " + repr(timeout)
                                  + "; zero is not unlimited")
    if not isinstance(settings["dry_run"], bool) or not isinstance(settings["catch_up"], bool):
        return NO_MATCH, describe(NO_MATCH, "dry_run and catch_up to be stated as booleans",
                                  "got " + repr(settings["dry_run"]) + " and " + repr(settings["catch_up"]))

    gap_min = None
    if last_run:
        gap_min = (_day(as_of) - _day(last_run)).total_seconds() / 60

    lines = []
    if settings["catch_up"]:
        lines.append("CATCH-UP ON - " + str(settings["job"]) + " will run its pending work, capped at "
                     + str(batch) + " per run")
    else:
        if gap_min is not None and gap_min > interval_minutes:
            lines.append("SKIPPED CATCH-UP - " + str(settings["job"]) + " is " + str(round(gap_min, 1))
                         + " min past its " + str(interval_minutes) + " min interval; catch_up is off, so it "
                         + "is reported, not run")
        else:
            lines.append("NORMAL RUN - " + str(settings["job"]) + ", batch " + str(batch)
                         + ", timeout " + str(timeout) + "s")
    if settings["dry_run"]:
        lines.append("DRY RUN - nothing will be written")
    return CONFIRMED, "; ".join(lines)
