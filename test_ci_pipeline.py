from ci.config import Step
from ci.pipeline import ALLOWED_FAILURE, FAILED, PASSED, SKIPPED, run_pipeline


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
