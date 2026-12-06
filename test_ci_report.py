from ci.config import Step
from ci.pipeline import run_pipeline
from ci.report import format_outcome, format_summary


def test_passing_step_is_one_line():
    result = run_pipeline([Step("ok", "echo hi")])
    text = format_outcome(result.outcomes[0])
    assert text.startswith("[PASS] ok (")
    assert "\n" not in text


def test_failing_step_shows_command_exit_code_and_output():
    result = run_pipeline([Step("bad", "echo boom; exit 4")])
    text = format_outcome(result.outcomes[0])
    assert text.startswith("[FAIL] bad")
    assert "$ echo boom; exit 4" in text
    assert "exit code 4" in text
    assert "| boom" in text


def test_skipped_step_has_no_timing():
    result = run_pipeline([Step("a", "exit 1"), Step("b", "true")])
    assert format_outcome(result.outcomes[1]) == "[SKIP] b"


def test_allowed_failure_is_a_warning():
    result = run_pipeline([Step("meh", "exit 1", allow_failure=True)])
    assert format_outcome(result.outcomes[0]).startswith("[WARN] meh")


def test_summary_counts_each_status():
    result = run_pipeline([
        Step("a", "true"),
        Step("b", "exit 1", allow_failure=True),
        Step("c", "exit 1"),
        Step("d", "true"),
    ])
    summary = format_summary(result)
    assert summary.startswith("Pipeline FAILED: 1 pass, 1 fail, 1 warn, 1 skip in ")


def test_summary_of_passing_pipeline():
    summary = format_summary(run_pipeline([Step("a", "true"), Step("b", "true")]))
    assert summary.startswith("Pipeline PASSED: 2 pass in ")


def test_flaky_step_shows_the_first_failure(tmp_path):
    marker = tmp_path / "m"
    step = Step("wobbly", f"[ -f {marker} ] || {{ touch {marker}; echo first try failed; exit 1; }}", retries=1)
    result = run_pipeline([step])
    text = format_outcome(result.outcomes[0])
    assert text.startswith("[FLAKY] wobbly")
    assert "passed on attempt 2 after 1 failure(s)" in text
    assert "| first try failed" in text
    assert format_summary(result).startswith("Pipeline PASSED: 1 flaky in ")
