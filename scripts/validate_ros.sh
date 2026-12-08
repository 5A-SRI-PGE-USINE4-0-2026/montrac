#!/usr/bin/env bash
# À exécuter dans Ubuntu : vrais sockets TCP et DDS locaux requis.
set -eo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/ros_env.sh"
cd "$MONTRAC_ROOT"
"$MONTRAC_ROOT/.venv/bin/python" -m pytest -q tests
"$MONTRAC_ROOT/.venv/bin/python" -m pytest -q ros2_ws/src/montrac_driver/test
