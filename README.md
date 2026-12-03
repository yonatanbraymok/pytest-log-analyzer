# Log Analyzer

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
pip install pytest

pytest                  # all tests
pytest -m "not slow"    # skip slow tests
pytest -m slow          # only slow tests
```

The `slow` marker is registered in `pytest.ini`, which also enables `--strict-markers` so a mistyped marker fails the run.

## Files

- `analyzer.py`: the analyzer
- `test_analyzer.py`: tests (`parametrize`, `pytest.raises`, `tmp_path` fixtures, `caplog`, `slow` marker)
- `pytest.ini`: marker registration
