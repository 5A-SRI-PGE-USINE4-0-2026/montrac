#!/usr/bin/env bash
set -eo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/ros_env.sh"
cd "$MONTRAC_ROOT/ros2_ws"
"$MONTRAC_ROOT/.venv/bin/python" -m colcon build --base-paths src --symlink-install \
    --cmake-args -DPython3_EXECUTABLE="$MONTRAC_ROOT/.venv/bin/python" \
    -DPYTHON_EXECUTABLE="$MONTRAC_ROOT/.venv/bin/python" "$@"
