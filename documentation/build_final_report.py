#!/usr/bin/env python3
"""Build the final Big Data Systems DOCX report from live result artefacts.

The builder reads the JSON files produced by the five activities, so every
number in the report comes from an executed run. It embeds the existing genuine
Terminal/desktop screenshots from screenshots/. A missing capture raises an
error rather than inserting a placeholder or fabricated image.

    python documentation/build_final_report.py

Output:
    documentation/Big_Data_Systems_Final_Report.docx
"""
from __future__ import annotations

import json
import re
import struct
import sys
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DOC_DIR = ROOT / "documentation"
OUT = DOC_DIR / "Big_Data_Systems_Final_Report.docx"

ACCENT = RGBColor(0x1F, 0x4E, 0x79)
MUTED = RGBColor(0x5A, 0x66, 0x72)
CODE_BG = "F2F4F7"

FIGURE = {"n": 0}

RESULT_PATHS = {
    "hive": "Activity_1_Hive/results/hive_results.json",
    "kafka": "Activity_2_Kafka/results/stream_results.json",
    "flink": "Activity_3_Flink/results/flink_results.json",
    "mongo": "Activity_4_MongoDB/results/product_catalogue_results.json",
    "cloud": "Activity_5_Cloud_Analytics/results/analytics_results.json",
}

SCREENSHOTS = {
    # Genuine captures made during the submitted Terminal and dashboard runs.
    # Keep these paths rather than requiring the user to recreate evidence
    # solely to satisfy a later naming convention.
    "hive": "screenshots/01_Hive.png",
    "kafka": "screenshots/02_Kafka.png",
    "flink": "screenshots/03_Flink.png",
    "mongo": "screenshots/04_MongoDB.png",
    "cloud": "screenshots/05_Cloud_Analytics.png",
    "dashboard": "screenshots/06_Dashboard.png",
}


# --------------------------------------------------------------------------- #
# generic helpers
# --------------------------------------------------------------------------- #
def load_json(rel_path: str) -> dict:
    path = ROOT / rel_path
    if not path.exists():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def g(data: dict, *keys, default=None):
    cur = data
    for key in keys:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def num(value, decimals: int = 0) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        return f"{value:,.{decimals}f}"
    return str(value)


def money(value) -> str:
    return "n/a" if value is None else f"€{num(value, 2)}"


def pct(value, decimals: int = 2) -> str:
    return "n/a" if value is None else f"{num(value, decimals)}%"


def count_map(mapping) -> str:
    if not isinstance(mapping, dict) or not mapping:
        return "n/a"
    return ", ".join(f"{key}: {num(val)}" for key, val in mapping.items())


def mode_label(mode: str) -> str:
    text = str(mode or "UNKNOWN")
    if text.startswith("REAL"):
        return f"REAL SERVICE — {text}"
    if text == "SIMULATED":
        return "SIMULATED — local implementation, not distributed execution"
    return text


def set_shading(element, fill: str) -> None:
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element.append(shd)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    set_shading(tc_pr, fill)


def repeat_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


# --------------------------------------------------------------------------- #
# document primitives
# --------------------------------------------------------------------------- #
def configure(doc: Document) -> None:
    section = doc.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.85)
    section.right_margin = Inches(0.85)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.12

    for style_name, size in (("Title", 26), ("Heading 1", 16),
                             ("Heading 2", 13), ("Heading 3", 11.5)):
        style = doc.styles[style_name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = ACCENT
        style.font.bold = True

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("Big Data Systems — Final Project Report   |   Page ")
    run.font.size = Pt(8)
    run.font.color.rgb = MUTED
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)


def heading(doc: Document, text: str, level: int = 1) -> None:
    doc.add_heading(text, level=level)


def body(doc: Document, text: str, italic: bool = False,
         size: float | None = None) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.italic = italic
    if size is not None:
        run.font.size = Pt(size)


def bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.add_run(text)


def numbered(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.space_after = Pt(3)
    p.add_run(text)


def code(doc: Document, text: str | list[str]) -> None:
    lines = text.splitlines() if isinstance(text, str) else list(text)
    if not lines:
        return
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.22)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p_pr = p._p.get_or_add_pPr()
        set_shading(p_pr, CODE_BG)
        run = p.add_run(line if line else " ")
        run.font.name = "Courier New"
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor(0x24, 0x29, 0x2F)


def table(doc: Document, headers: list[str], rows: list[list[str]],
          widths: list[float] | None = None) -> None:
    if not headers or not rows:
        return
    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = True

    hdr = tbl.rows[0]
    repeat_header(hdr)
    for idx, label in enumerate(headers):
        cell = hdr.cells[idx]
        cell.text = ""
        run = cell.paragraphs[0].add_run(str(label))
        run.bold = True
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade_cell(cell, "1F4E79")
        if widths:
            cell.width = Inches(widths[idx])

    for r_idx, row in enumerate(rows):
        cells = tbl.add_row().cells
        for c_idx, value in enumerate(row[: len(headers)]):
            cell = cells[c_idx]
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            run = p.add_run(str(value))
            run.font.size = Pt(9)
            if r_idx % 2 == 1:
                shade_cell(cell, "EEF3F8")
            if widths:
                cell.width = Inches(widths[c_idx])
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def kv_table(doc: Document, pairs: list[tuple[str, str]]) -> None:
    table(doc, ["Item", "Value"], [[k, v] for k, v in pairs], [2.1, 4.4])


