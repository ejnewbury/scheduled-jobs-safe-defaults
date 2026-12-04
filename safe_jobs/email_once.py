"""Exactly-once sending for a job that will be run again.

The parts that are not obvious:
- A key that cannot be derived cannot prove uniqueness. If any part of it is missing, the send is NOT
  READ: the job cannot claim it has not sent this before, and a duplicate email is the kind of mistake a
  customer notices.
- The second call reports NO ACTION and names the key and the first result. "Success" on a duplicate is
  how a job that sent twice looks healthy.
- A daily cap is a separate fact from a duplicate. The caller passes the cap decision; a send blocked by a
  cap is refused with the number, and it is not recorded as sent.
"""

from .outcomes import CONFIRMED, NO_MATCH, NOT_READ, describe


def derive_key(job, recipient, day):
    parts = {"job": job, "recipient": recipient, "day": day}
    missing = [k for k, v in parts.items() if not v]
    if missing:
        return None, describe(NOT_READ, "every part of the idempotency key", "missing: " + ", ".join(missing))
    return "|".join(str(parts[k]) for k in ("job", "recipient", "day")), None


def send(sent_log, key, cap_decision=None):
    if sent_log is None:
        return NOT_READ, describe(NOT_READ, "the send log", "it could not be read; uniqueness cannot be proven")
    if not key:
        return NOT_READ, describe(NOT_READ, "an idempotency key", "none was derived")
    if key in sent_log:
        return CONFIRMED, ("NO ACTION - key " + str(key) + " was already sent (" + str(sent_log[key])
                           + "); a duplicate would be a second email, so nothing was sent")
    if cap_decision and cap_decision[0] != 0:
        return cap_decision[0], "BLOCKED BEFORE SENDING - " + str(cap_decision[1])
    return CONFIRMED, "SEND - key " + str(key)
