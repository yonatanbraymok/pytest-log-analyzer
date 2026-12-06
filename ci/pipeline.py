"""Part 3: run all the steps and decide the overall verdict.

Rules, the same ones every CI system has:
  * steps run in order
  * the first failing step stops the pipeline (fail-fast); later steps are "skipped"
  * a step with allow_failure = true may fail without stopping or failing the pipeline
"""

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


def run_pipeline(steps):
    outcomes = []
    stopped = False
    for step in steps:
        if stopped:
            outcomes.append(StepOutcome(step, SKIPPED, None))
            continue
        result = run_step(step.name, step.run, step.timeout)
        if result.passed:
            status = PASSED
        elif step.allow_failure:
            status = ALLOWED_FAILURE
        else:
            status = FAILED
            stopped = True
        outcomes.append(StepOutcome(step, status, result))
    return PipelineResult(outcomes)
