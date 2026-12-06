import tomllib
from dataclasses import dataclass

ALLOWED_KEYS = {"name", "run"}


class ConfigError(ValueError):
    """The pipeline file is missing, unreadable or invalid."""


@dataclass(frozen=True)
class Step:
    name: str
    run: str  # the shell command, same word GitHub Actions uses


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
        unknown = set(raw) - ALLOWED_KEYS
        if unknown:  # catches typos like `runn = "..."` instead of silently ignoring them
            raise ConfigError(f"{where}: unknown key(s) {sorted(unknown)}")
        for key in ALLOWED_KEYS:
            value = raw.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ConfigError(f"{where}: '{key}' is required and must be a non-empty string")
        if raw["name"] in seen:
            raise ConfigError(f"{where}: duplicate step name '{raw['name']}'")
        seen.add(raw["name"])
        steps.append(Step(name=raw["name"], run=raw["run"]))
    return steps
