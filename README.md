# scheduled-jobs-safe-defaults

A small library for the jobs that run on a schedule. It does not run them — it answers the question a
scheduled job has to answer before it acts: is there a fact here, or an absence of fact?

That distinction is the whole repo. A job that returns the same result for "there was nothing to do" and
"I could not look" trains whoever reads the log to stop reading it. Every dangerous default in a scheduler
comes from collapsing those two into one value: an unset limit becomes unlimited, an unreadable count
becomes zero, an unverified backup becomes safe to delete, a claim left by a dead worker becomes a lock
that never expires.

## The rule

| code | meaning | what a caller can safely conclude |
|---|---|---|
| 0 | CONFIRMED | the job did what it was asked, or refused for a reason it can name |
| 2 | NO MATCH | it looked, and there was nothing to act on |
| 3 | NOT READ | it could not look, so nothing is claimed about what it could not see |

Every answer is a sentence that names what it looked for and what it saw, so a log written at 03:00 is still
readable in a year.

## What each part does

**`safe_jobs/claim.py`** — exactly-once claiming with the stuck-claim half included. A claim with no lease
outlives its holder: the job never runs again and nothing says why. A claim past its lease may be taken,
but the takeover names the previous holder and the claim's age. Re-claiming from the same worker is NO
ACTION, not success. Finishing a claim you do not hold is refused.

**`safe_jobs/cap.py`** — a daily cap with a stated day boundary. An unconfigured cap is not unlimited, and
an unreadable count is not zero. The same instant is one day in UTC and another in the store's zone, so the
answer names which boundary it used; a count filed against a different day is refused, not carried over.

**`safe_jobs/runner.py`** — what a job may assume. Nothing. A missing setting is NOT READ and the key is
named; a zero timeout is not unlimited; `dry_run` and `catch_up` must be stated as booleans. Catch-up after
an outage is a decision, not a behaviour: with catch-up off the gap is reported as skipped, with it on the
plan names the batch cap it runs under.

**`safe_jobs/purge.py`** — what a purge or expiry job may actually delete. No stated cutoff is not
"everything". In-flight work is held, not deleted. A backup whose restore was never exercised is held,
because "old" is not the same as "safe to remove". The plan is capped by the batch limit and whatever the cap
leaves for the next run is named.

**`safe_jobs/email_once.py`** — exactly-once sending with an idempotency key. A key that cannot be derived
cannot prove uniqueness, so the send is NOT READ. The second call reports NO ACTION and names the key and
the first result. A cap block is reported as a block, not recorded as a send.

**`safe_jobs/config.py`** — reads settings from the environment and invents none of them.

## Hard parts it handles

- Two facts that look the same in the data and mean different things (nothing-to-do vs could-not-look,
  unreadable count vs zero, unverified backup vs old backup, duplicate send vs first send).
- Idempotency, and saying what it did not do.
- Leases, so a dead worker's lock is a named stale claim rather than a permanent one.
- Timezones, by naming the boundary instead of using the server's clock.
- Self-trust: a control that cannot be evaluated cannot certify anything.

## Layout

```
safe_jobs/  outcomes.py claim.py cap.py runner.py purge.py email_once.py config.py
run.py      reads a job's state as JSON, asks each part what it would do, exits with the weakest fact
data/       synthetic sample state, the only inputs the CLI reads
tests/      pytest, fixtures inline and synthetic, no network
conftest.py puts the repo root on sys.path so a clean clone runs without an install step
```

## Run it

```
pip install -e .        # optional; the tests run without it
python3 -m pytest -q
python3 run.py data/    # prints each part's answer; the exit code names which fact fired
```

Every value that varies comes from the environment (see `.env.example`). Nothing here contacts a queue, a
database or the network.

## Test results

```
$ python3 -m pytest -q
44 passed in 0.08s
```

Run from a clean clone on 2026-12-04. Each test asserts a decision, not a format: the two facts that must
not share a code, the stale claim that is taken but named, the boundary that changes which day a count
belongs to, the control that cannot be evaluated and therefore certifies nothing.

## What it is not

It is not a scheduler. There is no cron, no queue driver, no database: the library decides whether running
is safe and says so in one line. The scheduler on the other end is whatever you already have.

MIT licensed.
