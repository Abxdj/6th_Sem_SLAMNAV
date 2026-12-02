#!/bin/bash
# Stop our launches (camera + SLAM stack): SIGINT to each ros2 launch, wait, then TERM stragglers we started.
for P in $(pgrep -f "[r]os2 launch /home/arjuna/slamnav/robot/launch"); do kill -INT $P; done
for i in $(seq 1 40); do pgrep -f "[r]os2 launch /home/arjuna/slamnav/robot/launch" > /dev/null || break; sleep 0.5; done
for N in component_container motor_driver odometry_node static_transform_publisher robot_state_publisher ekf_node rplidar_node slam_toolbox_node; do
  for C in $(pgrep -u arjuna -f "[/]$N|[ ]$N"); do kill -TERM $C 2>/dev/null; done; done
sleep 2; pgrep -af "[r]os2 launch /home/arjuna/slamnav|[c]omponent_container|[m]otor_driver|[r]plidar_node|[s]lam_toolbox_node|[e]kf_node" || echo "all stopped"
