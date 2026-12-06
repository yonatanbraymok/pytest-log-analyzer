import uuid

from history import connect, find_flaky, record_result

def pytest_addoption(parser):
    parser.addoption(
        "--history-db",
        default=".test_history.db",
        help="SQLite file where test results are recorded",
    )
    parser.addoption(
        "--no-history",
        action="store_true",
        help="do not record results for this run"
    )


class HistoryRecorder:
    def __init__(self, db_path):
        self.conn = connect(db_path)
        self.run_id = uuid.uuid4().hex

    def pytest_runtest_logreport(self, report):
        is_verdict = report.when == "call" or (report.when == "setup" and report.failed)
        if is_verdict and report.outcome in ("passed", "failed"):
            record_result(
                self.conn, self.run_id, report.nodeid, report.outcome, report.duration
            )

    def pytest_terminal_summary(self, terminalreporter):
        flaky = find_flaky(self.conn)
        if not flaky:
            return
        terminalreporter.section("flaky tests")
        for nodeid, stats in flaky.items():
            terminalreporter.write_line(
                f"{nodeid}: failed {stats['failures']}/{stats['runs']} recent runs, "
                f"{stats['flips']} flips"
            )

    def pytest_unconfigure(self, config):
        self.conn.close()


def pytest_configure(config):
    if config.getoption("--no-history"):
        return
    db_path = config.rootpath / config.getoption("--history-db")
    config.pluginmanager.register(HistoryRecorder(db_path), "history-recorder")