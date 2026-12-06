from ci.flaky import main
from history import connect, record_result


def record(db, nodeid, outcomes):
    conn = connect(db)
    for i, outcome in enumerate(outcomes):
        record_result(conn, f"run{i}", nodeid, outcome, 0.01)
    conn.close()


def test_no_database_is_not_an_error(tmp_path, capsys):
    db = tmp_path / "none.db"
    assert main(["--db", str(db)]) == 0
    assert "no test history" in capsys.readouterr().out
    assert not db.exists()  # the report must not create the file as a side effect


def test_stable_tests_exit_0(tmp_path, capsys):
    db = tmp_path / "h.db"
    record(db, "test_a.py::test_ok", ["passed"] * 6)
    assert main(["--db", str(db)]) == 0
    assert "no flaky tests" in capsys.readouterr().out


def test_flaky_test_is_listed_and_exit_1(tmp_path, capsys):
    db = tmp_path / "h.db"
    record(db, "test_a.py::test_wobbly", ["passed", "failed", "passed", "failed", "passed", "passed"])
    assert main(["--db", str(db)]) == 1
    assert "test_a.py::test_wobbly" in capsys.readouterr().out


def test_runs_as_a_module_the_way_the_pipeline_runs_it(tmp_path):
    # Calling main() directly (above) would not notice a missing `if __name__ == "__main__"`.
    import subprocess, sys
    db = tmp_path / "h.db"
    record(db, "test_a.py::test_wobbly", ["passed", "failed", "passed", "failed", "passed", "passed"])
    proc = subprocess.run([sys.executable, "-m", "ci.flaky", "--db", str(db)], capture_output=True, text=True)
    assert proc.returncode == 1
    assert "test_wobbly" in proc.stdout
