"""
Activity 5 - Log processor (MAP-side parsing / ETL step)
========================================================

Parses the raw Apache Combined Log Format file into a normalised CSV that the
analytics stage consumes (the classic "parse the log tier output" ETL step):

    data/web_access_logs.log   ->   data/parsed_logs.csv

Normalisation: ISO-8601 UTC timestamps, integer bytes/status, derived fields
(hour bucket, error flag, asset class, bot flag, user-agent family).

    python3 log_processor.py
    python3 log_processor.py --input data/web_access_logs.log --output data/parsed_logs.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ACTIVITY_DIR = Path(__file__).resolve().parent
DATA_DIR = ACTIVITY_DIR / "data"
RESULTS_DIR = ACTIVITY_DIR / "results"
DEFAULT_INPUT = DATA_DIR / "web_access_logs.log"
DEFAULT_OUTPUT = DATA_DIR / "parsed_logs.csv"

LOG_PATTERN = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<timestamp>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<path>\S+) (?P<protocol>[^"]+)" '
    r'(?P<status>\d{3}) (?P<bytes>\d+|-) '
    r'"(?P<referer>[^"]*)" "(?P<user_agent>[^"]*)"'
)

MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}

BOT_TOKENS = ("bot", "crawler", "spider", "curl", "python-requests", "wget", "slurp")
UA_FAMILIES = [
    ("Googlebot", "Googlebot"), ("bingbot", "Bingbot"), ("curl/", "curl"),
    ("python-requests", "python-requests"), ("Firefox", "Firefox"),
    ("Chrome", "Chrome"), ("Safari", "Safari"),
]

CSV_FIELDS = [
    "ip", "timestamp_iso", "hour", "method", "path", "query", "extension",
    "protocol", "status", "status_class", "bytes", "is_error", "is_api",
    "asset_class", "referer", "user_agent", "ua_family", "is_bot",
]


def ua_family(user_agent: str) -> str:
    for token, family in UA_FAMILIES:
        if token.lower() in user_agent.lower():
            return family
    return "Other"


def asset_class(path: str) -> str:
    if path.startswith("/static/") or path.endswith((".js", ".css", ".png", ".jpg", ".ico")):
        return "static"
    if path.startswith("/api/"):
        return "api"
    if path.startswith("/blog"):
        return "content"
    return "page"


def parse_line(line: str) -> dict | None:
    """Parse one Combined Log Format line into a normalised dict (None if bad)."""
    m = LOG_PATTERN.match(line.strip())
    if not m:
        return None
    data = m.groupdict()

    # 01/Sep/2026:07:30:11 +0000 -> ISO-8601 UTC
    day, mon, rest = data["timestamp"].split("/", 2)
    year_time, _tz = rest.rsplit(" ", 1)
    year, hour_min_sec = year_time.split(":", 1)
    iso = f"{year}-{MONTHS[mon]:02d}-{int(day):02d}T{hour_min_sec}Z"
    hour = int(hour_min_sec[:2])

    path, _, query = data["path"].partition("?")
    status = int(data["status"])
    raw_bytes = data["bytes"]
    user_agent = data["user_agent"]
    ext = path.rsplit(".", 1)[-1].lower() if "." in path.split("/")[-1] else ""

    return {
        "ip": data["ip"],
        "timestamp_iso": iso,
        "hour": hour,
        "method": data["method"],
        "path": path,
        "query": query,
        "extension": ext,
        "protocol": data["protocol"],
        "status": status,
        "status_class": f"{status // 100}xx",
        "bytes": int(raw_bytes) if raw_bytes.isdigit() else 0,
        "is_error": int(status >= 400),
        "is_api": int(path.startswith("/api/")),
        "asset_class": asset_class(path),
        "referer": data["referer"],
        "user_agent": user_agent,
        "ua_family": ua_family(user_agent),
        "is_bot": int(any(t in user_agent.lower() for t in BOT_TOKENS)),
    }


def parse_file(input_path: Path, output_path: Path) -> dict:
    total = bad = 0
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with input_path.open("r", encoding="utf-8") as fin, \
            output_path.open("w", encoding="utf-8", newline="") as fout:
        writer = csv.DictWriter(fout, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for line in fin:
            if not line.strip():
                continue
            total += 1
            row = parse_line(line)
            if row is None:
                bad += 1
                continue
            writer.writerow(row)
    return {"lines_read": total, "parsed": total - bad, "malformed": bad}


def main() -> int:
    parser = argparse.ArgumentParser(description="Activity 5 - log parser")
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    if not input_path.exists():
        print(f"[log_processor] {input_path} missing - generating dataset first ...")
        from generate_logs import write_dataset

        if input_path.name == "web_access_logs.log":
            write_dataset(int(os.getenv("LOG_LINES", "10000")),
                          int(os.getenv("LOG_SEED", "5")))

    stats = parse_file(input_path, output_path)
    stats["input"] = os.path.relpath(input_path, ACTIVITY_DIR)
    stats["output"] = os.path.relpath(output_path, ACTIVITY_DIR)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with (RESULTS_DIR / "log_parse_summary.json").open("w", encoding="utf-8") as fh:
        json.dump(stats, fh, indent=2)

    print(f"[log_processor] read={stats['lines_read']} parsed={stats['parsed']} "
          f"malformed={stats['malformed']}")
    print(f"[log_processor] wrote {stats['output']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
