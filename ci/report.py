from collections import Counter

from ci.pipeline import ALLOWED_FAILURE, FAILED, PASSED, SKIPPED

LABELS = {
    PASSED: "PASS",
    FAILED: "FAIL",
    ALLOWED_FAILURE: "WARN",
    SKIPPED: "SKIP",
}


def format_outcome(outcome):
    """One line per step, plus the step's output when it failed (that is what you need to debug)."""
    result = outcome.result
    timing = f" ({result.duration:.1f}s)" if result else ""
    text = f"[{LABELS[outcome.status]}] {outcome.step.name}{timing}"
    if outcome.status in (FAILED, ALLOWED_FAILURE):
        text += f"\n    $ {outcome.step.run}\n    exit code {result.returncode}"
        output = result.output.rstrip()
        if output:
            text += "\n" + "\n".join(f"    | {line}" for line in output.splitlines())
    return text


def format_summary(result):
    counts = Counter(o.status for o in result.outcomes)
    parts = [f"{counts[s]} {LABELS[s].lower()}" for s in (PASSED, FAILED, ALLOWED_FAILURE, SKIPPED) if counts[s]]
    total = sum(o.result.duration for o in result.outcomes if o.result)
    verdict = "PASSED" if result.passed else "FAILED"
    return f"Pipeline {verdict}: {', '.join(parts)} in {total:.1f}s"
