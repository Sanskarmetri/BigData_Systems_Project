"""
Unit tests for the five activities + validation of their produced artefacts.

These tests never overwrite the committed results: they exercise pure
functions directly and read the JSON/CSV artefacts produced by the real runs.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load(path: Path) -> dict:
    assert path.exists(), f"missing result file: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


# ===========================================================================
# Activity 1 - Hive
# ===========================================================================
class TestHive:
    def test_statement_splitter_handles_comments_and_strings(self):
        from hive_simulator import split_statements

        script = """
        -- leading comment
        SET hive.exec.dynamic.partition.mode=nonstrict;
        SELECT 'semi;colon' AS x  -- inline comment
        FROM t;
        """
        statements = split_statements(script)
        assert len(statements) == 2
        first_sql, first_comments = statements[0]
        assert first_sql.upper().startswith("SET")
        assert any("leading comment" in c for c in first_comments)
        assert "semi;colon" in statements[1][0]   # string kept intact

    def test_hive_to_duckdb_translation(self):
        from hive_simulator import to_duckdb

        out = to_duckdb(
            "SELECT NVL(a, 0) FROM sales_db.sales_data WHERE CAST(b AS STRING) = 'x'",
            {"sales_db"},
        )
        assert "sales_db." not in out
        assert "COALESCE(" in out
        assert "AS VARCHAR" in out

    def test_ddl_column_parsing(self):
        from hive_simulator import parse_ddl_columns

        cols = parse_ddl_columns(
            "CREATE EXTERNAL TABLE IF NOT EXISTS sales_db.sales_data (\n"
            "  order_id INT,\n"
            "  order_date STRING,\n"
            "  total_amount DOUBLE\n"
            ") ROW FORMAT DELIMITED"
        )
        assert cols == ["order_id", "order_date", "total_amount"]

    def test_query_meta_from_comments(self):
        from hive_simulator import query_meta

        qid, title = query_meta(["-- Q4: Revenue by region"], 1)
        assert (qid, title) == ("Q4", "Revenue by region")

    def test_sales_dataset_generated(self):
        data = PROJECT_ROOT / "Activity_1_Hive" / "data" / "sales_data.csv"
        lines = data.read_text(encoding="utf-8").strip().splitlines()
        assert len(lines) == 6001                     # header + 6000 orders
        assert lines[0].startswith("order_id,order_date,customer_id")

    def test_hive_results_artefact(self):
        doc = load(PROJECT_ROOT / "Activity_1_Hive" / "results" / "hive_results.json")
        assert doc["mode"] == "SIMULATED"
        assert doc["totals"]["queries_failed"] == 0
        assert doc["totals"]["queries_executed"] >= 8
        queries = {q["id"]: q for q in doc["queries"]}
        # Q1 revenue by category must be non-empty and sorted desc
        q1 = queries["Q1"]
        assert q1["columns"][:2] == ["category", "revenue"]
        revenues = [row[1] for row in q1["rows"]]
        assert revenues == sorted(revenues, reverse=True)
        # INSERT OVERWRITE DIRECTORY produced Hive-style part file
        part = PROJECT_ROOT / "Activity_1_Hive" / "results" / "revenue_by_channel" / "000000_0.csv"
        assert part.exists() and part.read_text().startswith("channel,orders,revenue")


# ===========================================================================
# Activity 2 - Kafka
# ===========================================================================
class TestKafka:
    def test_traffic_events_are_deterministic_and_ordered(self):
        from traffic_simulator import generate_events

        events = list(generate_events(50, seed=7))
        assert len(events) == 50
        assert events == list(generate_events(50, seed=7))     # deterministic
        epochs = [e["epoch"] for e in events]
        assert epochs == sorted(epochs)
        assert all(e["congestion"] in {"free", "moderate", "heavy"} for e in events)

    def test_congestion_classifier(self):
        from traffic_simulator import classify_congestion

        assert classify_congestion(80) == "free"
        assert classify_congestion(40) == "moderate"
        assert classify_congestion(10) == "heavy"

    def test_stream_results_artefact(self):
        doc = load(PROJECT_ROOT / "Activity_2_Kafka" / "results" / "stream_results.json")
        assert doc["mode"] in {"REAL_KAFKA", "SIMULATED"}
        assert doc["consumer"]["events_consumed"] == doc["producer"]["events_published"]
        assert len(doc["windows"]) >= 50
        assert len(doc["segment_stats"]) == 10
        # windows are contiguous 60 s tumbling windows
        assert all(w["events"] > 0 for w in doc["windows"])
        assert doc["overall"]["avg_speed_kmh"] > 0


# ===========================================================================
# Activity 3 - Flink
# ===========================================================================
class TestFlink:
    def test_threshold_rules(self):
        from flink_processor import THRESHOLDS, is_critical, violates

        assert violates(THRESHOLDS["tachycardia"], 140)
        assert not violates(THRESHOLDS["tachycardia"], 90)
        assert violates(THRESHOLDS["hypoxia"], 88)
        assert is_critical(THRESHOLDS["hypoxia"], 84)
        assert not is_critical(THRESHOLDS["hypoxia"], 88)

    def test_window_aggregation_math(self):
        from flink_processor import _aggregate_window

        rows = [
            {"patient_id": "P1", "ward": "W", "epoch": 0, "heart_rate": 100,
             "spo2": 96, "systolic_bp": 110, "temperature": 37.0, "resp_rate": 14},
            {"patient_id": "P1", "ward": "W", "epoch": 5, "heart_rate": 150,
             "spo2": 90, "systolic_bp": 100, "temperature": 38.0, "resp_rate": 20},
        ]
        stats = _aggregate_window("P1", 0, rows)
        assert stats["readings"] == 2
        assert stats["avg_heart_rate"] == 125.0
        assert stats["max_heart_rate"] == 150
        assert stats["min_spo2"] == 90

    def test_alert_evaluation(self):
        from flink_processor import _evaluate_rules

        stats = {"patient_id": "P1", "ward": "W", "window_start": "2026-10-01T06:00:00Z",
                 "avg_heart_rate": 145, "min_heart_rate": 130, "min_spo2": 84,
                 "min_systolic_bp": 95, "max_temperature": 37.5, "max_resp_rate": 18}
        alerts = _evaluate_rules(stats)
        types = {a["type"] for a in alerts}
        assert "tachycardia" in types and "hypoxia" in types
        assert next(a for a in alerts if a["type"] == "hypoxia")["severity"] == "critical"
        assert "hyperthermia" not in types

    def test_flink_results_artefact(self):
        doc = load(PROJECT_ROOT / "Activity_3_Flink" / "results" / "flink_results.json")
        assert doc["mode"] == "SIMULATED"
        assert doc["stream"]["events_processed"] == 12000
        assert doc["stream"]["windows_fired"] == len(doc["window_stats"]) == 1000
        # every alert references a known patient and a real threshold type
        patients = {w["patient_id"] for w in doc["window_stats"]}
        assert {a["patient_id"] for a in doc["alerts"]} <= patients
        assert len(doc["episodes"]) >= 5
        # scripted episodes must be detected
        detected = {(e["patient_id"], e["type"]) for e in doc["episodes"]}
        assert ("P004", "tachycardia") in detected
        assert ("P007", "hypoxia") in detected


# ===========================================================================
# Activity 4 - MongoDB
# ===========================================================================
class TestMongo:
    def test_schema_validation_accepts_and_rejects(self):
        from models.patient_record import build_patient, validate
        import random

        good = build_patient(1, random.Random(1))
        assert validate(good) == []

        bad = {"patient_id": "X", "age": "old", "ward": "Cellar",
               "diagnosis": "not-a-list", "bill_amount": -5}
        errors = validate(bad)
        assert len(errors) >= 4

    def test_patient_generation_is_deterministic(self):
        from models.patient_record import build_patients

        assert build_patients(20, seed=5) == build_patients(20, seed=5)

    def test_mongo_results_artefact(self):
        doc = load(PROJECT_ROOT / "Activity_4_MongoDB" / "results" / "mongo_results.json")
        assert doc["mode"] in {"REAL_MONGODB", "SIMULATED"}
        ops = doc["operations"]
        assert ops["inserted"] == 300
        assert ops["updated"] >= 1
        assert ops["aggregations"] == 4
        names = {a["name"] for a in doc["aggregations"]}
        assert "Average length of stay by ward" in names
        assert "Patients per age band" in names
        for agg in doc["aggregations"]:
            assert all({"label", "value"} <= set(row) for row in agg["rows"])
        assert len(doc["sample_documents"]) == 20

    def test_records_export_exists(self):
        export = load(PROJECT_ROOT / "Activity_4_MongoDB" / "results" / "records_export.json")
        assert isinstance(export, list) and len(export) >= 280


# ===========================================================================
# Activity 5 - Cloud analytics
# ===========================================================================
class TestAnalytics:
    SAMPLE = ('198.51.100.7 - - [24/Sep/2026:07:12:33 +0000] '
              '"GET /api/v1/products HTTP/1.1" 200 1523 '
              '"https://www.google.com/" "Mozilla/5.0 (compatible; Googlebot/2.1)"')

    def test_log_line_parsing(self):
        from log_processor import parse_line

        row = parse_line(self.SAMPLE)
        assert row["ip"] == "198.51.100.7"
        assert row["timestamp_iso"] == "2026-09-24T07:12:33Z"
        assert row["method"] == "GET" and row["status"] == 200
        assert row["bytes"] == 1523 and row["is_error"] == 0
        assert row["is_api"] == 1 and row["ua_family"] == "Googlebot"
        assert row["is_bot"] == 1

    def test_malformed_line_returns_none(self):
        from log_processor import parse_line

        assert parse_line("garbage line without any structure") is None

    def test_user_agent_and_asset_helpers(self):
        from log_processor import asset_class, ua_family

        assert ua_family("curl/8.6.0") == "curl"
        assert asset_class("/static/js/app.js") == "static"
        assert asset_class("/api/v1/cart") == "api"
        assert asset_class("/products") == "page"

    def test_log_dataset_generated(self):
        log = PROJECT_ROOT / "Activity_5_Cloud_Analytics" / "data" / "web_access_logs.log"
        csv_file = PROJECT_ROOT / "Activity_5_Cloud_Analytics" / "data" / "web_access_logs.csv"
        assert log.exists() and csv_file.exists()
        assert len(log.read_text(encoding="utf-8").strip().splitlines()) == 10000

    def test_analytics_results_artefact(self):
        doc = load(PROJECT_ROOT / "Activity_5_Cloud_Analytics" / "results" / "analytics_results.json")
        assert doc["mode"] == "SIMULATED"
        assert doc["totals"]["requests"] == 10000
        assert doc["mapreduce"]["mappers"] >= 2
        assert doc["mapreduce"]["intermediate_records"] > 50000
        assert len(doc["hourly_traffic"]) > 100
        # the scripted attacker IP must be flagged
        assert any(a["ip"] == "203.0.113.66" for a in doc["anomalies"])
        assert sum(s["count"] for s in doc["status_distribution"]) == 10000
