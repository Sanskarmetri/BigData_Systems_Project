#!/usr/bin/env python3
"""Scan tracked text files for high-confidence credential patterns."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BINARY_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".docx", ".zip",
    ".gz", ".tar", ".woff", ".woff2", ".ttf", ".eot", ".mp4", ".mov",
}
PATTERNS = {
    "AWS access key": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    "OpenAI key": re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
}


def tracked_files() -> list[str]:
    output = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    ).stdout
    return [line for line in output.splitlines() if line.strip()]


def main() -> int:
    failures: list[str] = []
    scanned = 0

    for relative in tracked_files():
        if relative == ".env" or relative.endswith((".pem", ".key", ".p12", ".pfx")):
            failures.append(f"sensitive file tracked: {relative}")
            continue
        path = ROOT / relative
        if path.suffix.lower() in BINARY_SUFFIXES or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        scanned += 1
        for name, pattern in PATTERNS.items():
            if pattern.search(text):
                failures.append(f"{name} pattern in {relative}")

    if failures:
        print("Secret scan failed:")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print(f"Secret scan passed: {scanned} tracked text files checked; no credentials found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
