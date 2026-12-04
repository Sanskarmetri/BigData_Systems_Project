#!/usr/bin/env python3
"""
One-command execution system for the Big Data Systems project.

Usage (through the root wrapper):
    ./run_activity.sh 1
    ./run_activity.sh 2
    ./run_activity.sh 3
    ./run_activity.sh 4
    ./run_activity.sh 5
    ./run_activity.sh all
    ./run_activity.sh status
    ./run_activity.sh help

The runner orchestrates the existing, already-working activity programs.  It
does not replace a real service with a simulation: activities 2 and 4 require
their real Kafka/MongoDB service and fail honestly when it is unavailable.

Every execution creates a timestamped evidence directory:

    evidence/execution_runs/<run-id>/<Activity>/
        execution.log        full terminal output + exact commands
        results.txt          human-readable result + validation report
        summary.json         machine-readable summary
        .status              0 on success, 1 on failure
        .done                present only after a successful run
        screenshots/         window captures when macOS screen capture works
        previous_results/    copy of the activity results replaced by this run

The runner also maintains evidence/execution_status.json for the status table.
"""

from __future__ import annotations

import importlib.util
import json
import os
import platform
import shlex
import shutil
import socket
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from full_output import render_activity_tables  # noqa: E402

PYTHON = Path(sys.executable)
EVIDENCE_DIR = ROOT / "evidence"
RUNS_DIR = EVIDENCE_DIR / "execution_runs"
TRANSCRIPTS_DIR = EVIDENCE_DIR / "terminal_transcripts"
LATEST_DIR = EVIDENCE_DIR / "latest"
STATUS_FILE = EVIDENCE_DIR / "execution_status.json"
LEGACY_DEMO_DIR = EVIDENCE_DIR / "demo_execution"
SUMMARIZER = LEGACY_DEMO_DIR / "summarize.py"

TOTAL_STEPS = 8


# ---------------------------------------------------------------------------
# Activity definitions
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Activity:
    number: int
    key: str
    title: str
    short_title: str
    technology: str
    expected_mode: str
    mode_class: str  # REAL or SIMULATED
    result_rel: str
    step_labels: tuple[str, ...]

    @property
    def result_file(self) -> Path:
        return ROOT / self.result_rel


ACTIVITIES: dict[int, Activity] = {
    1: Activity(
        number=1,
        key="Activity_1_Hive",
        title="Apache Hive / HiveQL - Supermarket Sales Analysis",
        short_title="Hive / HiveQL",
        technology="Apache Hive / HiveQL (DuckDB translation layer)",
        expected_mode="SIMULATED",
        mode_class="SIMULATED",
        result_rel="Activity_1_Hive/results/hive_results.json",
        step_labels=(
            "Checking dependencies",
            "Checking environment",
            "Starting required services",
            "Preparing datasets",
            "Executing HiveQL queries",
            "Validating output",
            "Generating results and evidence",
            "Updating execution status",
        ),
    ),
    2: Activity(
        number=2,
        key="Activity_2_Kafka",
        title="Apache Kafka - Real-Time Traffic Monitoring",
        short_title="Kafka / Traffic",
        technology="Apache Kafka (real broker + kafka-python)",
        expected_mode="REAL_KAFKA",
        mode_class="REAL",
        result_rel="Activity_2_Kafka/results/stream_results.json",
        step_labels=(
            "Checking dependencies",
            "Checking environment",
            "Starting required services",
            "Preparing event stream",
            "Producing and consuming Kafka events",
            "Validating output",
            "Generating results and evidence",
            "Updating execution status",
        ),
    ),
    3: Activity(
        number=3,
        key="Activity_3_Flink",
        title="Apache Flink - Real-Time Patient Vitals Monitoring",
        short_title="Flink / Patients",
        technology="Apache Flink DataStream semantics (in-process simulation)",
        expected_mode="SIMULATED",
        mode_class="SIMULATED",
        result_rel="Activity_3_Flink/results/flink_results.json",
        step_labels=(
            "Checking dependencies",
            "Checking environment",
            "Starting required services",
            "Preparing patient stream",
            "Executing Flink job",
            "Validating output",
            "Generating results and evidence",
            "Updating execution status",
        ),
    ),
    4: Activity(
        number=4,
        key="Activity_4_MongoDB",
        title="MongoDB - E-Commerce Product Catalogue",
        short_title="MongoDB / Catalogue",
        technology="MongoDB (real server) + PyMongo",
        expected_mode="REAL_MONGODB",
        mode_class="REAL",
        result_rel="Activity_4_MongoDB/results/product_catalogue_results.json",
        step_labels=(
            "Checking dependencies",
            "Checking environment",
            "Starting required services",
            "Preparing product dataset",
            "Executing MongoDB workload",
            "Validating output",
            "Generating results and evidence",
            "Updating execution status",
        ),
    ),
    5: Activity(
        number=5,
        key="Activity_5_Cloud_Analytics",
        title="Cloud Analytics - Server Log Analysis",
        short_title="Cloud / Log Analytics",
        technology="Python multiprocessing MapReduce (map -> shuffle -> reduce)",
        expected_mode="SIMULATED",
        mode_class="SIMULATED",
        result_rel="Activity_5_Cloud_Analytics/results/analytics_results.json",
        step_labels=(
            "Checking dependencies",
            "Checking environment",
            "Starting required services",
            "Generating server logs",
            "Executing MapReduce analytics",
            "Validating output",
            "Generating results and evidence",
            "Updating execution status",
        ),
    ),
}

# Benchmarks supplied by the project owner, based on the verified project runs.
BENCHMARKS: dict[int, dict[str, Any]] = {
    1: {"queries": 9, "result_rows": 90, "failures": 0, "orders": 6000, "customers": 450},
    2: {"events": 2000, "windows": 100, "incidents": 34, "segments": 10},
    3: {"events": 12000, "windows": 1000, "alerts": 179, "episodes": 8},
    4: {"products": 300, "aggregations": 4, "indexes": 4},
    5: {"log_lines": 10000, "intermediate_pairs": 105735, "anomalies": 1},
}


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def json_default(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (datetime,)):
        return value.isoformat()
    return str(value)


def atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=json_default),
                   encoding="utf-8")
    os.replace(tmp, path)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def shell_quote(value: str | Path) -> str:
    return shlex.quote(str(value))


