from ci.runner import run_step


def test_passing_step():
    result = run_step("ok", "echo hello")
    assert result.passed
    assert result.returncode == 0
    assert result.output.strip() == "hello"


def test_failing_step_reports_exit_code_instead_of_raising():
    result = run_step("bad", "exit 3")
    assert not result.passed
    assert result.returncode == 3


def test_stderr_is_captured_in_output():
    result = run_step("err", "echo oops >&2")
    assert "oops" in result.output


def test_unknown_command_is_a_failure():
    result = run_step("missing", "this-command-does-not-exist")
    assert not result.passed


def test_duration_is_measured():
    result = run_step("slow", "sleep 0.2")
    assert result.duration >= 0.2


def test_timeout_kills_the_step():
    result = run_step("hang", "sleep 5", timeout=0.3)
    assert not result.passed
    assert result.returncode == 124
    assert "timed out" in result.output
    assert result.duration < 3


def test_timeout_kills_child_processes_too():
    # `sleep` is a child of the shell here; killing only the shell would block for 5s
    result = run_step("hang", "sleep 5; echo never", timeout=0.3)
    assert result.duration < 3
    assert "never" not in result.output
