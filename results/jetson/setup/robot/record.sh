#!/bin/bash
# Record one session to a ROS 2 bag + meta.txt. Usage: record.sh <pair> <s1|s2> [duration_s]   (no duration: until stop_record.sh)
# Topics: left image + camera info, /scan, odometry (/odom, /odometry/filtered), /tf, /tf_static, /map (+ slam_toolbox
# pose topic if published). Stops (and writes STOP to meta.txt) if free disk on / falls below 15 GB.
P=${1:?pair}; SS=${2:?session}; DUR=${3:-}; R=~/slamnav/robot; O=$R/bags/${P}_${SS}; M=$R/bags/${P}_${SS}_meta.txt
MIN_KB=$((15 * 1024 * 1024))
source $R/env.sh
[ -e "$O" ] && { echo "$O exists; use a new pair/session name"; exit 1; }
[ "$(df --output=avail -k / | tail -1)" -ge $MIN_KB ] || { echo "STOP: free disk < 15 GB"; exit 2; }
TOPICS="/oak/left/image_raw /oak/left/camera_info /scan /odom /odometry/filtered /tf /tf_static /map /map_metadata"
for t in /pose /slam_toolbox/pose; do ros2 topic list | grep -qx $t && TOPICS="$TOPICS $t"; done
MODE=$(grep -h "mode:" $R/config/slam_mapping.yaml | head -1 | tr -d ' '); MAPF=""
[ $SS = s2 ] && { MODE=$(grep -h "mode:" $R/config/slam_localization_${P}.yaml | tr -d ' '); MAPF=$(grep -h "map_file_name:" $R/config/slam_localization_${P}.yaml | sed 's/^ *//'); }
{
  echo "pair=$P"; echo "session=$SS"; echo "start=$(date -Iseconds)"; echo "slam_toolbox_$MODE"; echo "map_file=${MAPF:-none (mapping)}"
  echo "topics=$TOPICS"; echo "free_disk_start=$(df -h --output=avail / | tail -1 | tr -d ' ')"
  echo "temps_start_mC: $(for z in /sys/class/thermal/thermal_zone*; do echo -n "$(cat $z/type)=$(cat $z/temp 2>/dev/null) "; done)"
  echo "oak_config_md5=$(md5sum $R/config/oak_left.yaml | cut -d' ' -f1)"; echo "slam_mapping_md5=$(md5sum $R/config/slam_mapping.yaml | cut -d' ' -f1)"
  echo "robot_config_md5=$(md5sum ~/arjuna_ws/src/arjuna_slam/config/slam_toolbox_config.yaml | cut -d' ' -f1)"
} > $M
ros2 bag record -o $O $TOPICS > $R/logs/${P}_${SS}_bag.log 2>&1 &
BAG=$!
( while kill -0 $BAG 2>/dev/null; do
    if [ "$(df --output=avail -k / | tail -1)" -lt $MIN_KB ]; then echo "STOP: free disk < 15 GB at $(date -Iseconds)" >> $M; kill -INT $BAG; fi
    sleep 5; done ) &
WATCH=$!
sleep 3
echo "--- ros2 topic hz (6 s each, during recording)" >> $M
for t in $TOPICS; do ( r=$(timeout 6 ros2 topic hz $t 2>/dev/null | grep "average rate" | tail -1); echo "$t ${r:-no messages in 6 s}" >> $M ) & done
wait $(jobs -p | grep -vx "$BAG" | grep -vx "$WATCH") 2>/dev/null
if [ -n "$DUR" ]; then sleep $((DUR > 9 ? DUR - 9 : 0)); kill -INT $BAG; fi
wait $BAG; kill $WATCH 2>/dev/null
{
  echo "end=$(date -Iseconds)"; echo "free_disk_end=$(df -h --output=avail / | tail -1 | tr -d ' ')"
  echo "temps_end_mC: $(for z in /sys/class/thermal/thermal_zone*; do echo -n "$(cat $z/type)=$(cat $z/temp 2>/dev/null) "; done)"
  echo "--- ros2 bag info"; ros2 bag info $O 2>&1
} >> $M
echo "recorded $O"; grep -E "hz|average|STOP|Duration|Count|Topic" $M | head -30
