#!/bin/bash
# End of session 1: serialize slam_toolbox's pose graph + map to ~/slamnav/robot/maps/<pair>_s1 (.posegraph/.data).
P=${1:?pair}; R=~/slamnav/robot; source $R/env.sh
ros2 service call /slam_toolbox/serialize_map slam_toolbox/srv/SerializePoseGraph "{filename: '$R/maps/${P}_s1'}"
ls -la $R/maps/${P}_s1.*
