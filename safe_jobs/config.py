"""Read settings from the environment. Do not invent any of them.

The point of this file is what it does not do: it has no defaults. A missing variable comes back as
missing, and the job runner refuses and names it. The first unset variable in a silent-default design turns
a batch of 200 into a batch of everything, and the log never says which night that happened.
"""
import os

FIELDS = ("job", "batch_size", "timeout_seconds", "dry_run", "catch_up")
BOOL_WORDS = ("1", "true", "yes", "on")
INT_FIELDS = ("batch_size", "timeout_seconds")


def settings_from_env(prefix="SJ_"):
    out = {}
    for key in FIELDS:
        raw = os.environ.get(prefix + key.upper())
        if raw is None or raw == "":
            continue
        if key in ("dry_run", "catch_up"):
            out[key] = raw.strip().lower() in BOOL_WORDS
        elif key in INT_FIELDS:
            try:
                out[key] = int(raw)
            except ValueError:
                out[key] = None
        else:
            out[key] = raw
    return out


def day_boundary(prefix="SJ_"):
    raw = os.environ.get(prefix + "TZ_OFFSET_MINUTES")
    if raw is None or raw == "":
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def limits(prefix="SJ_"):
    raw = os.environ.get(prefix + "DAILY_CAP")
    if raw is None or raw == "":
        return None
    try:
        return int(raw)
    except ValueError:
        return None
