from safe_jobs.email_once import derive_key, send
from safe_jobs.outcomes import NO_MATCH, NOT_READ

KEY = "push-daily|someone@example.com|2026-03-01"


def test_control_a_new_key_sends():
    code, line = send({}, KEY)
    assert code == 0 and line.startswith("SEND") and KEY in line


def test_a_second_call_names_the_key_and_the_first_result():
    log = {KEY: "2026-03-01T09:00:00Z"}
    code, line = send(log, KEY)
    assert code == 0 and "NO ACTION" in line and "already sent" in line and "2026-03-01T09:00:00Z" in line
    assert "SEND -" not in line


def test_a_key_that_cannot_be_derived_cannot_prove_uniqueness():
    key, problem = derive_key("push-daily", "", "2026-03-01")
    assert key is None and problem is not None and "missing: recipient" in problem
    assert problem.startswith("NOT READ")  # the answer is the fact name, not the number


def test_a_cap_block_is_reported_and_not_recorded_as_a_send():
    code, line = send({}, KEY, (NO_MATCH, "the count is 10; nothing is sent"))
    assert code == NO_MATCH and "BLOCKED BEFORE SENDING" in line and "the count is 10" in line


def test_control_a_cap_that_allows_the_send():
    code, line = send({}, KEY, (0, "headroom"))
    assert code == 0 and line.startswith("SEND")


def test_an_unreadable_log_is_not_read_not_empty():
    code, line = send(None, KEY)
    assert code == NOT_READ and "uniqueness cannot be proven" in line
    assert code != send({}, KEY)[0]
