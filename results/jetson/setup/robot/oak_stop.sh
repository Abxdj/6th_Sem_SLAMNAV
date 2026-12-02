#!/bin/bash
# Stop our OAK launch (SIGINT to the ros2 launch process, then wait for the container to exit).
P=$(pgrep -f "[r]os2 launch /home/arjuna/slamnav/robot/launch/oak_left.launch.py")
[ -n "$P" ] && kill -INT $P
for i in $(seq 1 30); do pgrep -f "[c]omponent_container.*oak_container" > /dev/null || break; sleep 0.5; done
C=$(pgrep -f "[c]omponent_container.*oak_container"); [ -n "$C" ] && { kill -TERM $C; sleep 2; }
pgrep -af "[c]omponent_container.*oak_container|[o]ak_left.launch" || echo "oak stopped"
