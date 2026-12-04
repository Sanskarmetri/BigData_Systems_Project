"""
Activity 1 - HiveQL execution engine
=====================================

MODE: SIMULATED (clearly labelled) - the file `queries/sales_analysis.hql` is
authentic HiveQL; this harness translates it to standard SQL and executes it
with an embedded DuckDB engine so the activity runs on a MacBook without a
Hadoop/Hive cluster. Optional `--real` mode talks to a live HiveServer2 if you
supply HIVE_HOST (requires `pip install pyhive` and a running Hive container).

Usage:
    python3 src/hive_simulator.py                 # simulate with DuckDB
    python3 src/hive_simulator.py --real          # real HiveServer2 (HS2)
    python3 src/hive_simulator.py --hql path.hql  # custom script

Outputs:
    results/hive_results.json          full execution report
    results/<Qn>_<title>.csv           one CSV per query
    results/revenue_by_channel/000000_0.csv   INSERT OVERWRITE DIRECTORY output
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

ACTIVITY_DIR = Path(__file__).resolve().parent.parent
DEFAULT_HQL = ACTIVITY_DIR / "queries" / "sales_analysis.hql"
DATA_DIR = ACTIVITY_DIR / "data"
RESULTS_DIR = ACTIVITY_DIR / "results"

# Shared full-table renderer: every column and every row is printed, with no
# "... more rows" shorthand.  The runner uses the same renderer for results.txt.
FULL_OUTPUT_DIR = ACTIVITY_DIR.parent / "scripts" / "execution"
if str(FULL_OUTPUT_DIR) not in sys.path:
    sys.path.insert(0, str(FULL_OUTPUT_DIR))
from full_output import format_table  # noqa: E402

MODE = "SIMULATED"
MODE_DETAIL = (
    "HiveQL parsed and executed locally with the embedded DuckDB SQL engine "
    "(no Hadoop/Hive cluster involved). Same .hql file runs unchanged on a "
    "real HiveServer2 via --real."
)


# ---------------------------------------------------------------------------
# JSON helpers
# ---------------------------------------------------------------------------
def json_default(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value                              # keep numbers as numbers
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def slugify(text: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower())
    return text.strip("_")[:60] or "query"


# ---------------------------------------------------------------------------
# HiveQL statement splitting (quote- and comment-aware)
# ---------------------------------------------------------------------------
def split_statements(script: str) -> list[tuple[str, list[str]]]:
    """Return [(statement_sql, [preceding_comment_lines])]."""
    statements: list[tuple[str, list[str]]] = []
    sql_chars: list[str] = []
    comment_lines: list[str] = []
    in_single = in_double = False
    i, n = 0, len(script)

    def flush() -> None:
        stmt = "".join(sql_chars).strip()
        if stmt:
            statements.append((stmt, list(comment_lines)))
            comment_lines.clear()
        sql_chars.clear()

    while i < n:
        ch = script[i]
        nxt = script[i + 1] if i + 1 < n else ""

        if not in_single and not in_double:
            if ch == "-" and nxt == "-":                      # line comment
                j = script.find("\n", i)
                j = n if j == -1 else j
                text = script[i:j].strip()
                if not sql_chars:
                    comment_lines.append(text)
                else:
                    sql_chars.append(" " + text)
                i = j + 1
                continue
            if ch == "/" and nxt == "*":                      # block comment
                j = script.find("*/", i + 2)
                j = n if j == -1 else j + 2
                text = script[i:j]
                if not sql_chars:
                    comment_lines.append(text)
                else:
                    sql_chars.append(" " + text)
                i = j
                continue

        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double

        if ch == ";" and not in_single and not in_double:
            flush()
            i += 1
            continue

        if not sql_chars and ch.isspace():                    # skip leading ws
            i += 1
            continue

        sql_chars.append(ch)
        i += 1

    flush()
    return statements


QUERY_ID_RE = re.compile(r"^--\s*(Q\d+)\s*[:\-]\s*(.+)$", re.IGNORECASE)


def query_meta(comments: list[str], fallback_index: int) -> tuple[str, str]:
    """Extract 'Q1' / 'Revenue by category' from the comment block."""
    for line in comments:
        m = QUERY_ID_RE.match(line.strip())
        if m:
            return m.group(1).upper(), m.group(2).strip()
    for line in comments:
        clean = re.sub(r"^[-\s]+", "", line).strip()
        if clean and not clean.startswith("=") and len(clean) > 3:
            return f"P{fallback_index}", clean[:80]
    return f"P{fallback_index}", f"Statement {fallback_index}"


# ---------------------------------------------------------------------------
# HiveQL -> DuckDB translation
# ---------------------------------------------------------------------------
def to_duckdb(sql: str, databases: set[str]) -> str:
    """Translate Hive-specific syntax to portable ANSI SQL."""
    out = sql
    for db in sorted(databases, key=len, reverse=True):       # drop db qualifiers
        out = re.sub(rf"\b{re.escape(db)}\.", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\bAS\s+STRING\b", "AS VARCHAR", out, flags=re.IGNORECASE)
    out = re.sub(r"\bNVL\s*\(", "COALESCE(", out, flags=re.IGNORECASE)
    out = re.sub(r"\bCOALESCE\s*\(", "COALESCE(", out, flags=re.IGNORECASE)
    out = re.sub(r"\bFROM_UNIXTIME\s*\(", "to_timestamp(", out, flags=re.IGNORECASE)
    out = re.sub(r"\bUNIX_TIMESTAMP\s*\(", "epoch(", out, flags=re.IGNORECASE)
    out = re.sub(r"\bIF\s*\(", "if(", out, flags=re.IGNORECASE)
    out = out.replace(" <=> ", " IS NOT DISTINCT FROM ")
    return out


def parse_ddl_columns(stmt: str) -> list[str]:
    """Column names from a CREATE TABLE (...) definition."""
    m = re.search(
        r"\((.*?)\)\s*(?:ROW\s+FORMAT|STORED|LOCATION|TBLPROPERTIES|COMMENT|;|$)",
        stmt,
        re.IGNORECASE | re.DOTALL,
    )
    if not m:
        return []
    cols = []
    depth = 0
    current = ""
    for ch in m.group(1):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            cols.append(current)
            current = ""
        else:
            current += ch
    cols.append(current)
    names = []
    for col in cols:
        col = col.strip()
        if not col or col.startswith("--"):
            continue
        name = re.split(r"\s+", col)[0].strip('`"')
        if name.upper() not in {"PRIMARY", "FOREIGN", "UNIQUE", "CONSTRAINT"}:
            names.append(name)
    return names


def resolve_location(location: str, table: str) -> Path:
    """
    Map a Hive LOCATION to a local CSV:
    the final path segment becomes data/<segment>.csv
    (e.g. .../sales_db.db/sales_data -> data/sales_data.csv)
    """
    path = re.sub(r"\$\{[^}]*\}", "", location)
    path = re.sub(r"^(?:file|hdfs|s3a?)://", "", path, flags=re.IGNORECASE)
    base = path.rstrip("/").split("/")[-1] or table
    for candidate in (DATA_DIR / f"{base}.csv", DATA_DIR / f"{table}.csv"):
        if candidate.exists():
            return candidate
    return DATA_DIR / f"{base}.csv"


def detect_header(csv_path: Path, ddl_cols: list[str]) -> bool:
    """True when the first row matches the declared column names."""
    if not csv_path.exists():
        return False
    with csv_path.open("r", encoding="utf-8") as fh:
        first = fh.readline().strip()
    if not first:
        return False
    fields = [f.strip().strip('"').lower() for f in first.split(",")]
    ddl_lower = {c.lower() for c in ddl_cols}
    if ddl_lower and fields and set(fields) <= ddl_lower:
        return True
    return bool(ddl_cols) and fields and fields[0] == ddl_cols[0].lower()


# ---------------------------------------------------------------------------
# Execution runner
# ---------------------------------------------------------------------------
def first_keyword(stmt: str) -> str:
    """First meaningful keyword, skipping leading comment lines."""
    for line in stmt.splitlines():
        line = line.strip()
        if not line or line.startswith("--"):
            continue
        return line.split()[0].upper().rstrip(",;")
    return ""


def strip_leading_comments(stmt: str) -> str:
    lines = stmt.splitlines()
    while lines and (not lines[0].strip() or lines[0].strip().startswith("--")):
        lines.pop(0)
    return "\n".join(lines).strip()


def write_rows_csv(path: Path, columns: list[str], rows: list[tuple]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([json_default(v) for v in row])


class HiveQLRunner:
    """Executes a HiveQL script statement by statement."""

    def __init__(self, hql_path: Path, *, real: bool = False,
                 hive_host: str = "", hive_port: int = 10000) -> None:
        self.hql_path = Path(hql_path)
        self.real = real
        self.hive_host = hive_host
        self.hive_port = hive_port
        self.databases: set[str] = set()
        self.tables: dict[str, str] = {}
        self.queries: list[dict] = []
        self.skipped: list[dict] = []
        self.errors: list[dict] = []
        self._conn = None
        self._engine = ""

    # ------------------------------------------------------------------ setup
    def connect(self) -> None:
        if self.real:
            self._connect_real()
            return
        import duckdb

        self._conn = duckdb.connect(database=":memory:")
        self._engine = f"DuckDB {duckdb.__version__} (HiveQL translation)"

    def _connect_real(self) -> None:  # pragma: no cover - optional real cluster
        if not self.hive_host:
            sys.exit("--real requires HIVE_HOST (e.g. HIVE_HOST=localhost)")
        try:
            from pyhive import hive  # type: ignore
        except ImportError:
            sys.exit(
                "pyhive is not installed. Run: pip install 'pyhive[hive]' "
                "(plus hive.client.kerberos deps) to use --real mode."
            )
        self._conn = hive.Connection(
            host=self.hive_host, port=self.hive_port, username="hive"
        )
        self._engine = f"Apache Hive HiveServer2 @ {self.hive_host}:{self.hive_port}"

    def _execute(self, sql: str):
        cur = self._conn.execute(sql)
        if cur.description is None:
            return [], []
        columns = [d[0] for d in cur.description]
        rows = cur.fetchall() if self.real else cur.fetchall()
        return columns, rows

    # ------------------------------------------------------------- statements
    def run(self) -> "HiveQLRunner":
        script = self.hql_path.read_text(encoding="utf-8")
        statements = split_statements(script)
        self.connect()

        for index, (stmt, comments) in enumerate(statements, start=1):
            body = strip_leading_comments(stmt)
            keyword = first_keyword(body)
            try:
                if keyword in {"SET", "USE", "ADD", "RELOAD", "UNLOCK", "LOCK"}:
                    self.skipped.append(
                        {"statement": index, "type": keyword,
                         "reason": "cluster/session statement - not needed locally"}
                    )
                elif keyword == "CREATE" and re.search(r"\bDATABASE\b", body, re.I):
                    m = re.search(
                        r"CREATE\s+DATABASE(?:\s+IF\s+NOT\s+EXISTS)?\s+([\w`]+)",
                        body, re.I,
                    )
                    if m:
                        self.databases.add(m.group(1).strip("`"))
                    self.skipped.append(
                        {"statement": index, "type": "CREATE DATABASE",
                         "reason": "logical namespace (simulator uses flat tables)"}
                    )
                elif keyword == "CREATE" and re.search(r"\bTABLE\b", body, re.I):
                    self.create_table(body, index)
                elif keyword == "INSERT":
                    self.insert_overwrite(body, comments, index)
                elif keyword in {"SELECT", "WITH"}:
                    self.run_query(body, comments, index)
                elif keyword in {"SHOW", "DESCRIBE", "DESC", "EXPLAIN"}:
                    self.skipped.append(
                        {"statement": index, "type": keyword,
                         "reason": "metadata command - handled by the harness"}
                    )
                elif keyword == "DROP":
                    self.skipped.append(
                        {"statement": index, "type": "DROP",
                         "reason": "idempotent run - tables recreated each time"}
                    )
                else:
                    self.skipped.append(
                        {"statement": index, "type": keyword or "EMPTY",
                         "reason": "no action"}
                    )
            except Exception as exc:  # keep going: one bad query must not hide the rest
                self.errors.append(
                    {"statement": index, "type": keyword,
                     "sql": body[:500], "error": f"{type(exc).__name__}: {exc}"}
                )
        if not self.real and self._conn is not None:
            self._conn.close()
        return self

    # ------------------------------------------------------------------- DDL
    def create_table(self, stmt: str, index: int) -> None:
        name_m = re.search(
            r"CREATE\s+(?:EXTERNAL\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w`.]+)",
            stmt, re.I,
        )
        if not name_m:
            raise ValueError("cannot parse CREATE TABLE statement")
        table = name_m.group(1).split(".")[-1].strip("`")
        cols = parse_ddl_columns(stmt)
        loc_m = re.search(r"LOCATION\s+'([^']+)'", stmt, re.I)
        csv_path = resolve_location(loc_m.group(1), table) if loc_m else DATA_DIR / f"{table}.csv"
        if not csv_path.exists():
            raise FileNotFoundError(f"dataset for table '{table}' not found: {csv_path}")

        header = detect_header(csv_path, cols)
        if self.real:  # real Hive: let the DDL run as written
            self._execute(stmt)
        else:
            rel = str(csv_path).replace("'", "''")
            self._execute(
                f'CREATE OR REPLACE TABLE "{table}" AS '
                f"SELECT * FROM read_csv_auto('{rel}', header={str(header).lower()}, sample_size=-1)"
            )
            actual = [d[0] for d in self._conn.execute(f'DESCRIBE "{table}"').fetchall()]
            if cols and [c.lower() for c in cols] != [c.lower() for c in actual]:
                print(f"  ! column mismatch for {table}: ddl={cols} csv={actual}")

        self.tables[table] = str(csv_path)
        self.queries.append(
            {
                "id": f"D{index}",
                "title": f"CREATE EXTERNAL TABLE {table}",
                "kind": "ddl",
                "sql": strip_leading_comments(stmt),
                "duckdb_sql": "" if self.real else
                    f"-- external table -> read_csv_auto('{csv_path.name}', header={str(header).lower()})",
                "status": "ok",
                "execution_time_ms": 0.0,
                "row_count": 0,
                "columns": cols,
                "rows": [],
                "output_file": None,
            }
        )
        print(f"  + table {table:<16} <- {csv_path.relative_to(ACTIVITY_DIR)} ({header=})")

    # ------------------------------------------------------------- queries
    def run_query(self, stmt: str, comments: list[str], index: int) -> None:
        qid, title = query_meta(comments, index)
        translated = to_duckdb(stmt, self.databases)
        started = time.perf_counter()
        columns, rows = self._execute(translated)
        elapsed = (time.perf_counter() - started) * 1000

        csv_name = f"{qid}_{slugify(title)}.csv"
        write_rows_csv(RESULTS_DIR / csv_name, columns, rows)
        self.queries.append(
            {
                "id": qid,
                "title": title,
                "kind": "query",
                "sql": strip_leading_comments(stmt),
                "duckdb_sql": translated,
                "status": "ok",
                "execution_time_ms": round(elapsed, 3),
                "row_count": len(rows),
                "columns": columns,
                "rows": [[json_default(v) for v in row] for row in rows],
                "output_file": f"results/{csv_name}",
            }
        )
        print(f"  > {qid:<4} {title:<45} {len(rows):>5} rows  {elapsed:7.2f} ms")
        print(format_table(columns, rows, title=f"    {qid} - {title}"))

    def insert_overwrite(self, stmt: str, comments: list[str], index: int) -> None:
        m = re.match(
            r"INSERT\s+OVERWRITE\s+DIRECTORY\s+'([^']+)'(.*?)\bSELECT\b",
            stmt, re.I | re.DOTALL,
        )
        if not m:
            raise ValueError("cannot parse INSERT OVERWRITE DIRECTORY")
        out_dir = m.group(1).replace("${hiveconf:output_dir}", str(RESULTS_DIR))
        out_dir = re.sub(r"\$\{[^}]*\}", str(RESULTS_DIR), out_dir)
        select_sql = stmt[m.end() - len("SELECT"):].strip()
        select_sql = re.sub(r"^\s*ROW\s+FORMAT.*?$", "", select_sql,
                            flags=re.I | re.MULTILINE).strip()
        inner = select_sql[select_sql.upper().find("SELECT"):]
        qid, title = query_meta(comments, index)
        title = f"{title} (INSERT OVERWRITE DIRECTORY)"

        translated = to_duckdb(inner, self.databases)
        started = time.perf_counter()
        columns, rows = self._execute(translated)
        elapsed = (time.perf_counter() - started) * 1000

        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        rel_out = out_path.relative_to(ACTIVITY_DIR) if out_path.is_relative_to(ACTIVITY_DIR) else out_path
        write_rows_csv(out_path / "000000_0.csv", columns, rows)

        self.queries.append(
            {
                "id": qid,
                "title": title,
                "kind": "insert_overwrite_directory",
                "sql": strip_leading_comments(stmt),
                "duckdb_sql": translated,
                "status": "ok",
                "execution_time_ms": round(elapsed, 3),
                "row_count": len(rows),
                "columns": columns,
                "rows": [[json_default(v) for v in row] for row in rows],
                "output_file": f"{rel_out}/000000_0.csv",
            }
        )
        print(f"  > {qid:<4} {title:<45} {len(rows):>5} rows  -> {rel_out}/000000_0.csv")
        print(format_table(columns, rows, title=f"    {qid} - {title}"))

    # ---------------------------------------------------------------- report
    def report(self) -> dict:
        executed = [q for q in self.queries if q["kind"] in ("query", "insert_overwrite_directory")]
        ddl = [q for q in self.queries if q["kind"] == "ddl"]
        dataset_files = {}
        for name, path in self.tables.items():
            with Path(path).open("r", encoding="utf-8") as fh:
                rows = sum(1 for _ in fh) - 1
            dataset_files[name] = {"path": str(Path(path).relative_to(ACTIVITY_DIR.parent)),
                                   "rows": rows}

        mode = "REAL_HIVE" if self.real else MODE
        mode_detail = (
            f"Connected to HiveServer2 {self.hive_host}:{self.hive_port}"
            if self.real else MODE_DETAIL
        )
        return {
            "activity": "Activity 1 - Hive Sales Analysis",
            "mode": mode,
            "mode_detail": mode_detail,
            "engine": self._engine,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "source_file": str(self.hql_path.relative_to(ACTIVITY_DIR.parent))
            if self.hql_path.is_relative_to(ACTIVITY_DIR.parent) else str(self.hql_path),
            "dataset": dataset_files,
            "totals": {
                "statements": len(ddl) + len(executed) + len(self.skipped) + len(self.errors),
                "ddl_tables": len(ddl),
                "queries_executed": len(executed),
                "queries_failed": len(self.errors),
                "result_rows": sum(q["row_count"] for q in executed),
            },
            "queries": self.queries,
            "skipped_statements": self.skipped,
            "errors": self.errors,
            "timings": {
                "total_queries_ms": round(
                    sum(q["execution_time_ms"] for q in executed), 3
                ),
                "slowest_query_ms": round(
                    max((q["execution_time_ms"] for q in executed), default=0.0), 3
                ),
            },
            "headline": f"{len(executed)} HiveQL queries executed on {len(ddl)} tables",
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute the Activity 1 HiveQL script")
    parser.add_argument("--hql", default=str(DEFAULT_HQL), help="path to a .hql file")
    parser.add_argument("--real", action="store_true",
                        help="run against a real HiveServer2 (HIVE_HOST/HIVE_PORT)")
    parser.add_argument("--hive-host", default="", help="HiveServer2 host for --real")
    parser.add_argument("--hive-port", type=int, default=10000)
    args = parser.parse_args()

    if not DATA_DIR.exists() or not (DATA_DIR / "sales_data.csv").exists():
        print("[hive] dataset missing - generating it first ...")
        from generate_sales_data import main as generate

        generate()

    print("=" * 78)
    print("Activity 1 - Hive sales analysis")
    print(f"MODE: {'REAL HiveServer2' if args.real else MODE} | script: {Path(args.hql).name}")
    print("=" * 78)

    runner = HiveQLRunner(
        Path(args.hql), real=args.real,
        hive_host=args.hive_host or __import__("os").environ.get("HIVE_HOST", ""),
        hive_port=args.hive_port,
    ).run()
    report = runner.report()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS_DIR / "hive_results.json"
    with out_path.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False, default=json_default)
    with (RESULTS_DIR / "execution_log.txt").open("w", encoding="utf-8") as fh:
        fh.write(f"engine: {report['engine']}\nmode: {report['mode']}\n")
        for q in runner.queries:
            fh.write(f"{q['id']:<5} {q['status']:<4} {q['execution_time_ms']:>9.3f} ms  "
                     f"{q['title']}\n")
        for err in runner.errors:
            fh.write(f"ERROR {err['type']}: {err['error']}\n")

    print("-" * 78)
    print(f"queries executed : {report['totals']['queries_executed']}")
    print(f"result rows      : {report['totals']['result_rows']}")
    print(f"failed           : {report['totals']['queries_failed']}")
    print(f"report           : {out_path.relative_to(ACTIVITY_DIR.parent)}")
    print("=" * 78)
    return 1 if runner.errors else 0


if __name__ == "__main__":
    sys.exit(main())
