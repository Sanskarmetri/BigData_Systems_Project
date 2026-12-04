"""
Activity 5 - Web-server log dataset generator
=============================================

Creates a 7-day synthetic access log for a cloud-hosted web application in
Apache Combined Log Format, plus the same records as CSV:

    data/web_access_logs.log    raw Combined Log Format (what a web tier emits)
    data/web_access_logs.csv    identical records as CSV (coursework datasets)

Realistic traffic shape: diurnal load curve, static assets, JSON API traffic,
crawlers, error bursts and one IP performing a credential-guessing attack.

    python3 generate_logs.py --lines 10000
"""

from __future__ import annotations

import argparse
import math
import random
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ACTIVITY_DIR = Path(__file__).resolve().parent
DATA_DIR = ACTIVITY_DIR / "data"
LOG_FILE = DATA_DIR / "web_access_logs.log"
CSV_FILE = DATA_DIR / "web_access_logs.csv"

# Apache Combined Log Format
LOG_PATTERN = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<timestamp>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<path>\S+) (?P<protocol>[^"]+)" '
    r'(?P<status>\d{3}) (?P<bytes>\d+|-) '
    r'"(?P<referer>[^"]*)" "(?P<user_agent>[^"]*)"'
)

START = datetime(2026, 9, 24, 0, 0, 0, tzinfo=timezone.utc)
DAYS = 7

ROUTES: list[tuple[str, str, int]] = [
    # (path, method, weight)
    ("/", "GET", 1400),
    ("/products", "GET", 1100),
    ("/products/wireless-headphones", "GET", 700),
    ("/products/laptop-pro-14", "GET", 640),
    ("/products/ergonomic-chair", "GET", 480),
    ("/api/v1/products", "GET", 900),
    ("/api/v1/cart", "POST", 520),
    ("/api/v1/checkout", "POST", 360),
    ("/api/v1/orders", "GET", 300),
    ("/api/v1/auth/login", "POST", 260),
    ("/search?q=laptop", "GET", 520),
    ("/search?q=headphones", "GET", 430),
    ("/static/js/app.bundle.js", "GET", 1500),
    ("/static/css/main.css", "GET", 1400),
    ("/static/img/logo.png", "GET", 900),
    ("/static/img/hero.jpg", "GET", 700),
    ("/blog/big-data-pipelines", "GET", 240),
    ("/about", "GET", 210),
    ("/contact", "GET", 170),
    ("/admin/metrics", "GET", 60),
    ("/favicon.ico", "GET", 800),
]

USER_AGENTS = [
    ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36", "Chrome"),
    ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15", "Safari"),
    ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36", "Chrome"),
    ("Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0", "Firefox"),
    ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148", "SafariMobile"),
    ("Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)", "Googlebot"),
    ("Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)", "Bingbot"),
    ("curl/8.6.0", "curl"),
    ("python-requests/2.32.3", "python-requests"),
]

REFERERS = [
    "https://www.google.com/", "https://example.com/", "-", "https://duckduckgo.com/",
    "https://news.ycombinator.com/", "https://www.bing.com/",
]


def hour_weight(hour: int) -> float:
    """Diurnal traffic curve (UTC): quiet nights, peaks late morning/evening)."""
    return 0.25 + 1.35 * (0.5 - 0.5 * math.cos((hour - 7) / 24 * 2 * math.pi))


def build_lines(n_lines: int, seed: int) -> list[str]:
    rng = random.Random(seed)
    total_seconds = DAYS * 24 * 3600
    paths = [r[0] for r in ROUTES]
    weights = [r[2] for r in ROUTES]
    method_by_path = {r[0]: r[1] for r in ROUTES}
    ip_pool = [f"203.0.113.{i}" for i in range(1, 60)] + \
              [f"198.51.100.{i}" for i in range(1, 40)] + \
              [f"192.0.2.{i}" for i in range(1, 21)]
    attacker_ip = "203.0.113.66"
    # Scale the attack burst with the requested corpus size so small runs still
    # contain an injectable, detectable anomaly (1 200 requests at 10 000 lines).
    attack_start = n_lines // 10
    attack_count = min(120, max(1, round(n_lines * 0.012)))

    lines: list[str] = []
    for i in range(n_lines):
        # diurnal sampling: pick a day, then an hour weighted by the curve
        day = rng.randint(0, DAYS - 1)
        hour = rng.choices(range(24), weights=[hour_weight(h) for h in range(24)])[0]
        second = rng.randint(0, 3599)
        ts = START + timedelta(days=day, hours=hour, seconds=second)

        path = rng.choices(paths, weights=weights)[0]
        method = method_by_path[path]
        user_agent, ua_family = USER_AGENTS[rng.choices(range(len(USER_AGENTS)),
                                                        weights=[26, 10, 20, 9, 8, 12, 4, 6, 5])[0]]

        # status mix + error bursts (03:00-04:00 deployment window on day 3)
        deploy_window = (day == 2 and hour == 3)
        roll = rng.random()
        if deploy_window and roll < 0.45:
            status = rng.choice([500, 502, 503])
        elif path == "/admin/metrics" and roll < 0.55:
            status = 401
        elif roll < 0.78:
            status = 200
        elif roll < 0.86:
            status = 304
        elif roll < 0.92:
            status = 301
        elif roll < 0.975:
            status = 404
        else:
            status = rng.choice([500, 503, 403])

        ip = rng.choice(ip_pool)
        # credential-guessing burst from a single IP (attack traffic)
        if attack_start <= i < attack_start + attack_count:
            ip = attacker_ip
            path, method = "/api/v1/auth/login", "POST"
            status = rng.choice([401, 401, 403, 401])
            ua_family = "curl"
            user_agent = "curl/8.6.0"

        if status in (204, 304):
            size = 0
        elif path.startswith("/static/"):
            size = rng.randint(1200, 900000)
        elif path.startswith("/api/"):
            size = rng.randint(180, 24000)
        else:
            size = rng.randint(900, 64000)

        stamp = ts.strftime("%d/%b/%Y:%H:%M:%S +0000")
        referer = rng.choice(REFERERS)
        lines.append(
            f'{ip} - - [{stamp}] "{method} {path} HTTP/1.1" {status} {size} '
            f'"{referer}" "{user_agent}"'
        )

    def sort_key(line: str):
        stamp = line[line.find("[") + 1:line.find("]")].split(" ")[0]
        return datetime.strptime(stamp, "%d/%b/%Y:%H:%M:%S")

    lines.sort(key=sort_key)
    return lines


def write_dataset(n_lines: int = 10000, seed: int = 5) -> int:
    """Generate and persist the raw log + mirrored CSV; returns the line count."""
    import csv

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    lines = build_lines(n_lines, seed)
    LOG_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")

    header = ["ip", "timestamp", "method", "path", "protocol", "status", "bytes",
              "referer", "user_agent"]
    with CSV_FILE.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        for line in lines:
            writer.writerow(parse_quick(line))
    return len(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate the Activity 5 log dataset")
    parser.add_argument("--lines", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=5)
    args = parser.parse_args()

    count = write_dataset(args.lines, args.seed)
    print(f"[generate_logs] {count} log lines -> {LOG_FILE.name} + {CSV_FILE.name}")
    return 0


def parse_quick(line: str):
    """Minimal parse used only to mirror the .log into .csv at generation time."""
    m = LOG_PATTERN.match(line.strip())
    if not m:
        return ["", "", "", "", "", 0, 0, "", ""]
    data = m.groupdict()
    size = data["bytes"]
    return [
        data["ip"], data["timestamp"], data["method"], data["path"], data["protocol"],
        int(data["status"]), int(size) if size.isdigit() else 0,
        data["referer"], data["user_agent"],
    ]


if __name__ == "__main__":
    sys.exit(main())
