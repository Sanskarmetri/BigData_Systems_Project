#!/bin/bash
# Run one activity with visible commands and a completion marker.
# Usage: bash scripts/run_activity.sh <1|2|3|4|5|all>
set -x
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PY="$ROOT/.venv/bin/python"
ACT="${1:-all}"
MARKER_DIR="$ROOT/evidence/terminal_transcripts"
mkdir -p "$MARKER_DIR"
exec > >(tee "$MARKER_DIR/activity_${ACT}_full.txt") 2>&1
cd "$ROOT" || exit 1

banner() {
  echo "======================================================================"
  echo "$1"
  echo "======================================================================"
}

case "$ACT" in
  1)
    banner "ACTIVITY 1 - APACHE HIVE: SUPERMARKET SALES ANALYSIS"
    "$PY" Activity_1_Hive/src/generate_sales_data.py --orders 6000
    "$PY" Activity_1_Hive/src/hive_simulator.py
    ;;
  2)
    banner "ACTIVITY 2 - APACHE KAFKA: REAL-TIME TRAFFIC MONITORING"
    (cd Activity_2_Kafka && ../.venv/bin/python producer.py --count 2000)
    (cd Activity_2_Kafka && ../.venv/bin/python consumer.py)
    ;;
  3)
    banner "ACTIVITY 3 - APACHE FLINK: REAL-TIME PATIENT MONITORING"
    "$PY" Activity_3_Flink/patient_simulator.py --count 12000
    "$PY" Activity_3_Flink/flink_processor.py
    ;;
  4)
    banner "ACTIVITY 4 - MONGODB: E-COMMERCE PRODUCT CATALOGUE"
    "$PY" Activity_4_MongoDB/product_catalogue.py --count 300
    ;;
  5)
    banner "ACTIVITY 5 - CLOUD ANALYTICS: SERVER LOG ANALYTICS"
    "$PY" Activity_5_Cloud_Analytics/generate_logs.py --lines 10000
    "$PY" Activity_5_Cloud_Analytics/log_processor.py
    "$PY" Activity_5_Cloud_Analytics/analytics.py --mappers 4
    ;;
  all)
    for n in 1 2 3 4 5; do bash "$SCRIPT_DIR/run_activity.sh" "$n" || exit 1; done
    ;;
  *)
    echo "Usage: bash scripts/run_activity.sh <1|2|3|4|5|all>" >&2
    exit 2
    ;;
esac
STATUS=$?
set +x
echo "ACTIVITY_${ACT}_FINISHED_WITH_STATUS_${STATUS}"
touch "$MARKER_DIR/.done_${ACT}"
exit "$STATUS"
