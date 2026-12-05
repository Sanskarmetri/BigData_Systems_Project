#!/usr/bin/env python3
"""Basic repository integrity checks used by GitHub Actions."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

REQUIRED = [
    "README.md",
    "LICENSE",
    "requirements.txt",
    "docker-compose.yml",
    "run_activity.sh",
    "assets/brand/banner.svg",
    "assets/brand/logo.svg",
    "backend/main.py",
    "frontend/package.json",
    "frontend/src/index.css",
    "frontend/public/logo.svg",
    "documentation/architecture.md",
    "documentation/api.md",
    "documentation/deployment.md",
    "documentation/performance.md",
    "documentation/troubleshooting.md",
    "documentation/roadmap.md",
    "evidence/execution_status.json",
    ".github/workflows/ci.yml",
    "scripts/ci/check_markdown_links.py",
    "scripts/ci/check_secrets.py",
]

RESULT_FILES = [
    "Activity_1_Hive/results/hive_results.json",
    "Activity_2_Kafka/results/stream_results.json",
    "Activity_3_Flink/results/flink_results.json",
    "Activity_4_MongoDB/results/product_catalogue_results.json",
    "Activity_5_Cloud_Analytics/results/analytics_results.json",
]

FORBIDDEN_FILES = {".env", ".DS_Store"}
FORBIDDEN_DIRS = ("node_modules/", ".venv/", "__pycache__/")


def tracked_files() -> list[str]:
    output = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    ).stdout
    return [line for line in output.splitlines() if line.strip()]


def main() -> int:
    failures: list[str] = []

    for relative in REQUIRED:
        if not (ROOT / relative).exists():
            failures.append(f"missing required path: {relative}")

    for relative in RESULT_FILES:
        path = ROOT / relative
        if not path.exists():
            failures.append(f"missing result file: {relative}")
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            failures.append(f"invalid JSON in {relative}: {exc}")

    tracked = tracked_files()
    for path in tracked:
        name = path.rsplit("/", 1)[-1]
        if name in FORBIDDEN_FILES:
            failures.append(f"forbidden tracked path: {path}")
        if any(part in path for part in FORBIDDEN_DIRS):
            failures.append(f"forbidden tracked path: {path}")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for token in ("assets/brand/banner.svg", "assets/brand/logo.svg", "documentation/roadmap.md"):
        if token not in readme:
            failures.append(f"README does not reference {token}")

    if failures:
        print("Repository integrity check failed:")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print(
        f"Repository integrity check passed: {len(REQUIRED)} required paths, "
        f"{len(RESULT_FILES)} result JSON files, {len(tracked)} tracked files."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
