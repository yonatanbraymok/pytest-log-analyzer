import subprocess
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class StepResult:
    name: str
    command: str
    returncode: int
    duration: float  # seconds
    output: str      # stdout and stderr, interleaved in the order they were written

    @property
    def passed(self):
        # The only contract between a CI engine and a tool: exit code 0 = success.
        return self.returncode == 0


def run_step(name, command):
    """Run `command` in a shell and return a StepResult. Never raises on failure."""
    start = time.monotonic()
    proc = subprocess.run(
        command,
        shell=True,                # the command is a string from our own config, like `run:` in GitHub Actions
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,  # merge stderr into stdout so the log reads like a terminal
        text=True,
        errors="replace",
    )
    return StepResult(
        name=name,
        command=command,
        returncode=proc.returncode,
        duration=time.monotonic() - start,
        output=proc.stdout,
    )
