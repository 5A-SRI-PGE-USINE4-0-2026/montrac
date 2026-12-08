#!/usr/bin/env bash
# À exécuter : configuration locale du venv, aucune installation système.
set -eo pipefail
MONTRAC_PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export MONTRAC_PROJECT_ROOT
"$MONTRAC_PROJECT_ROOT/.venv/bin/python" - <<'PY'
import os
from pathlib import Path
path = Path(os.environ['MONTRAC_PROJECT_ROOT']) / '.venv/pyvenv.cfg'
text = path.read_text()
text = text.replace('include-system-site-packages = false', 'include-system-site-packages = true')
path.write_text(text)
PY
source /opt/ros/jazzy/setup.bash
"$MONTRAC_PROJECT_ROOT/.venv/bin/python" -m pip --no-cache-dir --disable-pip-version-check install --no-index --no-build-isolation --no-deps -e "$MONTRAC_PROJECT_ROOT"
"$MONTRAC_PROJECT_ROOT/.venv/bin/python" - <<'PY'
import sys, rclpy, pymodbus, montrac_modbus
from colcon_ros.task.ament_python.build import AmentPythonBuildTask
print('Python:', sys.executable)
print('rclpy:', rclpy.__file__)
print('PyModbus:', pymodbus.__version__)
print('Source unique:', montrac_modbus.__file__)
print('ament_python:', AmentPythonBuildTask.__name__)
PY
