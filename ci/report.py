from collections import Counter

from ci.pipeline import ALLOWED_FAILURE, FAILED, FLAKY, PASSED, SKIPPED

LABELS = {
    PASSED: "PASS",
    FLAKY: "FLAKY",
    FAILED: "FAIL",
    ALLOWED_FAILURE: "WARN",
    SKIPPED: "SKIP",
}


def format_outcome(outcome):
    """One line per step, plus the step's output when it failed (that is what you need to debug)."""
    result = outcome.result
    timing = f" ({result.duration:.1f}s)" if result else ""
    text = f"[{LABELS[outcome.status]}] {outcome.step.name}{timing}"
    if outcome.status == FLAKY:
        n = len(outcome.earlier_failures)
        text += f"\n    passed on attempt {n + 1} after {n} failure(s); first failure:"
        text += _indented_output(outcome.earlier_failures[0])
    elif outcome.status in (FAILED, ALLOWED_FAILURE):
        text += f"\n    $ {outcome.step.run}\n    exit code {result.returncode}"
        text += _indented_output(result)
    return text


def _indented_output(result):
    output = result.output.rstrip()
    if not output:
        return ""
    return "\n" + "\n".join(f"    | {line}" for line in output.splitlines())


def format_summary(result):
    counts = Counter(o.status for o in result.outcomes)
    parts = [f"{counts[s]} {LABELS[s].lower()}" for s in (PASSED, FLAKY, FAILED, ALLOWED_FAILURE, SKIPPED) if counts[s]]
    total = sum(r.duration for o in result.outcomes for r in (*o.earlier_failures, o.result) if r)
    verdict = "PASSED" if result.passed else "FAILED"
    return f"Pipeline {verdict}: {', '.join(parts)} in {total:.1f}s"
