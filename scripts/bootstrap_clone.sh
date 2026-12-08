#!/usr/bin/env bash
# Nouveau clone : dépendances depuis l'index pip, sans wheelhouse local.
set -eo pipefail
MONTRAC_CLONE_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ -e "$MONTRAC_CLONE_ROOT/.venv" ]]; then
    echo 'Refus : .venv existe déjà. Utiliser prepare_ros.sh pour un environnement existant.' >&2
    exit 2
fi
if [[ ! -f /opt/ros/jazzy/setup.bash ]]; then
    echo 'Installer ROS 2 Jazzy et les prérequis Ubuntu décrits dans README.md.' >&2
    exit 2
fi
/usr/bin/python3 -m venv --system-site-packages "$MONTRAC_CLONE_ROOT/.venv"
"$MONTRAC_CLONE_ROOT/.venv/bin/python" -m pip --disable-pip-version-check install \
    --no-cache-dir -r "$MONTRAC_CLONE_ROOT/requirements.txt"
bash "$MONTRAC_CLONE_ROOT/scripts/prepare_ros.sh"
