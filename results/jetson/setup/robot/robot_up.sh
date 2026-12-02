#!/bin/bash
# Start the OAK left camera and the robot SLAM stack (no RViz). Usage: robot_up.sh <pair> <s1|s2>
#   s1: slam_toolbox mapping (config identical to arjuna_slam's)
#   s2: slam_toolbox localization on maps/<pair>_s1 (config from make_loc_config.py)
P=${1:?pair}; SS=${2:?session}; R=~/slamnav/robot; L=$R/logs
source $R/env.sh
case $SS in
  s1) ARGS="mode:=mapping" ;;
  s2) python3 $R/make_loc_config.py $P > $L/${P}_s2_loc_config.diff || exit 1
      ARGS="mode:=localization loc_params:=$R/config/slam_localization_${P}.yaml" ;;
  *) echo "session must be s1 or s2"; exit 1 ;;
esac
pgrep -f "[r]os2 launch /home/arjuna/slamnav/robot/launch" > /dev/null && { echo "our launches already running"; exit 1; }
setsid bash -c "source $R/env.sh; exec ros2 launch $R/launch/oak_left.launch.py" > $L/${P}_${SS}_oak.log 2>&1 < /dev/null &
setsid bash -c "source $R/env.sh; exec ros2 launch $R/launch/robot_slam.launch.py $ARGS" > $L/${P}_${SS}_slam.log 2>&1 < /dev/null &
for i in $(seq 1 60); do grep -q "Camera ready" $L/${P}_${SS}_oak.log && break; sleep 1; done
sleep 5
echo "camera: $(grep -c 'Camera ready' $L/${P}_${SS}_oak.log) ready line(s)"; echo "--- topics"; ros2 topic list
