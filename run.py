#!/usr/bin/env python3
"""Read a job's settings and state as JSON, ask each part what it would do, print the answers.

  0 CONFIRMED  every answer is a fact
  2 NO MATCH   an answer refused for a reason it can name
  3 NOT READ   an answer could not look, so nothing is claimed about what it could not see

The rule that matters here: the exit code names the weakest fact the run printed, including a fact the CLI
prints on its own authority. A report that says NOT READ and exits 0 is the defect this library exists to
prevent, moved into the process. Every answer is guarded so that a part which cannot look reports the
absence instead of crashing the run.

Nothing here contacts a queue, a database or the network.
"""
import json
import sys

from safe_jobs import cap, claim, email_once, purge, runner
from safe_jobs.config import day_boundary, limits, settings_from_env
from safe_jobs.outcomes import NOT_READ, describe, worst


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


def ask(name, call):
    try:
        code, line = call()
    except Exception as exc:
        code, line = (NOT_READ, name + ": cannot be answered (" + exc.__class__.__name__
                      + "); nothing is claimed about what it could not read")
    return name, code, line


def main(argv):
    if len(argv) < 2:
        print("usage: run.py <state-dir>  (state.json + claims.json + count.json + rows.json + sent.json)")
        return NOT_READ
    d = argv[1]
    state = load(d + "/state.json")

    facts = []
    if not state:
        facts.append(("state", NOT_READ, describe(NOT_READ, "the state file", "it could not be read")))
        state = {}

    facts.append(ask("claim", lambda: claim.claim(load(d + "/claims.json"), state.get("job", "unspecified"),
                                                  "cli", state.get("as_of"), state.get("lease_minutes"))))
    facts.append(ask("cap", lambda: cap.allow(load(d + "/count.json"), limits(), state.get("as_of"),
                                              day_boundary(), state.get("counted_for"))))
    facts.append(ask("runner", lambda: runner.plan(settings_from_env() or state.get("settings"),
                                                   state.get("last_run"), state.get("as_of"),
                                                   state.get("interval_minutes"))))
    facts.append(ask("purge", lambda: purge.plan_purge(load(d + "/rows.json"), state.get("cutoff"),
                                                       state.get("batch_limit"))))

    def email():
        key, problem = email_once.derive_key(state.get("job"), state.get("recipient"),
                                            cap.day_key(state.get("as_of"), day_boundary()))
        return email_once.send(load(d + "/sent.json"), key, problem and (NOT_READ, problem))

    facts.append(ask("email", email))

    for name, code, line in facts:
        print("[" + name + "] " + line)
    return worst([c for _, c, _ in facts])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
