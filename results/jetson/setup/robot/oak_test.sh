#!/bin/bash
# Start our OAK launch in the background, wait until ready, print warnings and topics. Usage: oak_test.sh <log_name>
cd ~/slamnav/robot
setsid bash -c "source /opt/ros/humble/setup.bash; exec ros2 launch ~/slamnav/robot/launch/oak_left.launch.py" > logs/$1.log 2>&1 < /dev/null &
for i in $(seq 1 60); do grep -qiE "Camera ready|error|exception|died" logs/$1.log && break; sleep 1; done
sleep 3
grep -E "WARN|ERROR|Pipeline type|USB|Device type|ready" logs/$1.log | cut -c1-220
source /opt/ros/humble/setup.bash
echo "--- topics"; ros2 topic list | grep oak
