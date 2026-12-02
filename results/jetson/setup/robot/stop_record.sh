#!/bin/bash
# Stop a running record.sh (SIGINT to its ros2 bag record).
B=$(pgrep -f "[r]os2 bag record -o /home/arjuna/slamnav/robot/bags/"); [ -n "$B" ] && kill -INT $B && echo "stopping bag $B" || echo "no recording running"
