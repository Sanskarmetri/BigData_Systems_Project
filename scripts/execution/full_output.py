"""Full, untruncated tabular output for the five activities.

This module is the single source of table formatting used by:

* the activity programs when they print result sets to the Terminal, and
* ``scripts/execution/run_activity.py`` when it writes ``results.txt``.

No row or column is ever dropped.  Long values are wrapped onto continuation
lines and very large result sets are divided into blocks with a repeated
header, so complete output stays readable in a normal-width Terminal.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

TABLE_WIDTH = 120
MAX_COL_WIDTH = 36
MIN_COL_WIDTH = 6
INDEX_AFTER = 20          # add a row-number column above this many rows
REPEAT_HEADER_AFTER = 50  # repeat the header every N rows for large tables


# ---------------------------------------------------------------------------
# Value rendering: never truncate, never lose information
# ---------------------------------------------------------------------------
def _json_default(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def cell_text(value: Any) -> str:
    """Return the complete text of a value (nested values stay JSON)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=False, default=_json_default,
                          separators=(",", ":"))
    if isinstance(value, Decimal):
        return str(float(value))
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def wrap_text(text: str, width: int) -> list[str]:
    """Split text into lines of at most ``width`` without losing characters."""
    if not text:
        return [""]
    result: list[str] = []
    for physical in text.split("\n"):
        while len(physical) > width:
            cut = physical.rfind(" ", 0, width + 1)
            if cut <= 0:
                cut = width
            result.append(physical[:cut])
            physical = physical[cut:]
        result.append(physical)
    return result or [""]


# ---------------------------------------------------------------------------
# Table formatting
# ---------------------------------------------------------------------------
def _column_widths(headers: list[str], raw_rows: list[list[str]],
                   index_width: int) -> list[int]:
    natural: list[int] = []
    for pos, header in enumerate(headers):
        longest = max(
            [len(header)] +
            [len(part) for row in raw_rows for part in row[pos].split("\n")]
        )
        natural.append(min(max(longest, MIN_COL_WIDTH), MAX_COL_WIDTH))

    # Wide records (many columns) stay on one physical line each.  Squeezing a
    # 12-column table into 120 characters would wrap every value over several
    # lines and make the result harder, not easier, to read.
    if len(headers) > 8:
        return natural

    budget = TABLE_WIDTH - 3 * (len(headers) + 1) - 2
    if index_width:
        budget -= index_width + 3
    budget = max(budget, len(headers) * (MIN_COL_WIDTH + 3))

    # Shrink only the widest columns; long values wrap, they are not cut.
    while sum(natural) > budget:
        reducible = [i for i, width in enumerate(natural) if width > MIN_COL_WIDTH]
        if not reducible:
            break
        widest = max(reducible, key=lambda i: natural[i])
        natural[widest] -= 1
    return natural


def format_table(columns: list[Any], rows: list[Any], *, title: str = "") -> str:
    """Render a complete, aligned table.  All columns and all rows are shown."""
    headers = [str(column) for column in columns] or ["(no columns)"]
    raw_rows: list[list[str]] = []
    for row in rows:
        if isinstance(row, dict):
            raw_rows.append([cell_text(row.get(column)) for column in headers])
        else:
            values = list(row)
            raw_rows.append([cell_text(values[i]) if i < len(values) else ""
                             for i in range(len(headers))])

    index_width = len(str(len(raw_rows))) if len(raw_rows) > INDEX_AFTER else 0
    widths = _column_widths(headers, raw_rows, index_width)
    prefix_widths = ([index_width] if index_width else []) + widths
    header_cells = [wrap_text(header, width) for header, width in zip(headers, widths)]
    row_cells = [
        [wrap_text(text, width) for text, width in zip(row, widths)]
        for row in raw_rows
    ]

    def separator() -> str:
        parts = ["-" * (width + 2) for width in widths]
        if index_width:
            parts.insert(0, "-" * (index_width + 2))
        return "+" + "+".join(parts) + "+"

    def line(cells: list[list[str]], line_no: int, row_number: int | None = None) -> str:
        values = []
        if row_number is not None:
            # Show the row number once, on the first physical line only.
            values.append(
                str(row_number).rjust(index_width)
                if line_no == 0 else " " * index_width
            )
        for cells_for_column, width in zip(cells, widths):
            value = cells_for_column[line_no] if line_no < len(cells_for_column) else ""
            values.append(value.ljust(width))
        return "| " + " | ".join(values) + " |"

    output: list[str] = []
    if title:
        output.append(title)
    chunks = [raw_rows[i:i + REPEAT_HEADER_AFTER]
              for i in range(0, len(raw_rows), REPEAT_HEADER_AFTER)] or [[]]

    for chunk_index, chunk in enumerate(chunks):
        if chunk_index:
            output.append("")
        start = chunk_index * REPEAT_HEADER_AFTER
        output.append(separator())
        header_height = max(len(cells) for cells in header_cells)
        for line_no in range(header_height):
            values = [cells[line_no] if line_no < len(cells) else ""
                      for cells in header_cells]
            prefix = []
            if index_width:
                prefix = [("#".rjust(index_width) if line_no == 0
                           else " " * index_width)]
            output.append("| " + " | ".join(
                value.ljust(width) for value, width in zip(prefix + values,
                                                           prefix_widths)
            ) + " |")
        output.append(separator())
        for offset, _ in enumerate(chunk):
            cells = row_cells[start + offset]
            height = max(len(column) for column in cells)
            for line_no in range(height):
                output.append(line(cells, line_no, start + offset + 1 if index_width else None))
        output.append(separator())

    output.append(f"Complete result: {len(raw_rows)} row(s) - every row shown")
    return "\n".join(output)


