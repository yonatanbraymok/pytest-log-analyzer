from ci.config import Step
from ci.pipeline import ALLOWED_FAILURE, FAILED, FLAKY, PASSED, SKIPPED, run_pipeline


def statuses(result):
    return [o.status for o in result.outcomes]


def test_all_steps_pass():
    result = run_pipeline([Step("a", "true"), Step("b", "true")])
    assert result.passed
    assert statuses(result) == [PASSED, PASSED]


def test_fail_fast_skips_later_steps():
    result = run_pipeline([Step("a", "true"), Step("b", "exit 1"), Step("c", "true")])
    assert not result.passed
    assert statuses(result) == [PASSED, FAILED, SKIPPED]


def test_skipped_step_never_ran():
    result = run_pipeline([Step("a", "exit 1"), Step("b", "true")])
    assert result.outcomes[1].result is None


def test_allowed_failure_does_not_stop_or_fail_the_pipeline():
    result = run_pipeline([Step("a", "exit 1", allow_failure=True), Step("b", "true")])
    assert result.passed
    assert statuses(result) == [ALLOWED_FAILURE, PASSED]


def test_timeout_fails_the_step_quickly():
    result = run_pipeline([Step("hang", "sleep 5", timeout=0.3), Step("after", "true")])
    assert not result.passed
    assert statuses(result) == [FAILED, SKIPPED]
    assert result.outcomes[0].result.duration < 3


def test_retry_that_passes_is_flaky_but_the_pipeline_passes(tmp_path):
    marker = tmp_path / "marker"
    # first run: creates the marker and fails; second run: marker exists, passes
    step = Step("wobbly", f"[ -f {marker} ] || {{ touch {marker}; echo first try failed; exit 1; }}", retries=1)
    result = run_pipeline([step])
    assert result.passed
    outcome = result.outcomes[0]
    assert outcome.status == FLAKY
    assert len(outcome.earlier_failures) == 1
    assert "first try failed" in outcome.earlier_failures[0].output


def test_retries_are_used_up_then_the_step_fails():
    result = run_pipeline([Step("broken", "exit 1", retries=2)])
    assert not result.passed
    assert result.outcomes[0].status == FAILED
    assert len(result.outcomes[0].earlier_failures) == 2  # 3 attempts in total


def test_step_that_passes_first_time_is_not_retried():
    outcome = run_pipeline([Step("fine", "true", retries=3)]).outcomes[0]
    assert outcome.status == PASSED
    assert outcome.earlier_failures == ()
