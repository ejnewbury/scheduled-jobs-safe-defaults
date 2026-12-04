"""What a purge or expiry job may actually delete. It returns a plan; it never deletes.

The parts that are not obvious:
- A cutoff that is not stated is not "everything". A purge with no cutoff is the job that empties the
  table on the night its environment variable was missing.
- In-flight work is not old work. A row that is claimed but not finished is held; deleting it deletes the
  work someone is doing, and the log will not show that it happened.
- An unverified backup is not an expired backup. "Old" is not the same as "safe to remove": a backup whose
  restore has never been exercised is held and named, because the whole value of a backup is that it can be
  read back.
- The plan is capped by the batch limit, and what the cap leaves for the next run is named. A count that
  says "12,000 rows" without saying what was not done is not a report.
"""

from datetime import datetime, timezone

from .outcomes import CONFIRMED, NO_MATCH, NOT_READ, describe


def _day(value):
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc)
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def plan_purge(rows, cutoff, limit):
    if rows is None:
        return NOT_READ, describe(NOT_READ, "the candidate rows", "the table could not be read")
    if not cutoff:
        return NOT_READ, describe(NOT_READ, "a stated cutoff", "none was given; no cutoff is not 'everything'")
    if not isinstance(limit, int) or limit <= 0:
        return NO_MATCH, describe(NO_MATCH, "a positive batch limit", "the value is " + repr(limit))

    cutoff_day = _day(cutoff)
    delete, held = [], []
    for r in rows:
        row_id = str(r.get("id"))
        if r.get("state") == "claimed" and not r.get("done"):
            held.append("HELD " + row_id + ": in flight (claimed, not finished)")
            continue
        if not r.get("verified"):
            held.append("HELD " + row_id + ": never verified, so 'old' is not 'safe to remove'")
            continue
        if _day(r.get("at")) > cutoff_day:
            continue
        delete.append(row_id)

    capped = delete[:limit]
    rest = delete[limit:]
    lines = ["PLAN " + str(len(capped)) + " to remove: " + (", ".join(capped) if capped else "none")]
    if held:
        lines.append("REFUSED " + str(len(held)))
        lines.extend(held)
    if rest:
        lines.append("LEFT FOR THE NEXT RUN " + str(len(rest)) + ": " + ", ".join(rest))
    return CONFIRMED, "\n".join(lines)
