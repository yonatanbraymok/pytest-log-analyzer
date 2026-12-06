import os
import signal
import subprocess
import time
from dataclasses import dataclass


TIMEOUT_RETURNCODE = 124  # the same code the `timeout` shell command uses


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


def run_step(name, command, timeout=None):
    """Run `command` in a shell and return a StepResult. Never raises on failure.

    If `timeout` (seconds) passes, the whole process tree is killed and the
    result has returncode 124. A CI step that hangs must not hang the pipeline.
    """
    start = time.monotonic()
    proc = subprocess.Popen(
        command,
        shell=True,                # the command is a string from our own config, like `run:` in GitHub Actions
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,  # merge stderr into stdout so the log reads like a terminal
        text=True,
        errors="replace",
        start_new_session=True,    # own process group, so we can kill the shell AND its children
    )
    try:
        output, _ = proc.communicate(timeout=timeout)
        returncode = proc.returncode
    except subprocess.TimeoutExpired:
        # Killing only the shell is not enough: a child (e.g. `sleep`) would keep the
        # output pipe open and communicate() would block until it exits. Kill the group.
        os.killpg(proc.pid, signal.SIGKILL)
        output, _ = proc.communicate()
        output += f"\n[timed out after {timeout}s]\n"
        returncode = TIMEOUT_RETURNCODE
    return StepResult(
        name=name,
        command=command,
        returncode=returncode,
        duration=time.monotonic() - start,
        output=output,
    )