def png_dimensions(path: Path) -> tuple[int, int] | None:
    try:
        with path.open("rb") as handle:
            header = handle.read(24)
        if len(header) >= 24 and header[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", header[16:24])
    except OSError:
        return None
    return None


def add_figure(doc: Document, caption: str, explanation: str,
               rel_paths: list[str]) -> bool:
    """Embed an existing genuine screenshot; fail if it is missing."""
    FIGURE["n"] += 1
    fig_no = FIGURE["n"]
    chosen: Path | None = None
    for rel in rel_paths:
        candidate = ROOT / rel
        if candidate.exists() and candidate.stat().st_size > 0:
            chosen = candidate
            break

    if chosen is None:
        raise FileNotFoundError(
            "Required genuine screenshot missing: " + " | ".join(rel_paths)
        )

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    dims = png_dimensions(chosen)
    if dims:
        width_px, height_px = dims
        width_in = min(6.3, 6.2 * width_px / max(height_px, 1))
    else:
        width_in = 6.3
    run.add_picture(str(chosen), width=Inches(width_in))
    source_note = f" Source: {chosen.relative_to(ROOT)}."

    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap_run = cap.add_run(f"Figure {fig_no}. {caption}")
    cap_run.bold = True
    cap_run.font.size = Pt(9)
    cap_run.font.color.rgb = ACCENT

    expl = doc.add_paragraph()
    expl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    expl_run = expl.add_run(explanation + source_note)
    expl_run.italic = True
    expl_run.font.size = Pt(8.5)
    expl_run.font.color.rgb = MUTED
    return True


def source_block(doc: Document, title: str, rel_path: str,
                 start_marker: str | None = None,
                 end_marker: str | None = None,
                 max_lines: int = 36) -> None:
    body(doc, title)
    path = ROOT / rel_path
    if not path.exists():
        code(doc, f"# source file not found: {rel_path}")
        return
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    start = 0
    if start_marker:
        for idx, line in enumerate(lines):
            if start_marker in line:
                start = idx
                break
    end = min(len(lines), start + max_lines)
    if end_marker:
        for idx in range(start + 1, len(lines)):
            if end_marker in lines[idx]:
                end = idx
                break
    snippet = lines[start:end]
    code(doc, f"# {rel_path}")
    code(doc, snippet)


# --------------------------------------------------------------------------- #
# report sections
# --------------------------------------------------------------------------- #
def cover(doc: Document, data: dict) -> None:
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("BIG DATA SYSTEMS")
    run.bold = True
    run.font.size = Pt(15)
    run.font.color.rgb = ACCENT

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Final Project Report")
    run.bold = True
    run.font.size = Pt(28)
    run.font.color.rgb = ACCENT

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Five Big-Data Activities with a Unified Results Dashboard")
    run.italic = True
    run.font.size = Pt(13)
    run.font.color.rgb = MUTED

    doc.add_paragraph()
    table(
        doc,
        ["Field", "Detail"],
        [
            ["Student", "Sanskar Metri"],
            ["USN", "1MS24CI106"],
            ["Department", "Computer Science and Engineering (AI & ML), Section B"],
            ["Institution", "M. S. Ramaiah Institute of Technology"],
            ["Course", "Big Data Systems (CI52)"],
            ["Report date", date.today().strftime("%d %B %Y")],
            ["Repository", "BigData_Systems_Project (GitHub)"],
            ["Activities", "Hive · Kafka · Flink · MongoDB · Cloud log analytics"],
            ["Execution evidence", "Result JSONs, run transcripts, Terminal screenshots, dashboard"],
        ],
        [1.7, 4.8],
    )

    body(doc, "This report distinguishes real service executions from clearly "
              "labelled local simulations. Every quantitative claim is generated "
              "from the JSON artefacts written by the activities themselves.",
         italic=True)
    doc.add_page_break()


def abstract_intro(doc: Document, data: dict) -> None:
    heading(doc, "Abstract")
    modes = [g(d, "mode", default="UNKNOWN") for d in data.values()]
    real_count = sum(1 for mode in modes if str(mode).startswith("REAL"))
    sim_count = len(modes) - real_count
    hive = data["hive"]
    kafka = data["kafka"]
    flink = data["flink"]
    mongo = data["mongo"]
    cloud = data["cloud"]

    body(doc,
         "This project implements, executes and verifies five independent big-data "
         "activities and exposes their outputs through a single FastAPI + React "
         "dashboard. The submitted runs comprise "
         f"{real_count} activities on real services and {sim_count} explicitly "
         "labelled local simulations. Activity 2 published and consumed "
         f"{num(g(kafka, 'producer', 'events_published'))} traffic events through "
         f"a real Kafka broker at {g(kafka, 'broker')}; Activity 4 performed a "
         "complete document-store workload against MongoDB "
         f"({g(mongo, 'engine')}). Activity 1 executed authentic HiveQL through a "
         "documented embedded SQL translation layer, Activity 3 emulated Flink "
         "event-time/watermark/keyed-state semantics in-process, and Activity 5 "
         "ran a local MapReduce-style map → shuffle → reduce pipeline. Each "
         "activity writes a machine-readable result file that records its mode, "
         "so simulated execution is never presented as distributed execution.")

    body(doc,
         f"Headline results: {g(hive, 'headline')}; {g(kafka, 'headline')}; "
         f"{g(flink, 'headline')}; {g(mongo, 'headline')}; and "
         f"{g(cloud, 'headline')}. Automated verification is described in "
         "Section 10, and genuine execution evidence appears in the Results "
         "sections as numbered figures.")

    body(doc, "Keywords: Apache Hive, HiveQL, Apache Kafka, Apache Flink, "
              "MongoDB, MapReduce, FastAPI, React, execution-mode disclosure.",
         italic=True)

    heading(doc, "1. Introduction")
    body(doc,
         "Big-data systems combine batch querying, message streaming, stateful "
         "event-time processing, document persistence and large-scale log "
         "analysis. This project builds one runnable implementation of each "
         "paradigm on a single macOS workstation, executes every workload, and "
         "unifies the results behind a web dashboard. The central design rule "
         "is honesty: where a full cluster was unavailable, the program still "
         "implements the relevant model faithfully but records SIMULATED in "
         "its result file and displays a simulation badge in the dashboard.")

    heading(doc, "2. Problem definition and objectives")
    body(doc,
         "The practical problem is to demonstrate five distinct big-data "
         "paradigms with reproducible datasets and auditable outputs, despite "
         "having only one laptop and a limited set of locally available "
         "services. The solution must also avoid the common academic failure "
         "mode of showing static diagrams without executing the code.")
    for text in [
        "Activity 1 — analyse supermarket sales with HiveQL-style external tables, joins, grouping and window functions.",
        "Activity 2 — decouple a traffic-event producer from a windowed consumer with a real Kafka topic.",
        "Activity 3 — process patient vitals with event-time tumbling windows, watermark firing and keyed alert state.",
        "Activity 4 — implement an e-commerce product catalogue with MongoDB CRUD, indexes and aggregation pipelines.",
        "Activity 5 — preprocess and analyse web-server logs with a map → shuffle → reduce pipeline and anomaly detection.",
        "Integration — publish all five results through a read API and a chart-based dashboard.",
        "Integrity — preserve datasets, source, execution transcripts, genuine screenshots, tests and this report.",
    ]:
        bullet(doc, text)


def technology_architecture(doc: Document) -> None:
    heading(doc, "3. Technology study")
    table(doc,
          ["Technology", "Role in this project", "Execution status"],
          [
              ["Apache Hive / HiveQL", "Batch SQL over external tables; analytical queries and directory export", "SIMULATED via documented HiveQL→SQL translation in DuckDB"],
              ["Apache Kafka", "Producer/consumer decoupling, topic, tumbling windows", "REAL Kafka broker in Docker"],
              ["Apache Flink", "Event time, watermarks, keyed windows, stateful alerts", "SIMULATED dataflow semantics; incomplete --real path disabled"],
              ["MongoDB", "Product documents, CRUD, validation, indexes, aggregations", "REAL MongoDB server"],
              ["MapReduce model", "Map, shuffle, reduce over web logs", "SIMULATED with local multiprocessing"],
              ["FastAPI + Uvicorn", "Read-only JSON API over result artefacts", "REAL local service"],
              ["React + Vite + Recharts", "Dashboard with charts, tables and mode banners", "REAL local application"],
              ["Docker Compose", "Runs Kafka and MongoDB services", "REAL local container runtime"],
          ],
          [1.5, 3.2, 1.8])

    heading(doc, "4. System architecture")
    body(doc,
         "Each activity is an independent program that owns its dataset and "
         "writes a versioned JSON result. The backend never computes activity "
         "logic; it only loads these files and serves them. This results-as-files "
         "contract keeps the modules independently runnable and makes every "
         "dashboard figure traceable to a file on disk.")
    code(doc, """
data/*.csv, generated streams and logs
            │
            ▼
Activity 1     Activity 2     Activity 3     Activity 4     Activity 5
 HiveQL         Kafka          Flink          MongoDB        MapReduce
   │              │              │              │              │
   └──────────────┴──────────────┴──────────────┴──────────────┘
                                  │
                                  ▼
                    results/*.json + CSV artefacts
                                  │
                                  ▼
                 FastAPI backend (/api/overview, /api/<activity>)
                                  │
                                  ▼
                 React + Recharts dashboard (mode badge per activity)
""")
    body(doc,
         "Docker Compose supplies the two real services used by the submitted "
         "runs: bdp-kafka on port 9092 and bdp-mongo on port 27017. Optional "
         "profiles exist for other engines, but the default demonstration does "
         "not depend on them. Full design notes are in documentation/architecture.md.")


def implementation_source(doc: Document) -> None:
    heading(doc, "5. Implementation")
    table(doc,
          ["Module", "Primary files", "Responsibility"],
          [
              ["Activity 1", "Activity_1_Hive/queries/sales_analysis.hql, src/hive_simulator.py", "HiveQL script, statement splitting, translation, execution, result export"],
              ["Activity 2", "Activity_2_Kafka/traffic_simulator.py, producer.py, consumer.py", "Event generation, broker publish, independent consume and windowing"],
              ["Activity 3", "Activity_3_Flink/patient_simulator.py, flink_processor.py", "Vitals stream, event-time windows, watermarks, alerts, episodes"],
              ["Activity 4", "Activity_4_MongoDB/models/product.py, product_catalogue.py", "Product schema, generator, CRUD, indexes, aggregations"],
              ["Activity 5", "Activity_5_Cloud_Analytics/generate_logs.py, log_processor.py, analytics.py", "Log generation, parsing, map/shuffle/reduce, anomalies"],
              ["Backend", "backend/main.py, services/loader.py, routers/*", "API routes, artefact loading, SPA fallback"],
              ["Frontend", "frontend/src/pages/*, charts/*", "Five activity pages plus overview"],
          ],
          [1.0, 2.8, 2.7])
    body(doc,
         "Audit correction: the original Activity 4 module handled patient "
         "records, which did not match the required E-Commerce Product "
         "Catalogue title. It is retained as a clearly labelled legacy module, "
         "while product_catalogue.py is now the primary Activity 4 workload. "
         "Similarly, incomplete --real Flink and --spark Cloud paths are "
         "disabled with explicit errors rather than allowed to emit misleading "
         "empty reports.")

    heading(doc, "6. Source code and key queries")
    body(doc, "6.1 HiveQL and translated SQL")
    hive = load_json(RESULT_PATHS["hive"])
    queries = {q.get("id"): q for q in g(hive, "queries", default=[]) if isinstance(q, dict)}
    for qid in ("Q1", "Q6", "Q8", "Q9"):
        q = queries.get(qid)
        if not q:
            continue
        body(doc, f"{qid}: {q.get('title', '')}")
        code(doc, str(q.get("sql", "")))
        body(doc, f"{qid} translated SQL executed by the local engine:", italic=True)
        code(doc, str(q.get("duckdb_sql", "")))

    body(doc, "6.2 Kafka real-broker publishing and window aggregation")
    source_block(doc, "Producer — cluster evidence and publish path",
                 "Activity_2_Kafka/producer.py",
                 start_marker="def cluster_evidence", end_marker="def main", max_lines=38)
    source_block(doc, "Consumer — independent aggregation",
                 "Activity_2_Kafka/consumer.py",
                 start_marker="def aggregate", end_marker="def write_csvs", max_lines=38)

    body(doc, "6.3 Flink event-time window firing and stateful alerts")
    source_block(doc, "Job — watermark-driven firing",
                 "Activity_3_Flink/flink_processor.py",
                 start_marker="def run_job", end_marker="def _aggregate_window", max_lines=48)
    source_block(doc, "Alert rule evaluation",
                 "Activity_3_Flink/flink_processor.py",
                 start_marker="def _evaluate_rules", end_marker="def build_episodes", max_lines=28)

    body(doc, "6.4 MongoDB product catalogue operations")
    source_block(doc, "Aggregation pipelines",
                 "Activity_4_MongoDB/product_catalogue.py",
                 start_marker="def run_aggregations", end_marker="def main", max_lines=40)

    body(doc, "6.5 Cloud analytics map, shuffle and reduce")
    source_block(doc, "Map phase",
                 "Activity_5_Cloud_Analytics/analytics.py",
                 start_marker="def map_chunk", end_marker="def shuffle_reduce", max_lines=30)
    source_block(doc, "Shuffle/reduce phase",
                 "Activity_5_Cloud_Analytics/analytics.py",
                 start_marker="def shuffle_reduce", end_marker="def run_mapreduce", max_lines=14)


def execution_procedure(doc: Document) -> None:
    heading(doc, "7. Execution procedure")
    body(doc, "Run all commands from the repository root with the virtual "
              "environment active. The complete copy/paste sequence is in "
              "DEMO_COMMANDS.md; the essential path is reproduced here.")
    code(doc, """
cd ~/Documents/BigData_Systems_Project
source .venv/bin/activate
python -m pip install -r requirements.txt
docker compose -f docker-compose.yml up -d kafka mongo

./run_activity.sh all                 # run and validate all five activities
./run_activity.sh status              # show mode and latest status

python -m pytest tests/ -v
python documentation/build_final_report.py
python documentation/build_final_pdf.py
""")
    body(doc,
         "The root ./run_activity.sh delegates to "
         "scripts/execution/run_activity.py, which checks dependencies, "
         "regenerates the deterministic dataset, runs the existing activity "
         "program unchanged, validates the benchmark, and writes a timestamped "
         "run directory under evidence/execution_runs/. The genuine PNG "
         "captures in screenshots/ were taken during the submitted Terminal and "
         "dashboard work and are embedded directly in this report; no recapture "
         "is required. documentation/MANUAL_SCREENSHOT_GUIDE.md records their "
         "provenance, and documentation/results.md records the verified values.")
    body(doc, "Dashboard startup:")
    code(doc, """
API_HOST=127.0.0.1 API_PORT=8000 python -m uvicorn backend.main:app \\
    --reload --host 127.0.0.1 --port 8000
# second terminal
cd frontend && npm run dev -- --host 127.0.0.1 --port 5173
""")


def result_section_hive(doc: Document, data: dict) -> None:
    d = data["hive"]
    queries = {q.get("id"): q for q in g(d, "queries", default=[]) if isinstance(q, dict)}
    top_cache = {}
    for qid, key in (("Q1", "category"), ("Q4", "region"), ("Q5", "payment_method"),
                     ("Q6", "customer_id"), ("Q7", "channel"), ("Q8", "segment")):
        rows = g(queries.get(qid, {}), "rows", default=[])
        if rows and isinstance(rows[0], dict):
            top_cache[qid] = rows[0]

    heading(doc, "8.1 Activity 1 — Apache Hive: Supermarket Sales Analysis", 2)
    body(doc, f"Execution mode: {mode_label(g(d, 'mode'))}. "
              f"{g(d, 'mode_detail', default='')}")
    kv_table(doc, [
        ("Engine", str(g(d, "engine", default="n/a"))),
        ("Source script", str(g(d, "source_file", default="n/a"))),
        ("Sales rows", num(g(d, "dataset", "sales_data", "rows"))),
        ("Customer dimension rows", num(g(d, "dataset", "customers_dim", "rows"))),
        ("Headline", str(g(d, "headline", default="n/a"))),
    ])
    table(doc, ["Metric", "Value"], [
        ["Statements parsed", num(g(d, "totals", "statements"))],
        ["DDL tables", num(g(d, "totals", "ddl_tables"))],
        ["Queries executed / failed", f"{num(g(d, 'totals', 'queries_executed'))} / {num(g(d, 'totals', 'queries_failed'))}"],
        ["Result rows captured", num(g(d, "totals", "result_rows"))],
        ["Total query time", f"{num(g(d, 'timings', 'total_queries_ms'), 2)} ms"],
        ["Slowest query", f"{num(g(d, 'timings', 'slowest_query_ms'), 2)} ms"],
    ], [3.1, 3.4])
    highlights = []
    if "Q1" in top_cache:
        r = top_cache["Q1"]
        highlights.append(["Q1 category revenue", f"{r.get('category')} — {money(r.get('revenue'))} ({num(r.get('orders'))} orders)"])
    if "Q4" in top_cache:
        r = top_cache["Q4"]
        highlights.append(["Q4 region revenue", f"{r.get('region')} — {money(r.get('revenue'))}"])
    if "Q5" in top_cache:
        r = top_cache["Q5"]
        highlights.append(["Q5 payment AOV", f"{r.get('payment_method')} — {money(r.get('avg_order_value'))}"])
    if "Q6" in top_cache:
        r = top_cache["Q6"]
        highlights.append(["Q6 loyal customer", f"{r.get('customer_id')} — {num(r.get('orders'))} orders, {money(r.get('total_spent'))}"])
    if "Q7" in top_cache:
        r = top_cache["Q7"]
        highlights.append(["Q7 channel", f"{r.get('channel')} — {money(r.get('revenue'))}"])
    if "Q8" in top_cache:
        r = top_cache["Q8"]
        highlights.append(["Q8 segment join", f"{r.get('segment')} — {money(r.get('revenue'))}"])
    table(doc, ["Query", "Leading result"], highlights, [2.0, 4.5])
    add_figure(doc,
               "Terminal output for Activity 1 — Hive supermarket sales analysis",
               "The capture should show the command, parsed statements, query timings and completion marker.",
               [SCREENSHOTS["hive"]])


def result_section_kafka(doc: Document, data: dict) -> None:
    d = data["kafka"]
    heading(doc, "8.2 Activity 2 — Apache Kafka: Real-Time Traffic Monitoring", 2)
    body(doc, f"Execution mode: {mode_label(g(d, 'mode'))}. "
              f"{g(d, 'mode_detail', default='')}")
    kv_table(doc, [
        ("Broker", str(g(d, "broker", default="n/a"))),
        ("Broker evidence", f"{g(d, 'broker_evidence', 'source', default='n/a')} · cluster {g(d, 'broker_evidence', 'cluster_id', default='n/a')}"),
        ("Topic", str(g(d, "topic", default="n/a"))),
        ("Window size", f"{num(g(d, 'consumer', 'window_seconds'))} seconds"),
        ("Headline", str(g(d, "headline", default="n/a"))),
    ])
    table(doc, ["Metric", "Value"], [
        ["Events published", f"{num(g(d, 'producer', 'events_published'))} in {num(g(d, 'producer', 'duration_sec'), 3)} s"],
        ["Publish throughput", f"{num(g(d, 'producer', 'throughput_events_per_sec'), 1)} events/s"],
        ["Events consumed", f"{num(g(d, 'consumer', 'events_consumed'))} in {num(g(d, 'consumer', 'duration_sec'), 3)} s"],
        ["Consume throughput", f"{num(g(d, 'consumer', 'throughput_events_per_sec'), 1)} events/s"],
        ["Tumbling windows", num(len(g(d, "windows", default=[])))],
        ["Keyed road segments", num(len(g(d, "segment_stats", default=[])))],
        ["Incidents detected", num(len(g(d, "incidents", default=[])))],
        ["Average / minimum speed", f"{num(g(d, 'overall', 'avg_speed_kmh'), 1)} / {num(g(d, 'overall', 'min_speed_kmh'), 1)} km/h"],
        ["Heavily congested share", pct(g(d, "overall", "congested_share") * 100 if isinstance(g(d, "overall", "congested_share"), (int, float)) else None)],
    ], [3.1, 3.4])
    segments = sorted(g(d, "segment_stats", default=[]),
                      key=lambda x: x.get("avg_speed_kmh", 999))[:3]
    table(doc, ["Slowest segment", "Avg speed", "Congestion share", "Incidents"],
          [[str(s.get("road_segment")), f"{num(s.get('avg_speed_kmh'), 1)} km/h",
            pct(s.get("congestion_ratio", 0) * 100), num(s.get("incidents"))]
           for s in segments], [2.3, 1.4, 1.5, 1.3])
    add_figure(doc,
               "Terminal output for Activity 2 — Kafka traffic stream",
               "The capture should show broker metadata, producer throughput, consumer window counts and incident detection.",
               [SCREENSHOTS["kafka"]])


def result_section_flink(doc: Document, data: dict) -> None:
    d = data["flink"]
    heading(doc, "8.3 Activity 3 — Apache Flink: Real-Time Patient Monitoring", 2)
    body(doc, f"Execution mode: {mode_label(g(d, 'mode'))}. "
              f"{g(d, 'mode_detail', default='')}")
    kv_table(doc, [
        ("Engine", str(g(d, "engine", default="n/a"))),
        ("Window", f"{g(d, 'window', 'type', default='n/a')}, {g(d, 'window', 'time_characteristic', default='n/a')}, {num(g(d, 'window', 'size_sec'))} s"),
        ("Headline", str(g(d, "headline", default="n/a"))),
    ])
    table(doc, ["Metric", "Value"], [
        ["Events processed", num(g(d, "stream", "events_processed"))],
        ["Patients / keyed streams", f"{num(g(d, 'stream', 'patients'))} / {num(g(d, 'stream', 'keyed_streams'))}"],
        ["Windows fired / pending", f"{num(g(d, 'stream', 'windows_fired'))} / {num(g(d, 'stream', 'windows_pending'))}"],
        ["Wall time", f"{num(g(d, 'timings', 'wall_time_ms'), 2)} ms"],
        ["Throughput", f"{num(g(d, 'timings', 'events_per_sec'), 1)} events/s"],
        ["Alerts", f"{num(len(g(d, 'alerts', default=[])))} ({num(g(d, 'severity_counts', 'warning'))} warning, {num(g(d, 'severity_counts', 'critical'))} critical)"],
        ["Clinical episodes", num(len(g(d, "episodes", default=[])))],
        ["Alert types", count_map(g(d, "alert_counts"))],
    ], [3.1, 3.4])
    episodes = g(d, "episodes", default=[])[:8]
    table(doc, ["Patient", "Type", "Severity", "Windows", "Peak"],
          [[str(e.get("patient_id")), str(e.get("type")), str(e.get("severity")),
            num(e.get("windows")), num(e.get("peak_value"), 1)]
           for e in episodes], [1.1, 1.6, 1.3, 1.2, 1.1])
    add_figure(doc,
               "Terminal output for Activity 3 — Flink patient monitoring simulation",
               "The capture should show event-time window firing, alert counts, episode detection and the SIMULATED mode disclosure.",
               [SCREENSHOTS["flink"]])


def result_section_mongo(doc: Document, data: dict) -> None:
    d = data["mongo"]
    heading(doc, "8.4 Activity 4 — MongoDB: E-Commerce Product Catalogue", 2)
    body(doc, f"Execution mode: {mode_label(g(d, 'mode'))}. "
              f"{g(d, 'mode_detail', default='')}")
    kv_table(doc, [
        ("Server", str(g(d, "engine", default="n/a"))),
        ("URI", str(g(d, "uri", default="n/a"))),
        ("Namespace", f"{g(d, 'database', default='n/a')}.{g(d, 'collection', default='n/a')}"),
        ("Headline", str(g(d, "headline", default="n/a"))),
    ])
    table(doc, ["Metric", "Value"], [
        ["Documents inserted", num(g(d, "operations", "create", "inserted"))],
        ["Validation-rejected generated documents", num(g(d, "operations", "create", "validation_rejected"))],
        ["Intentional bad-document errors", num(len(g(d, "operations", "create", "intentional_bad_document_errors", default=[])))],
        ["Active products", num(g(d, "operations", "read", "active_products"))],
        ["Documents read", num(g(d, "operations", "read", "documents_read"))],
        ["Documents modified", f"{num(g(d, 'operations', 'update', 'update_many_modified'))} via update_many, {num(g(d, 'operations', 'update', 'update_one_modified'))} via update_one"],
        ["Upserted ID", str(g(d, "operations", "update", "upserted_id", default="n/a"))],
        ["Deleted", f"{num(g(d, 'operations', 'delete', 'delete_one'))} one + {num(g(d, 'operations', 'delete', 'delete_many'))} many"],
        ["Indexes", ", ".join(g(d, "operations", "indexes", "created", default=[])) or "n/a"],
        ["Total indexes including _id_", num(g(d, "operations", "indexes", "total_including_id"))],
        ["Workload time", f"{num(g(d, 'timings', 'workload_ms'), 1)} ms"],
    ], [3.1, 3.4])
    aggregations = g(d, "aggregations", default={})
    agg_rows = []
    for key, label in (
        ("avg_price_and_reviews_by_category", "Average price by category"),
        ("inventory_by_brand", "Inventory by brand"),
        ("warehouse_distribution", "Warehouse distribution"),
        ("products_by_price_band", "Products by price band"),
    ):
        rows = g(aggregations, key, "rows", default=[])
        if rows and isinstance(rows[0], dict):
            first = rows[0]
            agg_rows.append([label, str(first.get("_id")),
                             f"{num(first.get('products'))} products, "
                             f"avg price {money(first.get('avg_price'))}, "
                             f"stock {num(first.get('stock'))}, "
                             f"avg rating {num(first.get('avg_rating'), 2)}"])
    table(doc, ["Aggregation pipeline", "Leading bucket", "Leading-row values"], agg_rows,
          [2.0, 1.4, 3.1])
    add_figure(doc,
               "Terminal output for Activity 4 — MongoDB e-commerce product catalogue",
               "The capture should show MongoDB server version, inserted product count, CRUD counts, index names and aggregation results.",
               [SCREENSHOTS["mongo"]])


def result_section_cloud(doc: Document, data: dict) -> None:
    d = data["cloud"]
    heading(doc, "8.5 Activity 5 — Cloud-Based Big Data Analytics: Server Log Analytics", 2)
    body(doc, f"Execution mode: {mode_label(g(d, 'mode'))}. "
              f"{g(d, 'mode_detail', default='')}")
    date_range = g(d, "dataset", "date_range", default=[])
    span = f"{date_range[0]} to {date_range[1]}" if len(date_range) >= 2 else "n/a"
    kv_table(doc, [
        ("Engine", str(g(d, "engine", default="n/a"))),
        ("Raw log", str(g(d, "dataset", "log_file", default="n/a"))),
        ("Parsed rows", num(g(d, "dataset", "rows"))),
        ("Date range", span),
        ("Headline", str(g(d, "headline", default="n/a"))),
    ])
    table(doc, ["Metric", "Value"], [
        ["Requests", num(g(d, "totals", "requests"))],
        ["Data served", f"{num(g(d, 'totals', 'gb_served'), 3)} GB ({num(g(d, 'totals', 'avg_response_bytes'), 0)} B avg)"],
        ["Unique IPs / URLs", f"{num(g(d, 'totals', 'unique_ips'))} / {num(g(d, 'totals', 'unique_urls'))}"],
        ["Errors", f"{num(g(d, 'totals', 'errors'))} ({pct(g(d, 'totals', 'error_rate_pct'))})"],
        ["Bot / API share", f"{pct(g(d, 'totals', 'bot_share_pct'))} / {pct(g(d, 'totals', 'api_share_pct'))}"],
        ["Mappers / input splits", f"{num(g(d, 'mapreduce', 'mappers'))} / {num(g(d, 'mapreduce', 'input_splits'))}"],
        ["Intermediate records", num(g(d, "mapreduce", "intermediate_records"))],
        ["Map phase", f"{num(g(d, 'mapreduce', 'map_ms'), 2)} ms"],
        ["Shuffle + reduce", f"{num(g(d, 'mapreduce', 'shuffle_reduce_ms'), 2)} ms"],
        ["Total wall time", f"{num(g(d, 'mapreduce', 'wall_time_ms'), 2)} ms ({num(g(d, 'mapreduce', 'records_per_sec'), 1)} records/s)"],
        ["Error peak", f"{g(d, 'error_peak', 'hour', default='n/a')} — {num(g(d, 'error_peak', 'errors'))} errors / {num(g(d, 'error_peak', 'requests'))} requests"],
    ], [3.1, 3.4])
    anomalies = g(d, "anomalies", default=[])
    anomaly_text = "; ".join(
        f"{a.get('ip')}: {num(a.get('failed_requests'))} failed of {num(a.get('total_requests'))} requests"
        for a in anomalies
    ) or "none"
    table(doc, ["Analysis output", "Result"], [
        ["Flagged anomalies", anomaly_text],
        ["Top page", ", ".join(
            f"{p.get('url')} ({num(p.get('hits'))} hits)" for p in g(d, "top_pages", default=[])[:3])],
        ["Status classes", count_map({c.get("class"): c.get("count") for c in g(d, "status_classes", default=[])} )],
    ], [2.0, 4.5])
    add_figure(doc,
               "Terminal output for Activity 5 — cloud-based server log analytics",
               "The capture should show preprocessing counts, MapReduce timings, KPIs, anomaly detection and the SIMULATED mode disclosure.",
               [SCREENSHOTS["cloud"]])


def dashboard_and_analysis(doc: Document, data: dict) -> None:
    heading(doc, "8.6 Unified dashboard result", 2)
    body(doc,
         "The FastAPI backend exposes /api/overview plus five activity endpoint "
         "families. The React frontend renders an overview and one page per "
         "activity, with charts, expandable tables and a mode banner. A missing "
         "result file produces a not_run state with the exact command needed to "
         "generate it, rather than an empty chart or a fabricated value.")
    add_figure(doc,
               "Running dashboard used for result presentation",
               "Capture the overview page with the browser address bar and at least one activity card visible; this is a desktop screenshot, not a Terminal transcript.",
               [SCREENSHOTS["dashboard"]])

    heading(doc, "9. Analysis and discussion")
    table(doc,
          ["Activity", "Mode", "Input volume", "Key output", "Measured work"],
          [
              ["Hive", str(g(data["hive"], "mode")),
               f"{num(g(data['hive'], 'dataset', 'sales_data', 'rows'))} sales + {num(g(data['hive'], 'dataset', 'customers_dim', 'rows'))} customer rows",
               f"{num(g(data['hive'], 'totals', 'result_rows'))} result rows",
               f"{num(g(data['hive'], 'timings', 'total_queries_ms'), 2)} ms"],
              ["Kafka", str(g(data["kafka"], "mode")),
               f"{num(g(data['kafka'], 'producer', 'events_published'))} events",
               f"{num(len(g(data['kafka'], 'windows', default=[])))} windows, {num(len(g(data['kafka'], 'incidents', default=[])))} incidents",
               f"{num(g(data['kafka'], 'producer', 'duration_sec'), 3)} s publish"],
              ["Flink", str(g(data["flink"], "mode")),
               f"{num(g(data['flink'], 'stream', 'events_processed'))} vitals",
               f"{num(len(g(data['flink'], 'alerts', default=[])))} alerts, {num(len(g(data['flink'], 'episodes', default=[])))} episodes",
               f"{num(g(data['flink'], 'timings', 'wall_time_ms'), 2)} ms"],
              ["MongoDB", str(g(data["mongo"], "mode")),
               f"{num(g(data['mongo'], 'operations', 'create', 'inserted'))} products",
               f"{num(len(g(data['mongo'], 'aggregations', default={})))} pipelines, {num(g(data['mongo'], 'operations', 'indexes', 'total_including_id'))} indexes",
               f"{num(g(data['mongo'], 'timings', 'workload_ms'), 1)} ms"],
              ["Cloud logs", str(g(data["cloud"], "mode")),
               f"{num(g(data['cloud'], 'dataset', 'rows'))} log lines",
               f"{num(g(data['cloud'], 'mapreduce', 'intermediate_records'))} intermediate pairs, {num(len(g(data['cloud'], 'anomalies', default=[])))} anomaly",
               f"{num(g(data['cloud'], 'mapreduce', 'wall_time_ms'), 2)} ms"],
          ],
          [0.9, 1.4, 1.5, 1.6, 1.1])

    body(doc, "Observations:")
    for text in [
        "Real broker I/O is visible in Kafka's publish/consume durations, while the in-process simulations complete in milliseconds.",
        "Windowing reduces thousands of events to a small number of aggregates without losing the keyed structure needed for alerting.",
        "MongoDB aggregation pipelines replace application-side loops with database-side grouping, sorting and bucketing; the created indexes support the corresponding filter patterns.",
        "Recording the execution mode in every result file and dashboard banner prevents simulated work from being mistaken for cluster execution.",
    ]:
        bullet(doc, text)

    body(doc, "Limitations:")
    for text in [
        "The simulated activities do not model cluster effects such as skew, network partitions, spill-to-disk or YARN scheduling.",
        "The Hive engine executes translated SQL; Hive-specific runtime plans, UDF jars and metastore locking are out of scope.",
        "Datasets are deterministic and synthetic so that the report numbers can be reproduced; they are not production traces.",
    ]:
        bullet(doc, text)

    body(doc, "Audit and integrity notes:")
    for text in [
        "The five activity titles in README.md and the corresponding Activity_* directories were treated as authoritative; the legacy patient-record module is retained only as optional code.",
        "Activity 4's original patient-record workload was replaced by the required product catalogue module and retained only as legacy code. Incomplete real-mode paths in Flink and Cloud were disabled with explicit errors.",
    ]:
        bullet(doc, text)

    heading(doc, "10. Testing and verification")
    report_path = ROOT / "tests" / "pytest_report.txt"
    summary = "pytest_report.txt not found"
    if report_path.exists():
        for line in report_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if "passed" in line and "warning" in line or "passed" in line and "error" not in line:
                summary = line.strip()
    code(doc, summary)
    body(doc,
         "The test suite covers activity pure functions, result-file invariants "
         "and API responses. Verification also included rebuilding the "
         "frontend, starting the API, checking the endpoint families and "
         "re-running all five activity runners. The captured Terminal evidence "
         "is listed in evidence/terminal_transcripts/, while the required "
         "PNG files are listed in Section 7 and embedded above when present.")

    heading(doc, "11. Conclusion")
    real_count = sum(1 for d in data.values() if str(g(d, "mode", default="")).startswith("REAL"))
    sim_count = len(data) - real_count
    body(doc,
         f"All five activities were implemented, executed and documented. The "
         f"submitted evidence records {real_count} activities on real services "
         f"and {sim_count} clearly labelled local simulations. The project "
         "demonstrates the core distributed-systems patterns — declarative "
         "batch querying, decoupled streaming, event-time stateful processing, "
         "document persistence and map/shuffle/reduce analytics — while keeping "
         "the boundary between real infrastructure and simulation explicit. "
         "The unified dashboard makes the results inspectable in one place, "
         "and the result JSONs make every reported figure reproducible.")


def references_and_appendix(doc: Document) -> None:
    doc.add_page_break()
    heading(doc, "12. References")
    ref_path = DOC_DIR / "References.md"
    if ref_path.exists():
        text = ref_path.read_text(encoding="utf-8")
        buffer: list[str] = []
        for line in text.splitlines() + [""]:
            match = re.match(r"^\s*(\d+)\.\s+(.*)$", line)
            if match:
                if buffer:
                    body(doc, " ".join(buffer))
                    buffer = []
                buffer.append(f"[{match.group(1)}] {match.group(2)}")
            elif buffer and line.strip():
                buffer.append(line.strip())
            elif buffer:
                body(doc, " ".join(buffer))
                buffer = []
    else:
        body(doc, "Reference list not found (documentation/References.md).")

    heading(doc, "Appendix A — Deliverables index")
    table(doc,
          ["Deliverable", "Location"],
          [
              ["Five activity modules", "Activity_1_Hive/ … Activity_5_Cloud_Analytics/"],
              ["Datasets and generated data", "Activity_1_Hive/data/, Activity_2_Kafka/data/, Activity_5_Cloud_Analytics/data/"],
              ["Execution results", "Activity_*/results/*.json and CSV exports"],
              ["Backend API", "backend/"],
              ["Dashboard frontend", "frontend/"],
              ["Automation scripts", "scripts/"],
              ["Terminal transcripts", "evidence/terminal_transcripts/"],
              ["Manual screenshot guide", "documentation/MANUAL_SCREENSHOT_GUIDE.md"],
              ["Submitted Terminal and dashboard captures", "screenshots/01_Hive.png … screenshots/06_Dashboard.png"],
              ["Demo commands", "DEMO_COMMANDS.md"],
              ["This report", "documentation/Big_Data_Systems_Final_Report.docx"],
          ],
          [2.2, 4.3])

    heading(doc, "Appendix B — Figure index")
    for fig_no in range(1, FIGURE["n"] + 1):
        body(doc, f"Figure {fig_no} — see caption at the point of use in the Results section.")

    transcript_appendices = [
        ("Hive sales analysis", "evidence/terminal_transcripts/activity_1_20261202_123235_32680.txt"),
        ("Kafka traffic monitoring", "evidence/terminal_transcripts/activity_2_20261202_122958_32619.txt"),
        ("Flink patient monitoring", "evidence/terminal_transcripts/activity_3_20261202_122014_32320.txt"),
        ("MongoDB product catalogue", "evidence/terminal_transcripts/activity_4_20261202_122014_32320.txt"),
        ("Cloud log analytics", "evidence/terminal_transcripts/activity_5_20261202_122317_32467.txt"),
    ]
    for label, path in transcript_appendices:
        doc.add_page_break()
        heading(doc, f"Appendix C — Execution transcript: {label}")
        body(doc,
             "The following excerpt is retained as text evidence alongside the "
             "corresponding Terminal capture in Section 8. It records the "
             "command path, execution mode and completion status of the submitted run.")
        source_block(doc, "Transcript excerpt", path, max_lines=30)

    source_appendices = [
        ("HiveQL external tables and analytical queries", "Activity_1_Hive/queries/sales_analysis.hql", 30),
        ("Kafka producer mode detection", "Activity_2_Kafka/producer.py", 34),
        ("Flink event time window and alert rules", "Activity_3_Flink/flink_processor.py", 34),
        ("MongoDB catalogue CRUD workload", "Activity_4_MongoDB/product_catalogue.py", 34),
        ("Cloud MapReduce style analytics pipeline", "Activity_5_Cloud_Analytics/analytics.py", 34),
    ]
    for label, path, line_count in source_appendices:
        doc.add_page_break()
        heading(doc, f"Appendix D — Selected source listing: {label}")
        body(doc,
             "This listing identifies the implementation submitted for this activity. "
             "It is included for auditability; the complete source remains in the "
             "project directory named in the listing.")
        source_block(doc, "Source excerpt", path, max_lines=line_count)

    extended_transcripts = [
        ("Hive sales analysis - extended excerpt", "evidence/terminal_transcripts/activity_1_20261202_123235_32680.txt", 52),
        ("Kafka traffic monitoring - extended excerpt", "evidence/terminal_transcripts/activity_2_20261202_122958_32619.txt", 52),
        ("Cloud log analytics - extended excerpt", "evidence/terminal_transcripts/activity_5_20261202_122317_32467.txt", 52),
    ]
    for label, path, line_count in extended_transcripts:
        doc.add_page_break()
        heading(doc, f"Appendix E — Execution transcript: {label}")
        body(doc,
             "This longer excerpt is copied from the saved Terminal transcript for the "
             "submitted run. It is included to show the command path, mode label and "
             "completion output without re-executing any activity.")
        source_block(doc, "Transcript excerpt", path, max_lines=line_count)

    extended_sources = [
        ("HiveQL analytical queries", "Activity_1_Hive/queries/sales_analysis.hql", 48),
        ("MongoDB product validation model", "Activity_4_MongoDB/models/product.py", 48),
        ("Backend artefact loader and routes", "backend/main.py", 48),
    ]
    for label, path, line_count in extended_sources:
        doc.add_page_break()
        heading(doc, f"Appendix F — Selected listing: {label}")
        body(doc,
             "This listing is copied from the existing project source. It is provided "
             "for auditability only; no source behaviour was changed for this report.")
        source_block(doc, "Source excerpt", path, max_lines=line_count)


# --------------------------------------------------------------------------- #
def main() -> int:
    data = {key: load_json(rel) for key, rel in RESULT_PATHS.items()}
    missing = [key for key, value in data.items() if not value]
    if missing:
        print(f"[build_final_report] warning: missing/empty result files: {', '.join(missing)}",
              file=sys.stderr)

    doc = Document()
    configure(doc)
    props = doc.core_properties
    props.title = "Big Data Systems — Final Project Report"
    props.subject = "Five big-data activities with a unified results dashboard"
    props.author = "Sanskar Metri (1MS24CI106)"

    cover(doc, data)
    abstract_intro(doc, data)
    technology_architecture(doc)
    implementation_source(doc)
    execution_procedure(doc)

    heading(doc, "8. Results")
    body(doc,
         "Each subsection reports values read directly from the corresponding "
         "activity result JSON and includes the matching genuine Terminal "
         "screenshot, embedded from screenshots/, as a numbered figure.")
    result_section_hive(doc, data)
    result_section_kafka(doc, data)
    result_section_flink(doc, data)
    result_section_mongo(doc, data)
    result_section_cloud(doc, data)
    dashboard_and_analysis(doc, data)
    references_and_appendix(doc)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)

    embedded = []
    missing_shots = []
    for label, rel in SCREENSHOTS.items():
        path = ROOT / rel
        (embedded if path.exists() and path.stat().st_size > 0 else missing_shots).append(label)
    print(f"[build_final_report] wrote {OUT} ({OUT.stat().st_size:,} bytes)")
    print(f"[build_final_report] figures: {FIGURE['n']}")
    if embedded:
        print(f"[build_final_report] screenshots embedded: {', '.join(embedded)}")
    if missing_shots:
        print(f"[build_final_report] screenshots pending: {', '.join(missing_shots)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
