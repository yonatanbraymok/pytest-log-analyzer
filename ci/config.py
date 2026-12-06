import tomllib
from dataclasses import dataclass

REQUIRED_KEYS = {"name", "run"}
OPTIONAL_KEYS = {"allow_failure", "timeout", "retries"}


class ConfigError(ValueError):
    """The pipeline file is missing, unreadable or invalid."""


@dataclass(frozen=True)
class Step:
    name: str
    run: str  # the shell command, same word GitHub Actions uses
    allow_failure: bool = False  # a failure is reported but does not fail the pipeline
    timeout: float | None = None  # seconds; None means no limit
    retries: int = 0  # extra attempts after a failure; passing on a retry marks the step FLAKY


def load_pipeline(path):
    """Read a TOML file and return an ordered list of Steps. Raises ConfigError."""
    try:
        with open(path, "rb") as f:  # tomllib requires binary mode
            data = tomllib.load(f)
    except FileNotFoundError:
        raise ConfigError(f"pipeline file not found: {path}") from None
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{path} is not valid TOML: {e}") from None

    raw_steps = data.get("step")
    if not isinstance(raw_steps, list) or not raw_steps:
        raise ConfigError(f"{path} must define at least one [[step]]")

    steps, seen = [], set()
    for i, raw in enumerate(raw_steps, start=1):
        where = f"step #{i}"
        unknown = set(raw) - REQUIRED_KEYS - OPTIONAL_KEYS
        if unknown:  # catches typos like `runn = "..."` instead of silently ignoring them
            raise ConfigError(f"{where}: unknown key(s) {sorted(unknown)}")
        for key in sorted(REQUIRED_KEYS):
            value = raw.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ConfigError(f"{where}: '{key}' is required and must be a non-empty string")
        allow_failure = raw.get("allow_failure", False)
        if not isinstance(allow_failure, bool):
            raise ConfigError(f"{where}: 'allow_failure' must be true or false")
        timeout = raw.get("timeout")
        if timeout is not None and (
            isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0
        ):
            raise ConfigError(f"{where}: 'timeout' must be a positive number of seconds")
        retries = raw.get("retries", 0)
        if isinstance(retries, bool) or not isinstance(retries, int) or retries < 0:
            raise ConfigError(f"{where}: 'retries' must be a whole number, 0 or more")
        if raw["name"] in seen:
            raise ConfigError(f"{where}: duplicate step name '{raw['name']}'")
        seen.add(raw["name"])
        steps.append(Step(raw["name"], raw["run"], allow_failure, timeout, retries))
    return steps
