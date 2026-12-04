#!/usr/bin/env python3
"""Read a job's settings and state as JSON, ask each module what it would do, print the answers.

  0 CONFIRMED  every answer is a fact
  2 NO MATCH   an answer refused for a reason it can name
  3 NOT READ   an answer could not look, so nothing is claimed about what it could not see

Nothing here contacts a queue, a database or the network. The library never performs the work; it decides
whether performing it is safe and says so in one line that a log can be read years later.
"""
import json
import sys

from safe_jobs import claim, cap, email_once, purge, runner
from safe_jobs.config import day_boundary, limits, settings_from_env
from safe_jobs.outcomes import NOT_READ, worst


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


def main(argv):
    if len(argv) < 2:
        print("usage: run.py <state-dir>  (state.json + claims.json + count.json + rows.json)")
        return NOT_READ
    d = argv[1]
    state = load(d + "/state.json") or {}
    if not state:
        print("[settings] NOT READ - nothing to read; the environment is what normally supplies these")

    answers = []
    answers.append(claim.claim(load(d + "/claims.json"), state.get("job", "unspecified"),
                               "cli", state.get("as_of"), state.get("lease_minutes")))
    answers.append(cap.allow(load(d + "/count.json"), limits(), state.get("as_of"), day_boundary(),
                             state.get("counted_for")))
    answers.append(runner.plan(settings_from_env() or state.get("settings"), state.get("last_run"),
                               state.get("as_of"), state.get("interval_minutes")))
    answers.append(purge.plan_purge(load(d + "/rows.json"), state.get("cutoff"), state.get("batch_limit")))
    key, problem = email_once.derive_key(state.get("job"), state.get("recipient"),
                                         cap.day_key(state.get("as_of"), day_boundary()))
    answers.append(email_once.send(load(d + "/sent.json"), key, problem and (NOT_READ, problem)))

    for name, (code, line) in zip(("claim", "cap", "runner", "purge", "email"), answers):
        print("[" + name + "] " + line)
    return worst([c for c, _ in answers])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
