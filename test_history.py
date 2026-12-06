import sqlite3

import pytest

from history import connect, find_flaky, record_result

P, F = "passed", "failed"


@pytest.fixture
def conn(tmp_path):
    connection = connect(tmp_path / "history.db")
    yield connection
    connection.close()


def seed(conn, nodeid, outcomes):
    for i, outcome in enumerate(outcomes):
        record_result(conn, f"run{i}", nodeid, outcome, 0.01)


def test_record_result_stores_a_row(conn):
    record_result(conn, "run1", "test_a.py::test_x", P, 0.25)
    row = conn.execute(
        "SELECT run_id, nodeid, outcome, duration FROM test_runs"
    ).fetchone()
    assert row == ("run1", "test_a.py::test_x", P, 0.25)


def test_record_result_rejects_unknown_outcome(conn):
    with pytest.raises(sqlite3.IntegrityError):
        record_result(conn, "run1", "test_a.py::test_x", "skipped", 0.1)


@pytest.mark.parametrize(
    "outcomes, is_flaky",
    [
        ([P, P, P, P, P, P], False),   # always passes
        ([F, F, F, F, F, F], False),   # always fails: broken, not flaky
        ([P, P, P, F, F, F], False),   # one flip: a regression
        ([P, F, P, P, F, P], True),    # many flips
        ([P, P, P, P, F, P], True),    # one failure that recovered
        ([P, F, P, F], False),         # below min_runs=5: not enough data
    ],
)
def test_find_flaky(conn, outcomes, is_flaky):
    seed(conn, "test_x", outcomes)
    assert ("test_x" in find_flaky(conn)) == is_flaky


def test_find_flaky_ignores_runs_outside_window(conn):
    # Flaky long ago, then 20 clean runs: the window no longer sees the flakiness.
    seed(conn, "test_x", [F, P, F] + [P] * 20)
    assert find_flaky(conn, window=20) == {}


def test_find_flaky_keeps_tests_separate(conn):
    seed(conn, "test_flaky", [P, F, P, P, F, P])
    seed(conn, "test_stable", [P, P, P, P, P])
    result = find_flaky(conn)
    assert list(result) == ["test_flaky"]
    assert result["test_flaky"] == {"runs": 6, "failures": 2, "flips": 4}