#!/usr/bin/env bash
set -eo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/ros_env.sh"
export ROS_HOME="$(mktemp -d /tmp/montrac_ihm_ros_XXXXXX)"
export ROS_LOG_DIR="$ROS_HOME/log"
cd "$MONTRAC_ROOT"
if [[ $# -eq 0 ]]; then
    python -m pytest -q direct_tests integration_tests
else
    python -m pytest -q "$@"
fi
