import sqlite3
from datetime import datetime, timezone
from itertools import groupby

SCHEMA = """
CREATE TABLE IF NOT EXISTS test_runs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id      TEXT NOT NULL,
    nodeid      TEXT NOT NULL,
    outcome     TEXT NOT NULL CHECK (outcome IN ('passed', 'failed')),
    duration    REAL NOT NULL,
    recorded_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_test_runs_nodeid ON test_runs (nodeid, id);
"""


def connect(db_path):
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    return conn


def record_result(conn, run_id, nodeid, outcome, duration):
    conn.execute(
        "INSERT INTO test_runs (run_id, nodeid, outcome, duration, recorded_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (run_id, nodeid, outcome, duration, datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()


def find_flaky(conn, window=20, min_runs=5, min_flips=2):
    # For each test, take only its newest `window` rows, then return them oldest-first.
    rows = conn.execute(
        """
        SELECT nodeid, outcome FROM (
            SELECT nodeid, outcome, id,
                   ROW_NUMBER() OVER (PARTITION BY nodeid ORDER BY id DESC) AS rn
            FROM test_runs
        )
        WHERE rn <= ?
        ORDER BY nodeid, id
        """,
        (window,),
    ).fetchall()

    flaky = {}
    for nodeid, group in groupby(rows, key=lambda row: row[0]):
        outcomes = [outcome for _, outcome in group]
        if len(outcomes) < min_runs:
            continue
        flips = sum(a != b for a, b in zip(outcomes, outcomes[1:]))
        if flips >= min_flips:
            flaky[nodeid] = {
                "runs": len(outcomes),
                "failures": outcomes.count("failed"),
                "flips": flips,
            }
    return flaky