# ---------------------------------------------------------------------------
# Result-file helpers (used by the runner for every activity)
# ---------------------------------------------------------------------------
def dict_rows(title: str, rows: list[dict]) -> tuple[str, list[str], list[list[Any]]]:
    """Convert a list of dictionaries to a table with all keys as columns."""
    columns: list[str] = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    return title, columns, [[row.get(key) for key in columns] for row in rows]


def tables_from_result(activity: int, doc: dict) -> list[tuple[str, list[str], list[list[Any]]]]:
    """Return every tabular result set in an activity's result document."""
    tables: list[tuple[str, list[str], list[list[Any]]]] = []

    if activity == 1:
        for query in doc.get("queries", []):
            if query.get("kind") not in {"query", "insert_overwrite_directory"}:
                continue
            tables.append((
                f"{query.get('id', 'Q?')} - {query.get('title', '')}",
                list(query.get("columns", [])),
                [list(row) for row in query.get("rows", [])],
            ))

    elif activity == 2:
        for key, title in (("windows", "60-SECOND TUMBLING WINDOWS"),
                           ("segment_stats", "ROAD SEGMENT STATISTICS"),
                           ("incidents", "TRAFFIC INCIDENTS")):
            rows = doc.get(key, [])
            if rows:
                tables.append(dict_rows(title, rows))

    elif activity == 3:
        for key, title in (("window_stats", "EVENT-TIME WINDOW STATISTICS"),
                           ("episodes", "CLINICAL EPISODES"),
                           ("alerts", "PATIENT ALERTS")):
            rows = doc.get(key, [])
            if rows:
                tables.append(dict_rows(title, rows))

    elif activity == 4:
        for name, payload in doc.get("aggregations", {}).items():
            rows = payload.get("rows", []) or []
            if rows:
                tables.append(dict_rows(f"AGGREGATION: {name}", rows))

    elif activity == 5:
        for key, title in (("status_distribution", "STATUS DISTRIBUTION"),
                           ("status_classes", "STATUS CLASSES"),
                           ("hourly_traffic", "HOURLY TRAFFIC"),
                           ("top_pages", "TOP PAGES"),
                           ("top_ips", "TOP IP ADDRESSES"),
                           ("user_agents", "USER AGENTS"),
                           ("asset_mix", "ASSET MIX"),
                           ("anomalies", "ANOMALIES")):
            rows = doc.get(key, [])
            if rows:
                tables.append(dict_rows(title, rows))

    return tables


def render_activity_tables(activity: int, doc: dict) -> str:
    """Render all tabular results of one activity as one complete report."""
    output = [
        "=" * TABLE_WIDTH,
        f"COMPLETE TABULAR RESULTS - ACTIVITY {activity} (no rows omitted)",
        "=" * TABLE_WIDTH,
    ]
    tables = tables_from_result(activity, doc)
    if not tables:
        output.append("(this activity produced no tabular result sets)")
    for title, columns, rows in tables:
        output.append("")
        output.append(format_table(columns, rows, title=title))
    return "\n".join(output) + "\n"
