import argparse
import os

from history import connect, find_flaky


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ci.flaky", description="List tests that keep flipping between pass and fail.")
    parser.add_argument("--db", default=".test_history.db", help="SQLite file written by the pytest history plugin")
    args = parser.parse_args(argv)

    if not os.path.exists(args.db):  # connect() would create an empty database, so check first
        print("no test history yet")
        return 0

    conn = connect(args.db)
    try:
        flaky = find_flaky(conn)
    finally:
        conn.close()

    if not flaky:
        print("no flaky tests detected")
        return 0
    for nodeid, stats in flaky.items():
        print(f"{nodeid}: failed {stats['failures']}/{stats['runs']} recent runs, {stats['flips']} flips")
    return 1  # non-zero on purpose: with allow_failure the pipeline shows this as a warning


if __name__ == "__main__":
    raise SystemExit(main())
