import logging

import pytest

from analyzer import parse_line, classify_failure, summarize, iter_entries

@pytest.mark.parametrize(
    "line, expected",
    [
        (
            "2026-12-03 10:00:01 ERROR [net] link down",
            {"timestamp": "2026-12-03 10:00:01", "level": "ERROR",
             "component": "net", "message": "link down"},
        ),
        (
            "2026-12-03 10:00:02 INFO [db] connection established",
            {"timestamp": "2026-12-03 10:00:02", "level": "INFO",
             "component": "db", "message": "connection established"},
        ),
        (
            "2026-12-03 10:00:03 WARNING [auth] retry 3/5",
            {"timestamp": "2026-12-03 10:00:03", "level": "WARNING",
             "component": "auth", "message": "retry 3/5"},
        ),
        (
            "2026-12-03 10:00:04 ERROR [api] bad [bracket] in message\n",
            {"timestamp": "2026-12-03 10:00:04", "level": "ERROR",
             "component": "api", "message": "bad [bracket] in message"},
        ),
        (
            "2028-02-29 10:00:00 INFO [db] leap day",
            {"timestamp": "2028-02-29 10:00:00", "level": "INFO",
             "component": "db", "message": "leap day"},
        ),
    ],
)
def test_parse_line_valid(line, expected):
    assert parse_line(line) == expected


@pytest.mark.parametrize(
    "bad_line",
    [
        "",
        "garbage",
        "2026-12-03 10:00:01 BANANA [net] link down",   # unknown level
        "2026-12-03 10:00:01 ERROR net link down",      # no brackets
        "2026-12-03 10:00:01 ERROR [net]",              # no message
        "12-03-2026 10:00:01 ERROR [net] link down",    # wrong date format
        "2026-13-45 99:99:99 ERROR [net] link down",    # month 13, hour 99
        "2026-02-30 10:00:00 ERROR [net] link down",    # Feb 30 never exists
        "2026-02-29 10:00:00 ERROR [net] link down",    # 2026 isn't a leap year
        "2026-12-03 24:00:00 ERROR [net] link down",    # hour 24 doesn't exist
        "2026-12-03 10:00:60 ERROR [net] link down",    # second 60 doesn't exist
    ],
)
def test_parse_line_invalid(bad_line):
    with pytest.raises(ValueError):
        parse_line(bad_line)


@pytest.mark.parametrize(
    "message, expected",
    [
        ("connection timeout after 30s", "infra"),
        ("Connection refused by 10.0.0.5", "infra"),      # case-insensitive
        ("link down", "infra"),
        ("assert 1 == 2", "test"),
        ("AssertionError: values differ", "test"),        # case-insensitive
        ("assert failed due to timeout", "infra"),        # priority: infra wins
        ("null pointer in checkout flow", "product"),     # default
    ],
)
def test_classify_failure(message, expected):
    assert classify_failure(message) == expected


@pytest.fixture
def sample_log(tmp_path):
    log_file = tmp_path / "sample.log"
    log_file.write_text(
        "2026-12-03 10:00:01 ERROR [net] link down\n"
        "2026-12-03 10:00:02 INFO [db] connected\n"
        "\n"
        "2026-12-03 10:00:03 ERROR [ci] assert 1 == 2\n"
        "this line is garbage\n"
        "2026-12-03 10:00:04 ERROR [shop] null pointer in checkout\n"
        "2026-12-03 10:00:05 ERROR [net] connection refused\n",
        encoding="utf-8",
    )
    return log_file


def test_summarize_counts_errors_by_type(sample_log):
    assert summarize(sample_log) == {"infra": 2, "product": 1, "test": 1}

@pytest.mark.slow
def test_summarize_large_file(tmp_path):
    big_log = tmp_path / "big.log"
    line = "2026-12-03 10:00:01 ERROR [net] connection timeout\n"
    big_log.write_text(line * 200_000, encoding="utf-8")

    assert summarize(big_log) == {"infra": 200_000, "product": 0, "test": 0}


def test_summarize_empty_file(tmp_path):
    empty = tmp_path / "empty.log"
    empty.write_text("")
    assert summarize(empty) == {"infra": 0, "product": 0, "test": 0}


@pytest.fixture
def trace_log(tmp_path):
    log_file = tmp_path / "trace.log"
    log_file.write_text(
        "2026-12-03 10:00:01 ERROR [api] request failed\n"
        "Traceback (most recent call last):\n"
        '  File "client.py", line 42, in fetch\n'
        "TimeoutError: connection timeout\n"
        "2026-12-03 10:00:02 INFO [api] retrying\n"
        "2026-12-03 10:00:03 ERROR [ci] test run failed\n"
        "  assert 1 == 2\n",
        encoding="utf-8",
    )
    return log_file


def test_iter_entries_groups_continuation_lines(trace_log):
    entries = list(iter_entries(trace_log))

    assert len(entries) == 3
    assert entries[0]["message"] == (
        "request failed\n"
        "Traceback (most recent call last):\n"
        '  File "client.py", line 42, in fetch\n'
        "TimeoutError: connection timeout"
    )
    assert entries[1]["message"] == "retrying"
    assert entries[2]["message"] == "test run failed\n  assert 1 == 2"


def test_summerize_classifies_using_full_trace(trace_log):
    assert summarize(trace_log) == {"infra": 1, "product": 0, "test": 1}


def test_iter_entries_warns_on_orphan_line(tmp_path, caplog):
    log_file = tmp_path / "orphan.log"
    log_file.write_text(
        "garbage before any entry\n"
        "2026-12-03 10:00:01 ERROR [net] link down\n",
        encoding="utf-8",
    )

    with caplog.at_level(logging.WARNING):
        entries = list(iter_entries(log_file))

    assert len(entries) == 1
    assert "Skipping malformed line 1" in caplog.text