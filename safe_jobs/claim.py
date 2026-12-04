"""Exactly-once claiming for a scheduled job, with the stuck-claim half that is usually left out.

The parts that are not obvious:
- A claim with no lease is a lock that outlives its holder. If the worker dies, the job never runs again
  and nothing says why. The lease is the timeout; taking a stale claim is allowed, but the answer names
  the previous holder and how old the claim was. A silent takeover is how a double-run looks like a
  normal run in the log.
- Re-claiming the same job from the same worker is NO ACTION, not success. The second call has to say
  what it did not do, or a caller cannot tell a duplicate from a real claim.
- Finishing a claim you do not hold is refused, not accepted.
"""

from datetime import datetime, timezone

from .outcomes import CONFIRMED, NO_MATCH, NOT_READ, describe


def _day(value):
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc)
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def claim(claims, job_id, worker, now, lease_minutes):
    if claims is None:
        return NOT_READ, describe(NOT_READ, "the claim row for " + str(job_id),
                                  "the claim store could not be read; nothing is claimed about this job")

    row = claims.get(job_id)
    if row is None:
        return CONFIRMED, "CLAIMED - job " + str(job_id) + " by " + str(worker)

    holder, claimed_at = row.get("by"), row.get("claimed_at")
    age_min = (_day(now) - _day(claimed_at)).total_seconds() / 60 if claimed_at else None

    if row.get("done"):
        return CONFIRMED, ("NO ACTION - job " + str(job_id) + " is already done (by " + str(holder)
                           + "); a second run would repeat the work, so nothing was done")
    if holder == worker:
        return CONFIRMED, ("NO ACTION - " + str(worker) + " already holds this claim ("
                           + str(round(age_min, 1)) + " min old); re-claiming is not a second claim")
    if age_min is None:
        return NOT_READ, describe(NOT_READ, "the claim's start time", "the row has no claimed_at")

    if age_min > lease_minutes:
        return CONFIRMED, ("STUCK CLAIM - job " + str(job_id) + " held by " + str(holder) + " for "
                           + str(round(age_min, 1)) + " min, past the " + str(lease_minutes)
                           + " min lease; taken by " + str(worker) + " — the takeover is named, never silent")
    return NO_MATCH, describe(NO_MATCH, "a free claim for " + str(job_id),
                              str(holder) + " holds it, " + str(round(age_min, 1)) + " min old, inside the lease")


def finish(claims, job_id, worker):
    if claims is None:
        return NOT_READ, describe(NOT_READ, "the claim row for " + str(job_id), "the store could not be read")
    row = claims.get(job_id)
    if row is None:
        return NO_MATCH, describe(NO_MATCH, "an open claim for " + str(job_id), "there is no claim row")
    if row.get("by") != worker:
        return NO_MATCH, describe(NO_MATCH, "a claim held by " + str(worker), "it is held by " + str(row.get("by")))
    return CONFIRMED, "RELEASED - job " + str(job_id) + " by " + str(worker)
