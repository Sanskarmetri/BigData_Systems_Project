#!/usr/bin/env python3
"""Validate relative links and images in Markdown files."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {
    ".git",
    ".venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    "dist",
    "archive",
    "redesigned_report",
    "backup_before_redesign",
}
SKIP_PREFIXES = ("Final_Reports", "chapters", "latex", "figures", "preamble")

MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
HTML_LINK = re.compile(r"(?:src|href)=[\"']([^\"']+)[\"']", re.IGNORECASE)
EXTERNAL = ("http://", "https://", "mailto:", "tel:", "data:", "javascript:")


def is_skipped(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    if any(part in SKIP_DIRS for part in relative.parts):
        return True
    return any(str(relative).startswith(prefix) for prefix in SKIP_PREFIXES)


def clean_target(raw: str) -> str:
    target = raw.strip().strip("<>")
    if " " in target and not target.startswith(("http://", "https://")):
        target = target.split(" ", 1)[0]
    return target.split("#", 1)[0].split("?", 1)[0]


def main() -> int:
    markdown_files = [path for path in ROOT.rglob("*.md") if not is_skipped(path)]
    failures: list[str] = []
    checked = 0

    for markdown in sorted(markdown_files):
        text = markdown.read_text(encoding="utf-8", errors="replace")
        for raw in MARKDOWN_LINK.findall(text) + HTML_LINK.findall(text):
            target = clean_target(raw)
            if not target or target.startswith(EXTERNAL) or target.startswith("#"):
                continue
            checked += 1
            resolved = (markdown.parent / unquote(target)).resolve()
            try:
                resolved.relative_to(ROOT.resolve())
            except ValueError:
                failures.append(f"{markdown.relative_to(ROOT)} -> {raw} (outside repository)")
                continue
            if not resolved.exists():
                failures.append(f"{markdown.relative_to(ROOT)} -> {raw} (missing)")

    if failures:
        print("Markdown link check failed:")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print(f"Markdown link check passed: {checked} relative links across {len(markdown_files)} files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
