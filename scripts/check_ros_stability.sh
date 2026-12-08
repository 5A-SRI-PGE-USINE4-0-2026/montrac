#!/usr/bin/env bash
# Répétitions indépendantes, tous les échecs conservés, aucune relance de commande Modbus.
set -o pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/ros_env.sh"
cd "$MONTRAC_ROOT" || exit 2
MONTRAC_RUNS="${1:-3}"
if [[ $# -gt 0 ]]; then shift; fi
if [[ ! "$MONTRAC_RUNS" =~ ^[1-9][0-9]*$ ]]; then
    echo "Usage: bash scripts/check_ros_stability.sh [nombre] [arguments pytest]" >&2
    exit 2
fi
export MONTRAC_TRACE_DIR="$MONTRAC_ROOT/.runtime/ros_stability/$(date -u +%Y%m%dT%H%M%S)-$$"
mkdir -p "$MONTRAC_TRACE_DIR" || exit 2
MONTRAC_FAILED=0
for ((MONTRAC_RUN=1; MONTRAC_RUN<=MONTRAC_RUNS; MONTRAC_RUN++)); do
    echo "Exécution ROS $MONTRAC_RUN/$MONTRAC_RUNS — rapports : $MONTRAC_TRACE_DIR"
    "$MONTRAC_ROOT/.venv/bin/python" -m pytest -q ros2_ws/src/montrac_driver/test \
        --junitxml="$MONTRAC_TRACE_DIR/run-$MONTRAC_RUN.xml" "$@" 2>&1 \
        | tee "$MONTRAC_TRACE_DIR/run-$MONTRAC_RUN.log"
    MONTRAC_STATUS=${PIPESTATUS[0]}
    if [[ "$MONTRAC_STATUS" -ne 0 ]]; then MONTRAC_FAILED=1; fi
done
echo "Rapports complets : $MONTRAC_TRACE_DIR"
exit "$MONTRAC_FAILED"
