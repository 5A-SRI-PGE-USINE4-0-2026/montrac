#!/usr/bin/env bash
# À SOURCER dans chaque terminal ; chemins dérivés du fichier, pas du cwd.
MONTRAC_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export MONTRAC_ROOT
source /opt/ros/jazzy/setup.bash
source "$MONTRAC_ROOT/.venv/bin/activate"
if [[ -f "$MONTRAC_ROOT/ros2_ws/install/setup.bash" ]]; then
    source "$MONTRAC_ROOT/ros2_ws/install/setup.bash"
fi
export ROS_DOMAIN_ID=73
export ROS_LOCALHOST_ONLY=1
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export ROS_STATIC_PEERS=""
export ROS_HOME="$MONTRAC_ROOT/.runtime/ros"
export ROS_LOG_DIR="$MONTRAC_ROOT/ros2_ws/log/runtime"
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export FASTDDS_DEFAULT_PROFILES_FILE="$MONTRAC_ROOT/config/fastdds_local.xml"
export FASTRTPS_DEFAULT_PROFILES_FILE="$MONTRAC_ROOT/config/fastdds_local.xml"
