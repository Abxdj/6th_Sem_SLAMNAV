#!/bin/bash
# Record one part of a session to its own ROS 2 bag + meta. Usage: record.sh <pair> <s1|s2> <ref|cam> [duration_s]
#   ref: LiDAR reference + robot state: /scan /odom /odometry/filtered /tf /tf_static /map /map_metadata (+ /pose if present)
#   cam: /oak/left/image_raw /oak/left/camera_info
# Session 1: ref and cam start together at session 1's start mark. Session 2 (PLAN_ROBOT §12): ref starts at session 1's
# start mark (localization map_start_pose [0,0,0]); cam starts only when the robot is at session 2's own start.
# The cam start time is written to the cam meta AND appended to the session's ref meta.
# No duration: runs until stop_record.sh. Stops (STOP line in meta) if free disk on / falls below 15 GB.
P=${1:?pair}; SS=${2:?session}; PART=${3:?ref|cam}; DUR=${4:-}; R=~/slamnav/robot
O=$R/bags/${P}_${SS}_${PART}; M=${O}_meta.txt; MREF=$R/bags/${P}_${SS}_ref_meta.txt
MIN_KB=$((15 * 1024 * 1024))
source $R/env.sh
case $PART in
  ref) TOPICS="/scan /odom /odometry/filtered /tf /tf_static /map /map_metadata"
       ros2 topic list | grep -qx /pose && TOPICS="$TOPICS /pose" ;;
  cam) TOPICS="/oak/left/image_raw /oak/left/camera_info" ;;
  *) echo "part must be ref or cam"; exit 1 ;;
esac
[ -e "$O" ] && { echo "$O exists; use a new pair/session name"; exit 1; }
[ "$(df --output=avail -k / | tail -1)" -ge $MIN_KB ] || { echo "STOP: free disk < 15 GB"; exit 2; }
CFG=$R/config/slam_mapping.yaml; [ $SS = s2 ] && CFG=$R/config/slam_localization_${P}.yaml
T0=$(date +%s.%N)
{
  echo "pair=$P"; echo "session=$SS"; echo "part=$PART"; echo "start=$(date -Iseconds -d @$T0)"; echo "start_epoch=$T0"
  echo "slam_toolbox $(grep -h 'mode:' $CFG | tr -d ' ')"; echo "slam_config=$CFG md5=$(md5sum $CFG | cut -d' ' -f1)"
  grep -hE "map_file_name|map_start_pose" $CFG | sed 's/^ */slam_/'
  echo "topics=$TOPICS"; echo "free_disk_start=$(df -h --output=avail / | tail -1 | tr -d ' ')"
  echo "temps_start_mC: $(for z in /sys/class/thermal/thermal_zone*; do echo -n "$(cat $z/type)=$(cat $z/temp 2>/dev/null) "; done)"
  echo "oak_config_md5=$(md5sum $R/config/oak_left.yaml | cut -d' ' -f1)"
  echo "robot_config_md5=$(md5sum ~/arjuna_ws/src/arjuna_slam/config/slam_toolbox_config.yaml | cut -d' ' -f1)"
} > $M
[ $PART = cam ] && echo "camera_start=$(date -Iseconds -d @$T0) camera_start_epoch=$T0" | tee -a $M >> $MREF
ros2 bag record -o $O $TOPICS > $R/logs/${P}_${SS}_${PART}_bag.log 2>&1 &
BAG=$!
( while kill -0 $BAG 2>/dev/null; do
    if [ "$(df --output=avail -k / | tail -1)" -lt $MIN_KB ]; then echo "STOP: free disk < 15 GB at $(date -Iseconds)" >> $M; kill -INT $BAG; fi
    sleep 5; done ) &
WATCH=$!
sleep 3
echo "--- ros2 topic hz (6 s each, during recording)" >> $M
HZ=""; for t in $TOPICS; do ( r=$(timeout 6 ros2 topic hz $t 2>/dev/null | grep "average rate" | tail -1); echo "$t ${r:-no messages in 6 s}" >> $M ) & HZ="$HZ $!"; done
wait $HZ 2>/dev/null
if [ -n "$DUR" ]; then sleep $((DUR > 9 ? DUR - 9 : 0)); kill -INT $BAG; fi
wait $BAG; kill $WATCH 2>/dev/null
{
  echo "end=$(date -Iseconds)"; echo "free_disk_end=$(df -h --output=avail / | tail -1 | tr -d ' ')"
  echo "temps_end_mC: $(for z in /sys/class/thermal/thermal_zone*; do echo -n "$(cat $z/type)=$(cat $z/temp 2>/dev/null) "; done)"
  echo "--- ros2 bag info"; ros2 bag info $O 2>&1
} >> $M
echo "recorded $O"; grep -E "average|no messages|STOP|Duration|Count: 0" $M
