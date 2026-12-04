from safe_jobs.config import day_boundary, limits, settings_from_env


def test_control_no_defaults_are_invented_when_the_environment_is_empty(monkeypatch):
    for key in ("SJ_JOB", "SJ_BATCH_SIZE", "SJ_TIMEOUT_SECONDS", "SJ_DRY_RUN", "SJ_CATCH_UP"):
        monkeypatch.delenv(key, raising=False)
    got = settings_from_env()
    assert got == {}  # missing stays missing; the runner is what refuses, and it names the key


def test_a_value_that_cannot_be_parsed_comes_back_as_none_not_zero(monkeypatch):
    monkeypatch.setenv("SJ_BATCH_SIZE", "all")
    got = settings_from_env()
    assert got["batch_size"] is None


def test_flags_are_read_as_flags(monkeypatch):
    monkeypatch.setenv("SJ_DRY_RUN", "false")
    monkeypatch.setenv("SJ_CATCH_UP", "true")
    got = settings_from_env()
    assert got["dry_run"] is False and got["catch_up"] is True


def test_a_boundary_that_is_not_stated_is_not_utc(monkeypatch):
    monkeypatch.delenv("SJ_TZ_OFFSET_MINUTES", raising=False)
    assert day_boundary() is None
    monkeypatch.setenv("SJ_TZ_OFFSET_MINUTES", "-300")
    assert day_boundary() == -300


def test_a_cap_that_is_not_stated_is_not_unlimited(monkeypatch):
    monkeypatch.delenv("SJ_DAILY_CAP", raising=False)
    assert limits() is None


def test_the_config_and_the_runner_agree_about_what_a_missing_value_means(monkeypatch):
    from safe_jobs.outcomes import NOT_READ
    from safe_jobs.runner import plan

    monkeypatch.setenv("SJ_JOB", "push-daily")
    monkeypatch.setenv("SJ_TIMEOUT_SECONDS", "60")
    monkeypatch.setenv("SJ_DRY_RUN", "true")
    monkeypatch.setenv("SJ_CATCH_UP", "false")
    code, line = plan(settings_from_env(), None, "2026-03-01T10:00:00Z", 60)
    assert code == NOT_READ and "missing: batch_size" in line
