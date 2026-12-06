from dataclasses import dataclass

from ci.runner import StepResult, run_step

PASSED = "passed"
FAILED = "failed"
ALLOWED_FAILURE = "allowed_failure"
SKIPPED = "skipped"


@dataclass(frozen=True)
class StepOutcome:
    step: object              # the config.Step this is about
    status: str               # PASSED, FAILED, ALLOWED_FAILURE or SKIPPED
    result: StepResult | None  # None when the step was skipped (it never ran)


@dataclass(frozen=True)
class PipelineResult:
    outcomes: list

    @property
    def passed(self):
        return all(o.status != FAILED for o in self.outcomes)


def run_pipeline(steps, on_step=None):
    """Run `steps` in order. `on_step(outcome)`, if given, is called as soon as each
    step is decided, so a caller can print progress while the pipeline is still running."""
    outcomes = []
    stopped = False
    for step in steps:
        if stopped:
            outcome = StepOutcome(step, SKIPPED, None)
            outcomes.append(outcome)
            if on_step:
                on_step(outcome)
            continue
        result = run_step(step.name, step.run, step.timeout)
        if result.passed:
            status = PASSED
        elif step.allow_failure:
            status = ALLOWED_FAILURE
        else:
            status = FAILED
            stopped = True
        outcome = StepOutcome(step, status, result)
        outcomes.append(outcome)
        if on_step:
            on_step(outcome)
    return PipelineResult(outcomes)
