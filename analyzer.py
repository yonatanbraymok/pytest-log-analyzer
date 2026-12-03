import logging
import re

from datetime import datetime

logger = logging.getLogger(__name__)

LINE_RE = re.compile(
    r"(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) "
    r"(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL) "
    r"\[(?P<component>[^\]]+)\] "
    r"(?P<message>.+)"
)

def parse_line(line):
    match = LINE_RE.fullmatch(line.strip())
    if match is None:
        raise ValueError(f"Invalid log line: {line!r}")
    
    entry = match.groupdict()
    try:
        datetime.strptime(entry["timestamp"], "%Y-%m-%d %H:%M:%S")
    except ValueError as exc:
        raise ValueError(f"Invalid timestamp in log line: {line!r}") from exc
    return entry


INFRA_KEYWORDS = (
    "timeout",
    "timed out",
    "connection refused",
    "connection reset",
    "unreachable",
    "link down",
    "no space left",
)
TEST_KEYWORDS = ("assert", )

def classify_failure(message):
    text = message.lower()
    if any(keyword in text for keyword in INFRA_KEYWORDS):
        return "infra"
    if any(keyword in text for keyword in TEST_KEYWORDS):
        return "test"
    return "product"


def iter_entries(path):
    """Yield complete log entries; continuation lines are joined to their entry."""
    current = None

    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            if not line.strip():
                continue

            try:
                entry = parse_line(line)
            except ValueError:
                if current is None:
                    logger.warning("Skipping malformed line %d: %r", lineno, line)
                else:
                    current["message"] += "\n" + line.rstrip()
                continue

            if current is not None:
                yield current
            current = entry

    if current is not None:
        yield current


def summarize(path):
    # Always return all three kets, even when a count is 0.
    counts = {"infra": 0, "product": 0, "test": 0}
    
    for entry in iter_entries(path):
        # Only ERROR entries are failures. INFO/WARNING etc. are ignored.
        if entry["level"] == "ERROR":
            counts[classify_failure(entry["message"])] += 1

    return counts