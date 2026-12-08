#!/usr/bin/env bash
set -eo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/ros_env.sh"
# Chaque processus pytest utilise tmp_path et chaque fixture DDS un namespace UUID.
export ROS_HOME="$(mktemp -d /tmp/montrac_direct_ros_XXXXXX)"
export ROS_LOG_DIR="$ROS_HOME/log"
cd "$MONTRAC_ROOT"
if [[ $# -eq 0 ]]; then
    python -m pytest -q direct_tests
else
    python -m pytest -q "$@"
fi