def tcp_open(host: str, port: int, timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def line_count(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as fh:
        return sum(1 for _ in fh)


def csv_data_rows(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as fh:
        return max(0, sum(1 for _ in fh) - 1)


def mode_class(mode: str | None) -> str:
    if not mode:
        return "-"
    return "REAL" if str(mode).startswith("REAL") else "SIMULATED"


# ---------------------------------------------------------------------------
# Logging + failures
# ---------------------------------------------------------------------------
class RunLogger:
    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = self.log_path.open("w", encoding="utf-8")

    def write(self, message: str = "") -> None:
        print(message, flush=True)
        self._fh.write(message + "\n")
        self._fh.flush()

    def rule(self, char: str = "=", width: int = 40) -> None:
        self.write(char * width)

    def close(self) -> None:
        try:
            self._fh.close()
        except OSError:
            pass


class ActivityFailure(Exception):
    def __init__(
        self,
        message: str,
        *,
        step: str = "",
        command: str | None = None,
        output: str = "",
        reason: str = "",
        suggestion: str = "",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.step = step
        self.command = command
        self.output = output
        self.reason = reason
        self.suggestion = suggestion


@dataclass
class Check:
    name: str
    expected: Any
    actual: Any
    ok: bool
    note: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "expected": self.expected,
            "actual": self.actual,
            "ok": self.ok,
            "note": self.note,
        }


@dataclass
class RunOutcome:
    activity: Activity
    run_id: str
    run_dir: Path
    success: bool = False
    exit_code: int = 1
    started_at: str = ""
    finished_at: str = ""
    duration_sec: float = 0.0
    mode: str = "UNKNOWN"
    engine: str = ""
    mode_detail: str = ""
    metrics: dict[str, Any] = field(default_factory=dict)
    checks: list[Check] = field(default_factory=list)
    output_files: list[str] = field(default_factory=list)
    screenshots: list[str] = field(default_factory=list)
    screenshot_note: str = ""
    error: dict[str, Any] | None = None
    terminal_window_id: str | None = None


# ---------------------------------------------------------------------------
# Terminal-window detection and screenshots
# ---------------------------------------------------------------------------
TERMINAL_TTY_SCRIPT = r'''
on run argv
    set targetTTY to item 1 of argv
    tell application "Terminal"
        if targetTTY is not "" then
            repeat with w in windows
                repeat with t in tabs of w
                    try
                        if (tty of t) is targetTTY then return id of w
                    end try
                end repeat
            end repeat
        end if
        return ""
    end tell
end run
'''


def _run_osascript(args: list[str], *, stdin: str | None = None,
                   timeout: float = 10.0) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["osascript", *args],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def detect_terminal_window() -> tuple[str | None, str, str]:
    """Return (window-id, source, human note).

    DEMO_WID is honoured when supplied, but it is never required.  When the
    runner is started from Terminal.app the window is found by matching the
    current pseudo-terminal (tty) against Terminal's tabs.  If that is not
    possible the activity still runs and screenshot automation is skipped.
    """
    env_wid = os.environ.get("DEMO_WID", "").strip()
    if env_wid.isdigit():
        return env_wid, "DEMO_WID", f"using DEMO_WID={env_wid} from the environment"

    if platform.system() != "Darwin":
        return None, "unsupported", "screenshot capture is implemented for macOS only"

    try:
        interactive = sys.stdin is not None and sys.stdin.isatty()
    except Exception:
        interactive = False
    if not interactive:
        return None, "no-tty", (
            "runner was not started from an interactive terminal; "
            "screenshots are skipped (activity still executes normally)"
        )

    try:
        r = _run_osascript(["-e", 'application "Terminal" is running'])
        if r.returncode != 0 or r.stdout.strip().lower() != "true":
            return None, "terminal-not-running", (
                "Terminal.app is not running; screenshots are skipped"
            )

        try:
            tty = os.ttyname(0)
        except OSError:
            tty = ""

        if tty:
            r = _run_osascript(["-", tty], stdin=TERMINAL_TTY_SCRIPT)
            wid = r.stdout.strip()
            if r.returncode == 0 and wid.isdigit():
                return wid, f"tty:{tty}", f"auto-detected Terminal window {wid} via {tty}"

        r = _run_osascript(["-e", 'tell application "Terminal" to get id of front window'])
        wid = r.stdout.strip()
        if r.returncode == 0 and wid.isdigit():
            return wid, "front-window", (
                f"auto-detected front Terminal window {wid} (tty match unavailable)"
            )
    except Exception as exc:  # detection must never be a fatal error
        return None, "detection-error", f"terminal detection failed: {exc}"

    return None, "not-found", "could not identify a Terminal window; screenshots are skipped"


# ---------------------------------------------------------------------------
# Activity execution
# ---------------------------------------------------------------------------
class ActivityExecution:
    def __init__(self, activity: Activity, batch_dir: Path, run_id: str) -> None:
        self.activity = activity
        self.run_id = run_id
        self.run_dir = batch_dir / activity.key
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.shots_dir = self.run_dir / "screenshots"
        self.shots_dir.mkdir(parents=True, exist_ok=True)
        self.logger = RunLogger(self.run_dir / "execution.log")
        self.started_at = now_iso()
        self._started_perf = time.perf_counter()
        self.checks: list[Check] = []
        self.metrics: dict[str, Any] = {}
        self.mode = "UNKNOWN"
        self.engine = ""
        self.mode_detail = ""
        self.output_files: list[str] = []
        self.screenshots: list[str] = []
        self.screenshot_note = ""
        self._shots_disabled = False
        self._results_written = False
        self.topic = ""
        self.terminal_wid, self.terminal_source, self.terminal_note = detect_terminal_window()
        self._write_terminal_info()
        self.logger.write(f"Run ID     : {self.run_id}")
        self.logger.write(f"Evidence   : {rel(self.run_dir)}")

    # ------------------------------------------------------------------ setup
    def _write_terminal_info(self) -> None:
        lines = [
            f"window_id: {self.terminal_wid or 'unavailable'}",
            f"source: {self.terminal_source}",
            f"note: {self.terminal_note}",
        ]
        (self.run_dir / "terminal_window_id.txt").write_text(
            "\n".join(lines) + "\n", encoding="utf-8"
        )

    def _archive_previous_results(self) -> None:
        source = ROOT / self.activity.key / "results"
        if not source.exists():
            return
        destination = self.run_dir / "previous_results"
        shutil.copytree(source, destination, dirs_exist_ok=True)
        self.logger.write(f"  previous results archived -> {rel(destination)}")

    # --------------------------------------------------------------- commands
    def _capture(self, command: str, timeout: float = 30.0) -> subprocess.CompletedProcess:
        try:
            return subprocess.run(
                ["/bin/bash", "-lc", command],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as exc:
            return subprocess.CompletedProcess(
                command, 124,
                stdout=(exc.stdout or "") if isinstance(exc.stdout, str) else "",
                stderr=f"command timed out after {timeout:.0f}s",
            )

    def run_command(
        self,
        command: str,
        *,
        cwd: Path = ROOT,
        required: bool = True,
        env_extra: dict[str, str] | None = None,
    ) -> tuple[int, str]:
        self.logger.write(f"$ {command}")
        env = os.environ.copy()
        if env_extra:
            env.update(env_extra)
        started = time.perf_counter()
        try:
            proc = subprocess.Popen(
                ["/bin/bash", "-lc", command],
                cwd=str(cwd),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
        except OSError as exc:
            raise ActivityFailure(
                f"could not start command: {exc}",
                step=self.current_step,
                command=command,
                reason=f"the shell could not launch the command ({type(exc).__name__})",
                suggestion="Check that /bin/bash exists and the command is installed.",
            ) from exc

        output_lines: list[str] = []
        assert proc.stdout is not None
        for line in proc.stdout:
            clean = line.rstrip("\n")
            self.logger.write(clean)
            output_lines.append(clean)
        return_code = proc.wait()
        elapsed = time.perf_counter() - started
        self.logger.write(f"  -> exit {return_code} in {elapsed:.2f}s")

        if return_code != 0 and required:
            output = "\n".join(output_lines[-40:])
            reason, suggestion = self._diagnose(command, output, return_code)
            raise ActivityFailure(
                f"command failed with exit code {return_code}",
                step=self.current_step,
                command=command,
                output=output,
                reason=reason,
                suggestion=suggestion,
            )
        return return_code, "\n".join(output_lines)

    def _diagnose(self, command: str, output: str, return_code: int) -> tuple[str, str]:
        text = output.lower()
        number = self.activity.number
        if "no module named" in text or "modulenotfounderror" in text:
            return (
                "A required Python package is missing from the virtual environment.",
                "Run: source .venv/bin/activate && python -m pip install -r backend/requirements.txt",
            )
        if number == 2 and ("kafka" in text or "broker" in text or "connection refused" in text):
            return (
                "The real Kafka broker was not reachable or the Kafka client failed.",
                "Start it with: docker compose -f docker-compose.yml up -d kafka; "
                "then verify with: docker compose ps. Re-run ./run_activity.sh 2",
            )
        if number == 4 and ("mongo" in text or "serverselectiontimeout" in text):
            return (
                "The real MongoDB server was not reachable or the database workload failed.",
                "Start it with: docker compose -f docker-compose.yml up -d mongo; "
                "then verify with: mongosh --quiet --eval 'db.runCommand({ping:1})'. "
                "Re-run ./run_activity.sh 4",
            )
        if "permission denied" in text:
            return (
                "A file or screen-capture permission was denied.",
                "Check file ownership/permissions. For screenshots, grant Terminal "
                "Screen Recording permission in System Settings > Privacy & Security.",
            )
        if "no such file" in text or "not found" in text:
            return (
                "A required file or executable was not found.",
                "Inspect the command above, confirm the virtual environment and project "
                "files exist, then re-run the activity.",
            )
        if return_code == 124:
            return (
                "The command exceeded its timeout.",
                "Check whether a service is hung, then restart it and re-run the activity.",
            )
        return (
            "The command returned a nonzero exit code; the exact output is shown above.",
            "Inspect execution.log in the evidence directory, fix the underlying issue, "
            "and re-run the activity. Do not edit result JSON files by hand.",
        )

    # --------------------------------------------------------------- steps
    def step(self, index: int) -> None:
        self.current_step = f"{index}/{TOTAL_STEPS} {self.activity.step_labels[index - 1]}"
        self.logger.write("")
        self.logger.write(f"[{index}/{TOTAL_STEPS}] {self.activity.step_labels[index - 1]}")

    def shot(self, name: str) -> None:
        if not self.terminal_wid:
            self.screenshot_note = self.terminal_note
            return
        if self._shots_disabled:
            return
        time.sleep(0.6)
        path = self.shots_dir / f"{name}.png"
        try:
            result = subprocess.run(
                ["screencapture", "-l", self.terminal_wid, "-x", str(path)],
                capture_output=True,
                text=True,
                timeout=15,
            )
        except Exception as exc:
            self._shots_disabled = True
            self.screenshot_note = f"screenshot capture failed: {exc}"
            self.logger.write(f"  ! {self.screenshot_note}")
            return
        if result.returncode != 0 or not path.exists() or path.stat().st_size == 0:
            if path.exists():
                try:
                    path.unlink()
                except OSError:
                    pass
            self._shots_disabled = True
            detail = (result.stderr or result.stdout or "screencapture failed").strip()
            self.screenshot_note = (
                f"screenshot capture unavailable on window {self.terminal_wid}: {detail}"
            )
            self.logger.write(f"  ! {self.screenshot_note}")
            return
        self.screenshots.append(rel(path))
        self.logger.write(f"  screenshot -> {rel(path)}")

    # --------------------------------------------------------------- checks
    def _require_module(self, module: str, fix: str) -> None:
        if importlib.util.find_spec(module) is None:
            raise ActivityFailure(
                f"Python module '{module}' is not installed",
                step=self.current_step,
                command=f"{PYTHON} -c 'import {module}'",
                reason=f"the virtual environment cannot import '{module}'",
                suggestion=fix,
            )

    def _require_files(self, paths: list[str]) -> None:
        missing = [path for path in paths if not (ROOT / path).exists()]
        if missing:
            raise ActivityFailure(
                "required project file(s) missing: " + ", ".join(missing),
                step=self.current_step,
                command="test -e " + " ".join(shell_quote(p) for p in missing),
                reason="the project tree is incomplete or a file was moved",
                suggestion="Restore the missing files from the project repository and re-run.",
            )

    def check_dependencies(self) -> None:
        if sys.version_info < (3, 10):
            raise ActivityFailure(
                "Python 3.10 or newer is required",
                step=self.current_step,
                command=f"{PYTHON} --version",
                reason=f"the interpreter is Python {sys.version.split()[0]}",
                suggestion="Use the project virtual environment (.venv) or install Python 3.10+.",
            )
        self.logger.write(f"  OK  Python {sys.version.split()[0]} ({PYTHON})")

        common = [
            "scripts/execution/run_activity.py",
            self.activity.result_rel,
        ]
        # The result file is allowed to be absent on the very first run; only
        # required source/data files are checked here.
        common = [p for p in common if p != self.activity.result_rel]
        by_activity = {
            1: [
                "Activity_1_Hive/src/generate_sales_data.py",
                "Activity_1_Hive/src/hive_simulator.py",
                "Activity_1_Hive/queries/sales_analysis.hql",
            ],
            2: [
                "Activity_2_Kafka/producer.py",
                "Activity_2_Kafka/consumer.py",
                "Activity_2_Kafka/traffic_simulator.py",
            ],
            3: [
                "Activity_3_Flink/patient_simulator.py",
                "Activity_3_Flink/flink_processor.py",
            ],
            4: [
                "Activity_4_MongoDB/product_catalogue.py",
                "Activity_4_MongoDB/database.py",
                "Activity_4_MongoDB/models/product.py",
            ],
            5: [
                "Activity_5_Cloud_Analytics/generate_logs.py",
                "Activity_5_Cloud_Analytics/log_processor.py",
                "Activity_5_Cloud_Analytics/analytics.py",
            ],
        }
        self._require_files(common + by_activity[self.activity.number])
        self.logger.write("  OK  required project files are present")

        if self.activity.number == 1:
            self._require_module("duckdb", "Run: python -m pip install -r backend/requirements.txt")
            self.logger.write("  OK  duckdb available")
        elif self.activity.number == 2:
            self._require_module("kafka", "Run: python -m pip install -r backend/requirements.txt")
            self.logger.write("  OK  kafka-python available")
            if not tcp_open("127.0.0.1", 9092) and shutil.which("docker") is None:
                raise ActivityFailure(
                    "Kafka is not reachable and Docker is not installed",
                    step=self.current_step,
                    command="command -v docker",
                    reason="activity 2 requires a real Kafka broker on localhost:9092",
                    suggestion="Install Docker Desktop and run: docker compose -f docker-compose.yml up -d kafka",
                )
        elif self.activity.number == 4:
            self._require_module("pymongo", "Run: python -m pip install -r backend/requirements.txt")
            self.logger.write("  OK  pymongo available")
            if not tcp_open("127.0.0.1", 27017) and shutil.which("docker") is None:
                raise ActivityFailure(
                    "MongoDB is not reachable and Docker is not installed",
                    step=self.current_step,
                    command="command -v docker",
                    reason="activity 4 requires a real MongoDB server on localhost:27017",
                    suggestion="Install Docker Desktop and run: docker compose -f docker-compose.yml up -d mongo",
                )
        else:
            self.logger.write("  OK  standard-library activity (no extra package required)")

        if shutil.which("screencapture"):
            self.logger.write("  OK  screencapture available (screenshots will be attempted)")
        else:
            self.logger.write("  !   screencapture not found - screenshots will be skipped")

    def check_environment(self) -> None:
        self.logger.write(f"  project root     : {ROOT}")
        self.logger.write(f"  working directory: {Path.cwd()}")
        self.logger.write(f"  platform         : {platform.platform()}")
        self.logger.write(f"  expected mode    : {self.activity.expected_mode}")
        bench = BENCHMARKS[self.activity.number]
        self.logger.write(f"  benchmarks       : {json.dumps(bench, sort_keys=True)}")
        self.logger.write(f"  terminal window  : {self.terminal_wid or 'not available'} "
                          f"({self.terminal_source})")
        if not self.terminal_wid:
            self.logger.write(f"  screenshot note  : {self.terminal_note}")

        try:
            free_mb = shutil.disk_usage(ROOT).free / (1024 * 1024)
        except OSError:
            free_mb = 0
        self.logger.write(f"  free disk        : {free_mb:,.0f} MB")
        if free_mb and free_mb < 100:
            raise ActivityFailure(
                "less than 100 MB of free disk space",
                step=self.current_step,
                command="df -h .",
                reason="the activity needs space for datasets, logs and evidence",
                suggestion="Free disk space and re-run the activity.",
            )

        marker = self.run_dir / ".write_test"
        try:
            marker.write_text("ok", encoding="utf-8")
            marker.unlink()
        except OSError as exc:
            raise ActivityFailure(
                f"evidence directory is not writable: {exc}",
                step=self.current_step,
                command=f"touch {shell_quote(self.run_dir / '.write_test')}",
                reason="the runner cannot write execution evidence",
                suggestion="Fix ownership/permissions of the evidence directory and re-run.",
            ) from exc
        self.logger.write("  OK  evidence directory is writable")
        self.logger.write(f"  OK  DEMO_WID is optional "
                          f"(current value: {os.environ.get('DEMO_WID') or 'unset'})")

    # --------------------------------------------------------------- services
    def _ensure_docker(self) -> None:
        if self._capture("docker info", timeout=20).returncode == 0:
            self.logger.write("  OK  Docker daemon is running")
            return
        if platform.system() == "Darwin" and self._capture("open -a Docker", timeout=20).returncode == 0:
            self.logger.write("  Docker daemon is not running - starting Docker Desktop ...")
            deadline = time.time() + 90
            while time.time() < deadline:
                if self._capture("docker info", timeout=10).returncode == 0:
                    self.logger.write("  OK  Docker Desktop is ready")
                    return
                time.sleep(3)
        raise ActivityFailure(
            "Docker daemon is not available",
            step=self.current_step,
            command="docker info",
            reason="the required real service runs in Docker but the daemon did not start",
            suggestion="Open Docker Desktop manually, wait until it reports 'Engine running', "
                       "then re-run the activity.",
        )

    def _active_health(self, container: str) -> str:
        result = self._capture(
            f"docker inspect --format '{{{{.State.Health.Status}}}}' {container}", timeout=10
        )
        return result.stdout.strip() if result.returncode == 0 else ""

    def _ensure_service(self, name: str, container: str, port: int,
                        compose_service: str) -> None:
        if tcp_open("127.0.0.1", port):
            self.logger.write(f"  OK  {name} already reachable on localhost:{port}")
            return

        self.logger.write(f"  {name} not reachable - starting Docker service '{compose_service}' ...")
        self._ensure_docker()
        self.run_command(
            f"docker compose -f docker-compose.yml up -d {compose_service}",
            required=True,
        )
        deadline = time.time() + 90
        while time.time() < deadline:
            if tcp_open("127.0.0.1", port):
                self.logger.write(f"  OK  {name} is accepting connections on localhost:{port}")
                break
            time.sleep(2)
        else:
            raise ActivityFailure(
                f"{name} did not become reachable on localhost:{port}",
                step=self.current_step,
                command=f"docker compose -f docker-compose.yml up -d {compose_service}",
                reason=f"the {name} container started but the port never opened",
                suggestion=f"Inspect: docker compose ps; docker logs {container}. "
                           "Fix the container and re-run the activity.",
            )

        # Wait for the compose healthcheck where one is defined.  Reachability
        # is the hard requirement; 'starting' is still acceptable if the TCP
        # port is already answering.
        health = self._active_health(container)
        if health and health != "healthy":
            self.logger.write(f"  waiting for {container} healthcheck (currently {health}) ...")
            deadline = time.time() + 60
            while time.time() < deadline and self._active_health(container) != "healthy":
                time.sleep(2)
            self.logger.write(f"  {container} health: {self._active_health(container) or 'unknown'}")

    def start_services(self) -> None:
        number = self.activity.number
        if number == 1:
            self.logger.write("  no external service required - DuckDB runs in-process")
            self.logger.write("  (the HiveQL is clearly labelled SIMULATED; no Hadoop cluster is claimed)")
            return
        if number == 2:
            self._ensure_service("Kafka", "bdp-kafka", 9092, "kafka")
            command = (
                f"{shell_quote(PYTHON)} -c "
                + shell_quote(
                    "from kafka.admin import KafkaAdminClient; "
                    "a=KafkaAdminClient(bootstrap_servers='localhost:9092',client_id='bds-runner'); "
                    "d=a.describe_cluster(); a.close(); "
                    "print('cluster_id=',d.get('cluster_id')); "
                    "print('controller_id=',d.get('controller_id')); "
                    "print('brokers=',d.get('brokers'))"
                )
            )
            self.run_command(command)
            return
        if number == 3:
            self.logger.write("  no external service required - Flink semantics run in-process")
            self.logger.write("  (the Flink job is clearly labelled SIMULATED; no cluster is claimed)")
            return
        if number == 4:
            self._ensure_service("MongoDB", "bdp-mongo", 27017, "mongo")
            command = (
                f"{shell_quote(PYTHON)} -c "
                + shell_quote(
                    "import pymongo; "
                    "c=pymongo.MongoClient('mongodb://localhost:27017',serverSelectionTimeoutMS=3000); "
                    "info=c.server_info(); print('MongoDB version=',info.get('version')); "
                    "print('ping=',c.admin.command('ping')); c.close()"
                )
            )
            self.run_command(command)
            return
        self.logger.write("  no external service required - local multiprocessing MapReduce")
        self.logger.write("  (clearly labelled SIMULATED; no Hadoop/YARN/Spark cluster is claimed)")

    # --------------------------------------------------------------- datasets
    def prepare_datasets(self) -> None:
        number = self.activity.number
        if number == 1:
            self.run_command(
                f"{shell_quote(PYTHON)} Activity_1_Hive/src/generate_sales_data.py --orders 6000"
            )
            orders = csv_data_rows(ROOT / "Activity_1_Hive/data/sales_data.csv")
            customers = csv_data_rows(ROOT / "Activity_1_Hive/data/customers_dim.csv")
            self.logger.write(f"  prepared {orders} orders and {customers} customer rows")
            if orders != 6000 or customers != 450:
                raise ActivityFailure(
                    "generated sales dataset does not match the expected size",
                    step=self.current_step,
                    command="wc -l Activity_1_Hive/data/*.csv",
                    output=f"orders={orders}, customers={customers}",
                    reason="the deterministic generator did not produce 6000 orders / 450 customers",
                    suggestion="Inspect generate_sales_data.py and re-run Activity 1.",
                )
        elif number == 2:
            self.topic = f"traffic_events_run_{self.run_id}".replace("-", "_")
            # Validate the deterministic source stream before publishing it.
            code = (
                "import sys; sys.path.insert(0,'Activity_2_Kafka'); "
                "from traffic_simulator import generate_events; "
                "events=list(generate_events(2000,7)); "
                "print('source_events=',len(events)); "
                "print('source_incidents=',sum(1 for e in events if e['incident'])); "
                "print('source_windows=',len({int(e['epoch']//60)*60 for e in events}))"
            )
            self.run_command(f"{shell_quote(PYTHON)} -c {shell_quote(code)}")
            self.logger.write(f"  isolated Kafka topic for this run: {self.topic}")
        elif number == 3:
            self.run_command(
                f"{shell_quote(PYTHON)} Activity_3_Flink/patient_simulator.py --count 12000"
            )
            stream = ROOT / "Activity_3_Flink/results/patient_stream.jsonl"
            lines = line_count(stream)
            self.logger.write(f"  prepared {lines} patient vitals events")
            if lines != 12000:
                raise ActivityFailure(
                    "patient stream does not contain 12,000 records",
                    step=self.current_step,
                    command="wc -l Activity_3_Flink/results/patient_stream.jsonl",
                    output=f"lines={lines}",
                    reason="patient_simulator.py did not generate the expected stream size",
                    suggestion="Re-run with --count 12000 and inspect the simulator output.",
                )
        elif number == 4:
            code = (
                "from models.product import build_products, validate; "
                "docs=build_products(300); "
                "print('generated_products=',len(docs)); "
                "print('validation_errors=',sum(len(validate(d)) for d in docs))"
            )
            self.run_command(
                f"{shell_quote(PYTHON)} -c {shell_quote(code)}",
                cwd=ROOT / "Activity_4_MongoDB",
            )
            self.logger.write("  product documents are generated deterministically inside the workload")
        elif number == 5:
            self.run_command(
                f"{shell_quote(PYTHON)} Activity_5_Cloud_Analytics/generate_logs.py --lines 10000"
            )
            log_file = ROOT / "Activity_5_Cloud_Analytics/data/web_access_logs.log"
            lines = line_count(log_file)
            self.logger.write(f"  prepared {lines} server log lines")
            if lines != 10000:
                raise ActivityFailure(
                    "server log dataset does not contain 10,000 lines",
                    step=self.current_step,
                    command="wc -l Activity_5_Cloud_Analytics/data/web_access_logs.log",
                    output=f"lines={lines}",
                    reason="generate_logs.py did not produce the expected corpus size",
                    suggestion="Re-run with --lines 10000 and inspect the generator output.",
                )

    # --------------------------------------------------------------- workload
    def execute_workload(self) -> None:
        number = self.activity.number
        py = shell_quote(PYTHON)
        if number == 1:
            self.run_command(f"{py} Activity_1_Hive/src/hive_simulator.py")
        elif number == 2:
            self.run_command(
                f"{py} Activity_2_Kafka/producer.py --count 2000 "
                f"--bootstrap localhost:9092 --topic {shell_quote(self.topic)}"
            )
            self.run_command(
                f"{py} Activity_2_Kafka/consumer.py "
                f"--bootstrap localhost:9092 --topic {shell_quote(self.topic)}"
            )
        elif number == 3:
            self.run_command(f"{py} Activity_3_Flink/flink_processor.py")
        elif number == 4:
            self.run_command(f"{py} Activity_4_MongoDB/product_catalogue.py --count 300")
        elif number == 5:
            self.run_command(f"{py} Activity_5_Cloud_Analytics/log_processor.py")
            self.run_command(f"{py} Activity_5_Cloud_Analytics/analytics.py --mappers 4")

        # Activity 1 prints its tables from inside the workload.  For the other
        # activities, print every tabular result set here so the Terminal shows
        # exactly what results.txt will contain (no "... more rows" shorthand).
        if number != 1:
            self._print_complete_tables()

    def _print_complete_tables(self) -> None:
        if not self.activity.result_file.exists():
            return
        try:
            data = load_json(self.activity.result_file)
        except (OSError, json.JSONDecodeError) as exc:
            self.logger.write(f"  ! could not read result tables: {exc}")
            return
        self.logger.write("")
        self.logger.write(render_activity_tables(self.activity.number, data).rstrip("\n"))

    # --------------------------------------------------------------- validation
    def _check(self, name: str, expected: Any, actual: Any, *, note: str = "") -> None:
        self.checks.append(Check(name=name, expected=expected, actual=actual,
                                 ok=actual == expected, note=note))

    def _check_true(self, name: str, condition: bool, expected: Any, actual: Any,
                    *, note: str = "") -> None:
        self.checks.append(Check(name=name, expected=expected, actual=actual,
                                 ok=bool(condition), note=note))

    def _load_result(self) -> dict[str, Any]:
        path = self.activity.result_file
        if not path.exists():
            raise ActivityFailure(
                f"result file was not produced: {rel(path)}",
                step=self.current_step,
                command=f"test -f {shell_quote(path)}",
                reason="the activity command finished but did not write its result JSON",
                suggestion="Inspect execution.log for an activity error; re-run after fixing it.",
            )
        try:
            data = load_json(path)
        except (OSError, json.JSONDecodeError) as exc:
            raise ActivityFailure(
                f"result file is not valid JSON: {rel(path)}",
                step=self.current_step,
                command=f"python -m json.tool {shell_quote(path)}",
                output=str(exc),
                reason="the result artefact is corrupt or incomplete",
                suggestion="Re-run the activity; do not hand-edit result JSON files.",
            ) from exc
        if not isinstance(data, dict):
            raise ActivityFailure(
                f"unexpected result structure in {rel(path)}",
                step=self.current_step,
                command=f"python -m json.tool {shell_quote(path)}",
                reason="the activity wrote a non-object JSON document",
                suggestion="Re-run the activity and inspect the producer of the result file.",
            )
        return data

    def validate(self) -> None:
        data = self._load_result()
        number = self.activity.number
        self.mode = str(data.get("mode", "UNKNOWN"))
        self.engine = str(data.get("engine", ""))
        self.mode_detail = str(data.get("mode_detail", ""))

        if number == 1:
            totals = data.get("totals", {})
            dataset = data.get("dataset", {})
            queries = [q for q in data.get("queries", [])
                       if q.get("kind") in ("query", "insert_overwrite_directory")]
            ids = {str(q.get("id")) for q in queries}
            bad = [q.get("id") for q in queries if q.get("status") != "ok"]
            self._check("Mode is clearly labelled", "SIMULATED", self.mode)
            self._check("HiveQL queries executed", 9, totals.get("queries_executed"))
            self._check("All HiveQL result sets OK", True, not bad, note=f"failed queries: {bad or 'none'}")
            self._check_true("Q1-Q9 all present", {"Q1", "Q2", "Q3", "Q4", "Q5",
                                                   "Q6", "Q7", "Q8", "Q9"} <= ids,
                             "Q1..Q9", sorted(ids))
            self._check("Expected output rows", 90, totals.get("result_rows"))
            self._check("Query failures", 0, totals.get("queries_failed"))
            self._check("Sales order rows", 6000, dataset.get("sales_data", {}).get("rows"))
            self._check("Customer dimension rows", 450,
                        dataset.get("customers_dim", {}).get("rows"))
            self.metrics = {
                "queries": totals.get("queries_executed"),
                "result_rows": totals.get("result_rows"),
                "failures": totals.get("queries_failed"),
                "orders": dataset.get("sales_data", {}).get("rows"),
                "customers": dataset.get("customers_dim", {}).get("rows"),
                "query_slowest_ms": data.get("timings", {}).get("slowest_query_ms"),
            }

        elif number == 2:
            producer = data.get("producer", {}) or {}
            consumer = data.get("consumer", {}) or {}
            windows = data.get("windows", []) or []
            incidents = data.get("incidents", []) or []
            segments = data.get("segment_stats", []) or []
            evidence_blob = data.get("broker_evidence", {}) or {}
            brokers = evidence_blob.get("brokers") or []
            self._check("Mode is real Kafka", "REAL_KAFKA", self.mode)
            self._check("Producer mode", "REAL_KAFKA", producer.get("mode"))
            self._check("Events published", 2000, producer.get("events_published"))
            self._check("Events consumed", 2000, consumer.get("events_consumed"))
            self._check("END sentinel sent", True, producer.get("end_marker_sent"))
            self._check("60 s tumbling windows", 100, len(windows))
            self._check("Incidents detected", 34, len(incidents))
            self._check("Road segments covered", 10, len(segments))
            self._check_true("Live broker metadata present", bool(brokers),
                             "non-empty broker list", len(brokers))
            self._check_true("Producer/consumer topic match", producer.get("topic") == data.get("topic"),
                             data.get("topic"), producer.get("topic"))
            self.metrics = {
                "events_produced": producer.get("events_published"),
                "events_consumed": consumer.get("events_consumed"),
                "windows": len(windows),
                "incidents": len(incidents),
                "segments": len(segments),
                "topic": data.get("topic", ""),
                "broker": data.get("broker", ""),
                "avg_speed_kmh": (data.get("overall", {}) or {}).get("avg_speed_kmh"),
            }

        elif number == 3:
            stream = data.get("stream", {}) or {}
            alerts = data.get("alerts", []) or []
            episodes = data.get("episodes", []) or []
            stream_file = ROOT / "Activity_3_Flink/results/patient_stream.jsonl"
            self._check("Mode is clearly labelled", "SIMULATED", self.mode)
            self._check("Patient stream records generated", 12000, line_count(stream_file))
            self._check("Events processed", 12000, stream.get("events_processed"))
            self._check("Patients monitored", 10, stream.get("patients"))
            self._check("Event-time windows fired", 1000, stream.get("windows_fired"))
            self._check("Windows left pending", 0, stream.get("windows_pending"))
            self._check("Alerts raised", 179, len(alerts))
            self._check("Clinical episodes merged", 8, len(episodes))
            self.metrics = {
                "events_processed": stream.get("events_processed"),
                "patients": stream.get("patients"),
                "windows": stream.get("windows_fired"),
                "alerts": len(alerts),
                "episodes": len(episodes),
                "alert_counts": data.get("alert_counts", {}),
            }

        elif number == 4:
            operations = data.get("operations", {}) or {}
            create = operations.get("create", {}) or {}
            indexes = operations.get("indexes", {}) or {}
            aggregations = data.get("aggregations", {}) or {}
            created_indexes = indexes.get("created", []) or []
            self._check("Mode is real MongoDB", "REAL_MONGODB", self.mode)
            self._check_true("MongoDB engine reported", str(self.engine).startswith("MongoDB"),
                             "MongoDB <version>", self.engine)
            self._check("Products inserted", 300, create.get("inserted"))
            self._check("Aggregation pipelines", 4, len(aggregations))
            self._check("Indexes created", 4, len(created_indexes))
            self._check("Total indexes including _id", 5, indexes.get("total_including_id"))
            self._check_true("CRUD read operations present", bool(operations.get("read")),
                             "read stats", bool(operations.get("read")))
            self._check_true("CRUD update operations present", bool(operations.get("update")),
                             "update stats", bool(operations.get("update")))
            self._check_true("CRUD delete operations present", bool(operations.get("delete")),
                             "delete stats", bool(operations.get("delete")))

            live_count = None
            live_error = ""
            try:
                import pymongo  # local import: status/help must not require it
                client = pymongo.MongoClient("mongodb://localhost:27017",
                                             serverSelectionTimeoutMS=3000)
                live_count = int(client["ecommerce_db"]["products"].count_documents({}))
                client.close()
            except Exception as exc:  # validation detail, captured as a failed check
                live_error = f"{type(exc).__name__}: {exc}"
            self._check_true(
                "Live product collection has at least the 300 inserted products",
                live_count is not None and live_count >= 300,
                ">= 300", live_count if live_count is not None else f"unavailable ({live_error})",
            )
            self.metrics = {
                "products_inserted": create.get("inserted"),
                "live_documents": live_count,
                "aggregations": len(aggregations),
                "indexes": len(created_indexes),
                "update_modified": (operations.get("update", {}) or {}).get("update_many_modified"),
                "engines": self.engine,
            }

        elif number == 5:
            totals = data.get("totals", {}) or {}
            mr = data.get("mapreduce", {}) or {}
            anomalies = data.get("anomalies", []) or []
            log_file = ROOT / "Activity_5_Cloud_Analytics/data/web_access_logs.log"
            parse_summary_file = ROOT / "Activity_5_Cloud_Analytics/results/log_parse_summary.json"
            parse_summary = load_json(parse_summary_file) if parse_summary_file.exists() else {}
            self._check("Mode is clearly labelled", "SIMULATED", self.mode)
            self._check("Server log lines generated", 10000, line_count(log_file))
            self._check("Log lines parsed", 10000, parse_summary.get("parsed"))
            self._check("Requests analysed", 10000, totals.get("requests"))
            self._check("Intermediate MapReduce pairs", 105735, mr.get("intermediate_records"))
            self._check("Map workers", 4, mr.get("mappers"))
            self._check("Anomalies detected", 1, len(anomalies))
            self._check("Worker-process executor", "multiprocessing", mr.get("executor"))
            self.metrics = {
                "log_lines": line_count(log_file),
                "requests": totals.get("requests"),
                "intermediate_pairs": mr.get("intermediate_records"),
                "distinct_metrics": len(mr.get("distinct_keys", {}) or {}),
                "mappers": mr.get("mappers"),
                "anomalies": len(anomalies),
                "errors": totals.get("errors"),
                "error_rate_pct": totals.get("error_rate_pct"),
                "unique_ips": totals.get("unique_ips"),
            }

        failed = [check for check in self.checks if not check.ok]
        if failed:
            raise ActivityFailure(
                f"validation failed: {len(failed)} of {len(self.checks)} checks did not match",
                step=self.current_step,
                command="(built-in validation against the activity result JSON)",
                output=self._format_checks(),
                reason="the actual execution result differs from the expected benchmark; "
                       "success is not being claimed",
                suggestion=(
                    "Use the validation table above to identify the mismatch. Do not edit "
                    "result JSON files by hand. Re-run the activity and inspect "
                    "execution.log. For Kafka, the runner always uses a fresh topic so "
                    "stale events cannot inflate the counts."
                ),
            )

    # --------------------------------------------------------------- evidence
    def _format_checks(self) -> str:
        if not self.checks:
            return "  (validation did not run)"
        rows = [("STATUS", "CHECK", "EXPECTED", "ACTUAL")]
        for check in self.checks:
            rows.append((
                "PASS" if check.ok else "FAIL",
                check.name,
                str(check.expected),
                str(check.actual),
            ))
        widths = [max(len(row[i]) for row in rows) for i in range(4)]
        lines = []
        for row in rows:
            lines.append(
                f"  {row[0]:<{widths[0]}}  {row[1]:<{widths[1]}}  "
                f"{row[2]:<{widths[2]}}  {row[3]}"
            )
        return "\n".join(lines)

    def _collect_output_files(self) -> None:
        candidates: dict[int, list[str]] = {
            1: [
                "Activity_1_Hive/results/hive_results.json",
                "Activity_1_Hive/results/execution_log.txt",
                *[f"Activity_1_Hive/results/Q{i}_" for i in range(1, 10)],
                "Activity_1_Hive/results/revenue_by_channel/000000_0.csv",
                "Activity_1_Hive/data/sales_data.csv",
                "Activity_1_Hive/data/customers_dim.csv",
            ],
            2: [
                "Activity_2_Kafka/results/stream_results.json",
                "Activity_2_Kafka/results/producer_stats.json",
                "Activity_2_Kafka/results/window_aggregates.csv",
                "Activity_2_Kafka/results/segment_stats.csv",
                "Activity_2_Kafka/results/topic_traffic_events.jsonl",
            ],
            3: [
                "Activity_3_Flink/results/flink_results.json",
                "Activity_3_Flink/results/window_stats.csv",
                "Activity_3_Flink/results/alerts.json",
                "Activity_3_Flink/results/alerts.csv",
                "Activity_3_Flink/results/patient_stream.jsonl",
            ],
            4: [
                "Activity_4_MongoDB/results/product_catalogue_results.json",
                "Activity_4_MongoDB/results/product_documents.json",
            ],
            5: [
                "Activity_5_Cloud_Analytics/results/analytics_results.json",
                "Activity_5_Cloud_Analytics/results/log_parse_summary.json",
                "Activity_5_Cloud_Analytics/results/mapreduce_intermediate_sample.json",
                "Activity_5_Cloud_Analytics/results/top_pages.csv",
                "Activity_5_Cloud_Analytics/results/hourly_traffic.csv",
                "Activity_5_Cloud_Analytics/results/status_distribution.csv",
                "Activity_5_Cloud_Analytics/results/top_ips.csv",
                "Activity_5_Cloud_Analytics/data/web_access_logs.log",
                "Activity_5_Cloud_Analytics/data/parsed_logs.csv",
            ],
        }
        found: list[str] = []
        for candidate in candidates[self.activity.number]:
            path = ROOT / candidate
            if path.exists():
                found.append(candidate)
            elif candidate.endswith("_"):
                matches = sorted(path.parent.glob(path.name + "*.csv"))
                found.extend(rel(match) for match in matches)
        self.output_files = found

    def _result_summary_text(self, status: str, error: dict[str, Any] | None) -> str:
        lines: list[str] = []
        lines.append("=" * 78)
        lines.append(f"ACTIVITY {self.activity.number} - EXECUTION RESULTS")
        lines.append("=" * 78)
        lines.append(f"activity        : {self.activity.title}")
        lines.append(f"technology      : {self.activity.technology}")
        lines.append(f"execution mode  : {self.mode}")
        lines.append(f"engine          : {self.engine or 'n/a'}")
        lines.append(f"status          : {status}")
        lines.append(f"run id          : {self.run_id}")
        lines.append(f"started         : {self.started_at}")
        lines.append(f"finished        : {now_iso()}")
        lines.append(f"duration        : {(time.perf_counter() - self._started_perf):.2f}s")
        lines.append(f"evidence        : {rel(self.run_dir)}")
        if self.mode_detail:
            lines.append(f"mode detail     : {self.mode_detail}")
        lines.append("")
        lines.append("-" * 78)
        lines.append("VALIDATION CHECKS")
        lines.append("-" * 78)
        lines.append(self._format_checks())
        if self.metrics:
            lines.append("")
            lines.append("-" * 78)
            lines.append("ACTUAL METRICS")
            lines.append("-" * 78)
            for key, value in self.metrics.items():
                lines.append(f"  {key:<26} {value}")
        lines.append("")
        lines.append("-" * 78)
        lines.append("OUTPUT FILES")
        lines.append("-" * 78)
        if self.output_files:
            for path in self.output_files:
                lines.append(f"  {path}")
        else:
            lines.append("  (none found)")
        lines.append("")
        lines.append("-" * 78)
        lines.append("SCREENSHOTS")
        lines.append("-" * 78)
        if self.screenshots:
            for path in self.screenshots:
                lines.append(f"  {path}")
        else:
            lines.append(f"  not captured: {self.screenshot_note or self.terminal_note}")

        if error:
            lines.append("")
            lines.append("-" * 78)
            lines.append("FAILURE DETAILS")
            lines.append("-" * 78)
            lines.append(f"  message   : {error.get('message', '')}")
            lines.append(f"  step      : {error.get('step', '')}")
            lines.append(f"  command   : {error.get('command', '')}")
            lines.append(f"  reason    : {error.get('reason', '')}")
            lines.append(f"  fix       : {error.get('suggestion', '')}")
            output = error.get("output", "")
            if output:
                lines.append("  output    :")
                for line in str(output).splitlines()[-40:]:
                    lines.append(f"    {line}")

        # Append every tabular result set in full.  This is the same renderer
        # used for the Terminal output, so no row is omitted from either place.
        if error is None and self.activity.result_file.exists():
            try:
                data = load_json(self.activity.result_file)
                lines.append("")
                lines.append("=" * 78)
                lines.append("COMPLETE TABULAR RESULTS (identical to Terminal output)")
                lines.append("=" * 78)
                lines.append(render_activity_tables(self.activity.number, data).rstrip())
            except Exception as exc:
                lines.append(f"  (complete tables unavailable: {exc})")

        return "\n".join(lines) + "\n"

    def write_result_evidence(self, status: str,
                              error: dict[str, Any] | None = None) -> None:
        self._collect_output_files()
        result_text = self._result_summary_text(status, error)
        (self.run_dir / "results.txt").write_text(result_text, encoding="utf-8")

        summary = {
            "activity_number": self.activity.number,
            "activity": self.activity.title,
            "technology": self.activity.technology,
            "mode": self.mode,
            "mode_class": mode_class(self.mode),
            "engine": self.engine,
            "mode_detail": self.mode_detail,
            "status": status,
            "exit_code": 0 if status == "COMPLETED" else 1,
            "run_id": self.run_id,
            "started_at": self.started_at,
            "finished_at": now_iso(),
            "duration_sec": round(time.perf_counter() - self._started_perf, 3),
            "run_dir": rel(self.run_dir),
            "terminal_window": {
                "id": self.terminal_wid,
                "source": self.terminal_source,
                "note": self.terminal_note,
            },
            "metrics": self.metrics,
            "checks": [check.as_dict() for check in self.checks],
            "check_summary": {
                "total": len(self.checks),
                "passed": sum(1 for c in self.checks if c.ok),
                "failed": sum(1 for c in self.checks if not c.ok),
            },
            "output_files": self.output_files,
            "screenshots": self.screenshots,
            "screenshot_note": self.screenshot_note or self.terminal_note,
            "error": error,
        }
        atomic_write_json(self.run_dir / "summary.json", summary)
        self._results_written = True

    def _copy_transcript(self) -> None:
        try:
            TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
            target = TRANSCRIPTS_DIR / f"activity_{self.activity.number}_{self.run_id}.txt"
            shutil.copy2(self.run_dir / "execution.log", target)
            latest = TRANSCRIPTS_DIR / f"latest_activity_{self.activity.number}.txt"
            if latest.is_symlink() or latest.exists():
                latest.unlink()
            latest.symlink_to(target.name)
        except OSError as exc:
            self.logger.write(f"  ! could not copy terminal transcript: {exc}")

    def _create_latest_symlink(self) -> None:
        try:
            LATEST_DIR.mkdir(parents=True, exist_ok=True)
            link = LATEST_DIR / self.activity.key
            if link.is_symlink() or link.exists():
                link.unlink()
            link.symlink_to(os.path.relpath(self.run_dir, LATEST_DIR),
                           target_is_directory=True)
        except OSError as exc:
            self.logger.write(f"  ! could not update latest evidence link: {exc}")

    def _update_central_status(self, outcome: RunOutcome) -> None:
        data: dict[str, Any]
        if STATUS_FILE.exists():
            try:
                existing = load_json(STATUS_FILE)
                data = existing if isinstance(existing, dict) else {}
            except (OSError, json.JSONDecodeError):
                data = {}
        else:
            data = {}
        data.setdefault("activities", {})
        data["updated_at"] = now_iso()
        data["activities"][str(self.activity.number)] = {
            "activity": self.activity.title,
            "short_title": self.activity.short_title,
            "technology": self.activity.technology,
            "mode": outcome.mode,
            "mode_class": mode_class(outcome.mode),
            "status": "COMPLETED" if outcome.success else "FAILED",
            "exit_code": outcome.exit_code,
            "started_at": outcome.started_at,
            "finished_at": outcome.finished_at,
            "duration_sec": round(outcome.duration_sec, 3),
            "run_id": outcome.run_id,
            "run_dir": rel(outcome.run_dir),
            "metrics": outcome.metrics,
            "checks": {
                "total": len(outcome.checks),
                "passed": sum(1 for c in outcome.checks if c.ok),
                "failed": sum(1 for c in outcome.checks if not c.ok),
            },
            "screenshots": len(outcome.screenshots),
            "screenshot_note": outcome.screenshot_note,
            "error": outcome.error,
        }
        atomic_write_json(STATUS_FILE, data)

    # --------------------------------------------------------------- success
    def _success_metric_lines(self) -> list[tuple[str, str]]:
        m = self.metrics
        if self.activity.number == 1:
            return [
                ("Queries executed", f"{m.get('queries')}"),
                ("Records processed", f"{m.get('orders'):,} orders + {m.get('customers'):,} customers"
                 if isinstance(m.get("orders"), int) else str(m.get("orders"))),
                ("Result rows", f"{m.get('result_rows')}"),
                ("Failures", f"{m.get('failures')}"),
            ]
        if self.activity.number == 2:
            return [
                ("Events produced", f"{m.get('events_produced'):,}"
                 if isinstance(m.get("events_produced"), int) else str(m.get("events_produced"))),
                ("Events consumed", f"{m.get('events_consumed'):,}"
                 if isinstance(m.get("events_consumed"), int) else str(m.get("events_consumed"))),
                ("60s windows", f"{m.get('windows')}"),
                ("Incidents", f"{m.get('incidents')}"),
                ("Kafka topic", f"{m.get('topic')}"),
                ("Failures", "0"),
            ]
        if self.activity.number == 3:
            return [
                ("Records processed", f"{m.get('events_processed'):,}"
                 if isinstance(m.get("events_processed"), int) else str(m.get("events_processed"))),
                ("Windows fired", f"{m.get('windows')}"),
                ("Alerts", f"{m.get('alerts')}"),
                ("Episodes", f"{m.get('episodes')}"),
                ("Failures", "0"),
            ]
        if self.activity.number == 4:
            return [
                ("Products inserted", f"{m.get('products_inserted')}"),
                ("Live collection documents", f"{m.get('live_documents')}"),
                ("Aggregation pipelines", f"{m.get('aggregations')}"),
                ("Indexes created", f"{m.get('indexes')}"),
                ("Failures", "0"),
            ]
        return [
            ("Log lines processed", f"{m.get('log_lines'):,}"
             if isinstance(m.get("log_lines"), int) else str(m.get("log_lines"))),
            ("Intermediate pairs", f"{m.get('intermediate_pairs'):,}"
             if isinstance(m.get("intermediate_pairs"), int) else str(m.get("intermediate_pairs"))),
            ("Anomalies", f"{m.get('anomalies')}"),
            ("Map workers", f"{m.get('mappers')}"),
            ("Failures", "0"),
        ]

    def print_success(self, outcome: RunOutcome) -> None:
        self.logger.write("")
        self.logger.rule("=")
        self.logger.write(f"ACTIVITY {self.activity.number} COMPLETED SUCCESSFULLY")
        self.logger.rule("=")
        self.logger.write(f"Technology        : {self.activity.technology}")
        self.logger.write(f"Execution mode    : {self.mode} ({mode_class(self.mode)})")
        if self.engine:
            self.logger.write(f"Engine            : {self.engine}")
        for label, value in self._success_metric_lines():
            self.logger.write(f"{label:<18}: {value}")
        self.logger.write(f"Execution duration: {outcome.duration_sec:.2f}s")
        self.logger.write(f"Evidence directory: {rel(self.run_dir)}")
        self.logger.write("Output files      :")
        for path in self.output_files:
            self.logger.write(f"  - {path}")
        if self.screenshots:
            self.logger.write(f"Screenshots       : {len(self.screenshots)} saved in "
                              f"{rel(self.shots_dir)}")
            for path in self.screenshots:
                self.logger.write(f"  - {path}")
        else:
            self.logger.write(f"Screenshots       : not captured - "
                              f"{self.screenshot_note or self.terminal_note}")
        self.logger.write("Final status      : SUCCESS (exit code 0)")
        self.logger.rule("=")

    def print_failure(self, error: ActivityFailure) -> None:
        self.logger.write("")
        self.logger.rule("=")
        self.logger.write(f"ACTIVITY {self.activity.number} FAILED")
        self.logger.rule("=")
        self.logger.write(f"Failed at step    : {error.step or self.current_step}")
        self.logger.write(f"Failed command    : {error.command or '(none)'}")
        self.logger.write(f"Error message     : {error.message}")
        if error.output:
            self.logger.write("Command output    :")
            for line in error.output.splitlines()[-40:]:
                self.logger.write(f"  {line}")
        self.logger.write(f"Likely reason     : {error.reason or 'unknown'}")
        self.logger.write(f"Suggested fix     : {error.suggestion or 'inspect the log and re-run'}")
        self.logger.write(f"Evidence directory: {rel(self.run_dir)}")
        self.logger.write(f"Final status      : FAILED (exit code {1})")
        self.logger.rule("=")

    # --------------------------------------------------------------- orchestrate
    def run(self) -> RunOutcome:
        outcome = RunOutcome(
            activity=self.activity,
            run_id=self.run_id,
            run_dir=self.run_dir,
            started_at=self.started_at,
            terminal_window_id=self.terminal_wid,
        )
        self.current_step = "initialisation"
        try:
            self.logger.rule("=")
            self.logger.write(f"BIG DATA SYSTEMS - ACTIVITY {self.activity.number}")
            self.logger.rule("=")
            self.logger.write(f"Activity  : {self.activity.title}")
            self.logger.write(f"Started   : {self.started_at}")
            self.logger.write("")
            self._archive_previous_results()

            self.step(1); self.check_dependencies(); self.shot("01_dependencies")
            self.step(2); self.check_environment(); self.shot("02_environment")
            self.step(3); self.start_services(); self.shot("03_services")
            self.step(4); self.prepare_datasets(); self.shot("04_dataset_preparation")
            self.step(5); self.execute_workload(); self.shot("05_execution")
            self.step(6); self.validate(); self.shot("06_validation")
            self.step(7); self.write_result_evidence("COMPLETED"); self.shot("07_results")

            self.step(8)
            outcome.success = True
            outcome.exit_code = 0
            outcome.finished_at = now_iso()
            outcome.duration_sec = time.perf_counter() - self._started_perf
            outcome.mode = self.mode
            outcome.engine = self.engine
            outcome.mode_detail = self.mode_detail
            outcome.metrics = dict(self.metrics)
            outcome.checks = list(self.checks)
            outcome.output_files = list(self.output_files)
            outcome.screenshots = list(self.screenshots)
            outcome.screenshot_note = self.screenshot_note or self.terminal_note

            (self.run_dir / ".status").write_text("0\n", encoding="utf-8")
            (self.run_dir / ".done").touch()
            self._update_central_status(outcome)
            self._copy_transcript()
            self._create_latest_symlink()
            self.logger.write("  status=COMPLETED  .status=0  .done=created")
            self.print_success(outcome)
            self.shot("08_success")
            # The screenshot may add one final evidence pointer.
            if self.screenshots:
                outcome.screenshots = list(self.screenshots)
                self._update_central_status(outcome)
            return outcome

        except ActivityFailure as exc:
            outcome.success = False
            outcome.exit_code = 1
            outcome.finished_at = now_iso()
            outcome.duration_sec = time.perf_counter() - self._started_perf
            outcome.mode = self.mode
            outcome.engine = self.engine
            outcome.mode_detail = self.mode_detail
            outcome.metrics = dict(self.metrics)
            outcome.checks = list(self.checks)
            outcome.screenshots = list(self.screenshots)
            outcome.screenshot_note = self.screenshot_note or self.terminal_note
            outcome.error = {
                "message": exc.message,
                "step": exc.step or self.current_step,
                "command": exc.command,
                "output": exc.output,
                "reason": exc.reason,
                "suggestion": exc.suggestion,
            }
            self.shot("failure")
            try:
                self.write_result_evidence("FAILED", outcome.error)
            except Exception as evidence_exc:
                self.logger.write(f"  ! could not write failure evidence: {evidence_exc}")
            (self.run_dir / ".status").write_text("1\n", encoding="utf-8")
            done = self.run_dir / ".done"
            if done.exists():
                done.unlink()
            outcome.output_files = list(self.output_files)
            outcome.screenshots = list(self.screenshots)
            self._update_central_status(outcome)
            self._copy_transcript()
            self._create_latest_symlink()
            self.print_failure(exc)
            return outcome

        except Exception as exc:  # unexpected bug must still fail honestly
            failure = ActivityFailure(
                f"unexpected runner error: {type(exc).__name__}: {exc}",
                step=self.current_step,
                command=None,
                reason="an unexpected exception occurred inside the execution runner",
                suggestion="Inspect execution.log; if the bug is in the runner, report it "
                           "with the log rather than marking the activity successful.",
            )
            outcome.success = False
            outcome.exit_code = 1
            outcome.finished_at = now_iso()
            outcome.duration_sec = time.perf_counter() - self._started_perf
            outcome.mode = self.mode
            outcome.metrics = dict(self.metrics)
            outcome.checks = list(self.checks)
            outcome.error = {
                "message": failure.message,
                "step": failure.step,
                "command": failure.command,
                "output": "",
                "reason": failure.reason,
                "suggestion": failure.suggestion,
            }
            try:
                self.write_result_evidence("FAILED", outcome.error)
            except Exception:
                pass
            (self.run_dir / ".status").write_text("1\n", encoding="utf-8")
            done = self.run_dir / ".done"
            if done.exists():
                done.unlink()
            self._update_central_status(outcome)
            self.print_failure(failure)
            return outcome

        finally:
            self.logger.close()


# ---------------------------------------------------------------------------
# Commands: status / help / batch summaries
# ---------------------------------------------------------------------------
def _fallback_result_mode(activity: Activity) -> str:
    try:
        if activity.result_file.exists():
            data = load_json(activity.result_file)
            if isinstance(data, dict):
                return str(data.get("mode", "-"))
    except Exception:
        pass
    return "-"


def _legacy_status(activity: Activity) -> tuple[str, str]:
    directory = LEGACY_DEMO_DIR / activity.key
    status_file = directory / ".status"
    done_file = directory / ".done"
    if status_file.exists():
        try:
            code = status_file.read_text(encoding="utf-8").strip()
        except OSError:
            code = ""
        if code == "0" and done_file.exists():
            return "LEGACY COMPLETED", "0"
        if code:
            return "LEGACY FAILED", code or "1"
    return "NEVER RUN", "-"


def print_status() -> int:
    data: dict[str, Any] = {}
    if STATUS_FILE.exists():
        try:
            loaded = load_json(STATUS_FILE)
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            data = {}

    print("=" * 108)
    print("BIG DATA SYSTEMS - EXECUTION STATUS")
    print("=" * 108)
    print(f"Updated: {data.get('updated_at', 'never')}")
    print(f"Status file: {rel(STATUS_FILE)}")
    print()
    headers = ["#", "Activity", "Class", "Mode", "Latest Status", "Exit", "Duration", "Finished", "Run"]
    rows: list[list[str]] = []
    latest_paths: list[tuple[int, str]] = []
    any_record = False
    for number in sorted(ACTIVITIES):
        activity = ACTIVITIES[number]
        record = (data.get("activities", {}) or {}).get(str(number))
        if isinstance(record, dict):
            any_record = True
            status = str(record.get("status", "UNKNOWN"))
            exit_code = str(record.get("exit_code", "-"))
            duration = record.get("duration_sec")
            duration_text = f"{duration:.2f}s" if isinstance(duration, (int, float)) else "-"
            finished = str(record.get("finished_at", "-"))
            if len(finished) >= 19:
                finished = finished[:19].replace("T", " ")
            mode = str(record.get("mode", "-"))
            run_id = str(record.get("run_id", "-"))
            run_dir = str(record.get("run_dir", ""))
            latest_paths.append((number, run_dir))
        else:
            mode = _fallback_result_mode(activity)
            status, exit_code = _legacy_status(activity)
            duration_text = "-"
            finished = "-"
            run_id = "-"
            latest_paths.append((number, f"{rel(LEGACY_DEMO_DIR / activity.key)} (legacy)"))
        rows.append([
            str(number),
            activity.short_title,
            mode_class(mode),
            mode,
            status,
            exit_code,
            duration_text,
            finished,
            run_id,
        ])

    widths = [max(len(str(row[i])) for row in ([headers] + rows)) for i in range(len(headers))]
    print("  ".join(str(headers[i]).ljust(widths[i]) for i in range(len(headers))))
    print("  ".join("-" * widths[i] for i in range(len(headers))))
    for row in rows:
        print("  ".join(str(row[i]).ljust(widths[i]) for i in range(len(row))))

    print()
    print("Latest evidence:")
    for number, path in latest_paths:
        print(f"  {number}: {path or 'not available'}")
    print()
    if not any_record:
        print("No runs from the new one-command runner yet. Legacy demo status is shown where available.")
    print("Legend: COMPLETED = new runner succeeded (exit 0, .done present);")
    print("        FAILED    = new runner failed (nonzero exit, no .done);")
    print("        NEVER RUN = no run recorded by either runner.")
    print("Evidence root:", rel(RUNS_DIR))
    return 0


def print_help() -> int:
    print("""BIG DATA SYSTEMS - ONE-COMMAND ACTIVITY RUNNER

Usage:
  ./run_activity.sh 1        Execute Activity 1 - Apache Hive / HiveQL
  ./run_activity.sh 2        Execute Activity 2 - Apache Kafka
  ./run_activity.sh 3        Execute Activity 3 - Apache Flink
  ./run_activity.sh 4        Execute Activity 4 - MongoDB
  ./run_activity.sh 5        Execute Activity 5 - Cloud Log Analytics
  ./run_activity.sh all      Execute activities 1..5 sequentially (stops on first failure)
  ./run_activity.sh status   Show the REAL/SIMULATED mode and latest status of all activities
  ./run_activity.sh help     Show this help

What each run does automatically:
  1. Checks dependencies and the environment
  2. Starts the required real service (Kafka / MongoDB) when needed
  3. Generates the activity's dataset
  4. Executes the existing activity program unchanged
  5. Validates the actual result against the project benchmarks
  6. Writes results.txt, summary.json, .status, .done and a full execution log
  7. Captures macOS Terminal screenshots when technically possible
  8. Updates the central status table

Expected benchmarks (actual values are always read from the result files):
  Activity 1: 9 HiveQL queries, 90 result rows, 0 failures
  Activity 2: 2,000 events, 100 60-second windows, 34 incidents (REAL Kafka)
  Activity 3: 12,000 records, 1,000 windows, 179 alerts, 8 episodes
  Activity 4: 300 products, 4 aggregation pipelines, 4 indexes (REAL MongoDB)
  Activity 5: 10,000 log lines, 105,735 intermediate pairs, 1 anomaly

Evidence:
  Every execution is preserved under a timestamped directory:
    evidence/execution_runs/<run-id>/<Activity>/
  The latest per-activity directory is linked from:
    evidence/latest/<Activity>/
  The status table is stored in:
    evidence/execution_status.json

Screenshots:
  No DEMO_WID is required. When run from Terminal.app, the runner detects the
  current window from the active tty and captures it with screencapture. If the
  terminal or Screen Recording permission is unavailable, screenshots are
  skipped with a clear note; the activity itself can still succeed.

Honesty:
  Activities 1, 3 and 5 are clearly labelled SIMULATED in-process engines.
  Activities 2 and 4 require and verify real Kafka/MongoDB services; the runner
  fails with a nonzero exit code if the real service is unavailable.
""")
    return 0


def _write_batch_summary(batch_dir: Path, run_id: str, outcomes: list[RunOutcome],
                         requested: str) -> None:
    lines = [
        "=" * 78,
        "BIG DATA SYSTEMS - BATCH EXECUTION SUMMARY",
        "=" * 78,
        f"run id   : {run_id}",
        f"requested: {requested}",
        f"finished : {now_iso()}",
        "",
    ]
    for outcome in outcomes:
        lines.append(
            f"Activity {outcome.activity.number}  "
            f"{outcome.activity.short_title:<24} "
            f"{'COMPLETED' if outcome.success else 'FAILED':<10} "
            f"exit={outcome.exit_code}  {outcome.duration_sec:6.2f}s  "
            f"mode={outcome.mode}"
        )
    if outcomes:
        success_count = sum(1 for outcome in outcomes if outcome.success)
        lines.append("")
        lines.append(f"Overall: {success_count}/{len(outcomes)} activities completed")
    (batch_dir / "batch_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def print_batch_summary(run_id: str, outcomes: list[RunOutcome], requested: str) -> None:
    print()
    print("=" * 40)
    print("BIG DATA SYSTEMS - EXECUTION SUMMARY")
    print("=" * 40)
    for outcome in outcomes:
        print(
            f"Activity {outcome.activity.number}  {outcome.activity.short_title:<24} "
            f"{'COMPLETED' if outcome.success else 'FAILED':<10} "
            f"exit={outcome.exit_code}  {outcome.duration_sec:6.2f}s  mode={outcome.mode}"
        )
    success_count = sum(1 for outcome in outcomes if outcome.success)
    print("-" * 40)
    print(f"Overall: {success_count}/{len(outcomes)} activities completed")
    print(f"Run ID : {run_id}")
    print(f"Evidence: {rel(RUNS_DIR / run_id)}")
    print("=" * 40)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv: list[str]) -> int:
    arg = argv[1] if len(argv) > 1 else "help"
    if arg in {"help", "-h", "--help"}:
        return print_help()
    if arg == "status":
        return print_status()
    if arg not in {"1", "2", "3", "4", "5", "all"}:
        print(f"ERROR: unknown command '{arg}'", file=sys.stderr)
        print("Usage: ./run_activity.sh <1|2|3|4|5|all|status|help>", file=sys.stderr)
        return 2

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S") + f"_{os.getpid()}"
    batch_dir = RUNS_DIR / run_id
    batch_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(batch_dir / "batch.json", {
        "run_id": run_id,
        "requested": arg,
        "started_at": now_iso(),
        "root": str(ROOT),
        "python": str(PYTHON),
        "platform": platform.platform(),
        "argv": argv,
    })

    numbers = list(ACTIVITIES) if arg == "all" else [int(arg)]
    outcomes: list[RunOutcome] = []
    for index, number in enumerate(numbers):
        if index:
            print()
            print("=" * 40)
            print(f"CONTINUING WITH ACTIVITY {number}")
            print("=" * 40)
        execution = ActivityExecution(ACTIVITIES[number], batch_dir, run_id)
        outcome = execution.run()
        outcomes.append(outcome)
        if not outcome.success:
            break

    _write_batch_summary(batch_dir, run_id, outcomes, arg)
    print_batch_summary(run_id, outcomes, arg)
    return 0 if outcomes and all(outcome.success for outcome in outcomes) and len(outcomes) == len(numbers) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
