# Log Analyzer

![CI](https://github.com/yonatanbraymok/pytest-log-analyzer/actions/workflows/ci.yml/badge.svg)

A small Python tool that reads a log file and counts how many `ERROR` entries belong to each failure type: `infra`, `product` or `test`.

## Log format

```
2026-12-03 10:00:01 ERROR [net] link down
<timestamp>         <level> [<component>] <message>
```

Levels: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`. Lines that don't match (for example stack trace lines) are attached to the entry before them.

## Usage

```python
from analyzer import summarize

summarize("app.log")   # {'infra': 2, 'product': 1, 'test': 1}
```

| Function | What it does |
|---|---|
| `parse_line(line)` | Parses one line into `timestamp`, `level`, `component` and `message`. Raises `ValueError` if the line is malformed or the timestamp is not a real date. |
| `classify_failure(message)` | Returns `"infra"`, `"test"` or `"product"` by keyword (case-insensitive). Infra is checked first; no match means `"product"`. |
| `iter_entries(path)` | Streams a log file entry by entry and joins multi-line entries such as stack traces. |
| `summarize(path)` | Counts `ERROR` entries per failure type. |

## Running the tests

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

pytest                  # all tests
pytest -m "not slow"    # skip slow tests
pytest -m slow          # only slow tests
```

The `slow` marker is registered in `pytest.ini`, which also enables `--strict-markers` so a mistyped marker fails the run.

## The CI engine

A small CI engine lives in `ci/`. It runs the steps listed in `ci.toml`, in order, and exits with a code that git hooks and GitHub Actions understand. The same engine runs in three places:

| Where | Triggered by | Can be skipped? |
|---|---|---|
| your terminal | `python3 -m ci` | n/a |
| git `pre-commit` hook | `git commit` | yes, `git commit --no-verify` |
| GitHub Actions | every push and pull request | no (see "Making CI mandatory") |

```bash
source .venv/bin/activate
python3 -m ci                      # run the pipeline
python3 -m ci --config other.toml  # use another pipeline file
sh scripts/install-hooks.sh        # enable the pre-commit hook (once per clone)
```

Without an activated venv, `python3 -m ci` fails with `No module named pytest`. The pre-commit hook handles this itself by putting `.venv/bin` first on `PATH`.

### `ci.toml`

```toml
[[step]]
name = "tests"                  # required, unique
run = "python3 -m pytest -q"    # required, any shell command
timeout = 120                   # seconds; the step and its child processes are killed (exit code 124)
retries = 1                     # re-run a failing step this many times
allow_failure = false           # true: a failure is a warning, not a pipeline failure
```

Unknown keys are rejected, so a typo like `runn` fails loudly instead of silently skipping a step.

### Step results

| Label | Meaning | Fails the pipeline? |
|---|---|---|
| `PASS` | exit code 0 | no |
| `FLAKY` | failed, then passed on a retry | no, but it is called out |
| `WARN` | failed with `allow_failure = true` | no |
| `FAIL` | failed (after all retries) | yes, later steps are `SKIP`ped |
| `SKIP` | not run because an earlier step failed | n/a |

Exit codes: `0` pipeline passed, `1` pipeline failed, `2` the config file is invalid.

### Flaky tests

Pytest records every result in `.test_history.db` (see `history.py`, `conftest.py`). The `flaky-report` step lists tests that keep flipping between pass and fail. On GitHub the history starts empty on every run, because each run gets a fresh machine, so the report is mainly useful locally; `retries` works everywhere.

### Making CI mandatory

A workflow that fails does not stop anyone from merging by itself. To enforce it, in the GitHub repo go to **Settings → Branches → Add branch protection rule** (or **Rules → Rulesets**) for `main`, then enable **Require a pull request before merging** and **Require status checks to pass before merging**, and select the `ci` check. After that a red pipeline blocks the merge, and `--no-verify` no longer matters.

## Files

- `analyzer.py`: the analyzer
- `test_analyzer.py`: tests (`parametrize`, `pytest.raises`, `tmp_path` fixtures, `caplog`, `slow` marker)
- `pytest.ini`: marker registration
- `history.py`, `conftest.py`, `test_history.py`: records test results in SQLite and detects flaky tests
- `ci/runner.py`: runs one step (exit code, duration, output, timeout)
- `ci/config.py`: loads and validates `ci.toml`
- `ci/pipeline.py`: runs the steps (fail-fast, `allow_failure`, retries)
- `ci/report.py`, `ci/cli.py`: the text report and the `python3 -m ci` command
- `ci/flaky.py`: the flaky-test report step
- `ci.toml`: the pipeline definition
- `hooks/pre-commit`, `scripts/install-hooks.sh`: the git hook and its installer
- `.github/workflows/ci.yml`: runs the pipeline on GitHub
- `requirements-dev.txt`: test dependencies
