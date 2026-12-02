#!/bin/bash
# Stop our launches (camera + SLAM stack). SIGINT to each ros2 launch; slam_toolbox can hang on SIGINT (dry run
# 2026-12-02), so after 15 s our remaining processes are sent SIGTERM, then SIGKILL after another 10 s.
# Matches only processes started from our launch files / the robot packages, by full executable path.
PAT="[r]os2 launch /home/arjuna/slamnav/robot/launch|/opt/ros/humble/lib/slam_toolbox/[a-z_]*slam_toolbox_node|[c]omponent_container.*oak_container|/home/arjuna/arjuna_ws/install/[a-z_]+/lib/[a-z_]+/(motor_driver|odometry_node|static_transform_publisher)|/opt/ros/humble/lib/(robot_state_publisher/robot_state_publisher|robot_localization/ekf_node)|/home/arjuna/arjuna_ws/install/rplidar_ros/lib/rplidar_ros/rplidar_node"
for P in $(pgrep -f "[r]os2 launch /home/arjuna/slamnav/robot/launch"); do kill -INT $P; done
for i in $(seq 1 30); do pgrep -u arjuna -f "$PAT" > /dev/null || break; sleep 0.5; done
L=$(pgrep -u arjuna -f "$PAT"); [ -n "$L" ] && { echo "SIGTERM: $L"; kill -TERM $L 2>/dev/null; }
for i in $(seq 1 20); do pgrep -u arjuna -f "$PAT" > /dev/null || break; sleep 0.5; done
L=$(pgrep -u arjuna -f "$PAT"); [ -n "$L" ] && { echo "SIGKILL: $L"; kill -KILL $L 2>/dev/null; sleep 1; }
pgrep -u arjuna -af "$PAT" || echo "all stopped"
