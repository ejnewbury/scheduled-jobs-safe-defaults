from safe_jobs.claim import claim, finish
from safe_jobs.outcomes import NO_MATCH, NOT_READ

LEASE = 30
NOW = "2026-03-01T10:00:00Z"


def test_the_first_claim_is_taken_and_says_so():
    code, line = claim({}, "job-a", "w1", NOW, LEASE)
    assert code == 0 and "CLAIMED" in line and "job-a" in line


def test_control_the_same_worker_asking_twice_is_not_a_second_claim():
    store = {"job-a": {"by": "w1", "claimed_at": NOW}}
    code, line = claim(store, "job-a", "w1", NOW, LEASE)
    assert code == 0 and "NO ACTION" in line and "already holds" in line
    assert "CLAIMED" not in line


def test_a_live_claim_inside_the_lease_is_refused_and_names_the_holder():
    store = {"job-a": {"by": "w2", "claimed_at": "2026-03-01T09:50:00Z"}}
    code, line = claim(store, "job-a", "w1", NOW, LEASE)
    assert code == NO_MATCH and "w2" in line and "10.0 min" in line


def test_a_claim_past_the_lease_is_taken_but_the_takeover_is_named():
    store = {"job-a": {"by": "w2", "claimed_at": "2026-03-01T09:15:00Z"}}
    code, line = claim(store, "job-a", "w1", NOW, LEASE)
    assert code == 0 and "STUCK CLAIM" in line and "w2" in line and "45.0 min" in line
    assert "never silent" in line


def test_control_finishing_a_claim_you_do_not_hold_is_refused():
    store = {"job-a": {"by": "w2", "claimed_at": NOW}}
    code, line = finish(store, "job-a", "w1")
    assert code == NO_MATCH and "held by w2" in line


def test_control_finishing_your_own_claim():
    store = {"job-a": {"by": "w1", "claimed_at": NOW}}
    code, line = finish(store, "job-a", "w1")
    assert code == 0 and "RELEASED" in line


def test_already_done_is_no_action_not_a_second_run():
    store = {"job-a": {"by": "w2", "claimed_at": NOW, "done": True}}
    code, line = claim(store, "job-a", "w1", NOW, LEASE)
    assert code == 0 and "NO ACTION" in line and "already done" in line


def test_an_unreadable_store_is_not_read_not_empty():
    code, line = claim(None, "job-a", "w1", NOW, LEASE)
    assert code == NOT_READ and "nothing is claimed" in line
    assert code != claim({}, "job-a", "w1", NOW, LEASE)[0]


def test_a_claim_with_no_start_time_cannot_be_judged():
    code, line = claim({"job-a": {"by": "w2"}}, "job-a", "w1", NOW, LEASE)
    assert code == NOT_READ and "no claimed_at" in line
