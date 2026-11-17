#!/bin/bash
# Install our Python dependencies inside the organisers' container (B03 step 3, 07 D56).
#
# Run inside their container, from our code's folder (test/cdawn in their repository):
#
#     bash scripts/install_in_container.sh [target folder]      # default /workspace/test/cdawn_deps
#
# It installs requirements-uavsim.txt with pip --no-deps --target into a folder of our own and
# never touches the organisers' packages. Every command that runs our code then puts that folder
# first on PYTHONPATH, keeping ROS 2's entries after it:
#
#     source /opt/ros/humble/setup.bash
#     export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH
#
# Ends by importing everything our uavsim backend needs and printing the versions it found.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
dest="${1:-/workspace/test/cdawn_deps}"
python3 -m pip install --no-deps --upgrade --disable-pip-version-check --quiet --target "$dest" -r "$here/requirements-uavsim.txt"
set +u                                     # ROS's setup.bash reads unset variables
# shellcheck disable=SC1091
source /opt/ros/humble/setup.bash
set -u
export PYTHONPATH="$dest:${PYTHONPATH:-}"
cd "$here"
python3 - <<'PY'
import sys
import numpy, scipy, scipy.spatial, scipy.stats, cv2, yaml, pymavlink, rclpy  # noqa: F401
from cdawn.backends.uavsim import runner, fleettest  # noqa: F401
print("python", sys.version.split()[0], "| numpy", numpy.__version__, "| scipy", scipy.__version__,
      "from", scipy.__file__.rsplit("/scipy/", 1)[0], "| opencv", cv2.__version__, "| yaml", yaml.__version__)
PY
echo "installed into $dest"
