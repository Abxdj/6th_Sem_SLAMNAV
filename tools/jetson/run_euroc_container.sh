#!/bin/bash
# Container half of the Jetson J5 harness. Mirrors tools/proposal_v2/run_euroc.sh (same order, sleeps, args), except:
#  - the descriptor node runs on the HOST (run_euroc_jetson.sh); hand-off via marker files in $OUT;
#  - MONO = Mono (rosrun ORB_SLAM3 Mono, viewer on) or Mono_noviewer (same args, viewer off);
#  - thread_sampler.py added (passive /proc reads) for the tracking-CPU proxy.
# Usage (inside container): run_euroc_container.sh <none|resnet18> <OUT> <speed> <MONO> <seq_dir> [seq_dir ...]
MODE=$1; OUT=$2; SPEED=$3; MONO=$4; shift 4; SEQS="$@"
REPO=/work/repo
YAML=/work/ORB_SLAM3/Examples/Monocular/EuRoC.yaml
source /opt/ros/noetic/setup.bash
source /opt/cv_bridge_ws/devel/setup.bash
export ROS_PACKAGE_PATH=${ROS_PACKAGE_PATH}:/work/ORB_SLAM3/Examples_old/ROS
{
  echo "mode=$MODE"; echo "seqs=$SEQS"; echo "speed=$SPEED"; echo "mono=$MONO"; echo "yaml=$YAML"
  echo "yaml_md5=$(md5sum "$YAML" | cut -d' ' -f1)"
  echo "orbslam_sha=$(git -C /work/ORB_SLAM3 rev-parse HEAD)"; echo "orbslam_branch=$(git -C /work/ORB_SLAM3 rev-parse --abbrev-ref HEAD)"
  echo "orbslam_diff_md5=$(git -C /work/ORB_SLAM3 diff 4452a3c | md5sum | cut -d' ' -f1)"
  echo "mono_md5=$(md5sum /work/ORB_SLAM3/Examples_old/ROS/ORB_SLAM3/Mono | cut -d' ' -f1)"; echo "mono_mtime=$(stat -c %y /work/ORB_SLAM3/Examples_old/ROS/ORB_SLAM3/Mono)"
  echo "mono_noviewer_md5=$(md5sum /work/mono_noviewer/ORB_SLAM3_noviewer/Mono_noviewer | cut -d' ' -f1)"; echo "mono_noviewer_mtime=$(stat -c %y /work/mono_noviewer/ORB_SLAM3_noviewer/Mono_noviewer)"
  echo "lib_md5=$(md5sum /work/ORB_SLAM3/lib/libORB_SLAM3.so | cut -d' ' -f1)"; echo "lib_mtime=$(stat -c %y /work/ORB_SLAM3/lib/libORB_SLAM3.so)"
  echo "clahe_md5=$(md5sum $REPO/ros_nodes/clahe_node.py | cut -d' ' -f1)"; echo "publisher_md5=$(md5sum $REPO/tools/proposal_v2/euroc_session_publisher.py | cut -d' ' -f1)"
  echo "kf_logger_md5=$(md5sum $REPO/tools/proposal_v2/kf_logger.py | cut -d' ' -f1)"; echo "monitor_md5=$(md5sum $REPO/tools/diag/monitor.py | cut -d' ' -f1)"
  echo "container_cv2=$(python3 -c 'import cv2; print(cv2.__version__)')"
} >> "$OUT/meta.txt"
roscore > "$OUT/roscore.log" 2>&1 &
RC_PID=$!
sleep 4
rosparam set /enable_statistics true
rosparam set /statistics_window_min_size 1
rosparam set /statistics_window_max_size 2
python3 $REPO/tools/diag/monitor.py "$OUT" 1 0 > "$OUT/monitor.log" 2>&1 &
MON_PID=$!
python3 -u $REPO/ros_nodes/clahe_node.py _resize_width:=0 _resize_height:=0 > "$OUT/clahe.log" 2>&1 &
CLAHE_PID=$!
python3 -u $REPO/tools/proposal_v2/kf_logger.py "$OUT/kf_log.csv" > "$OUT/kf_logger.log" 2>&1 &
KFLOG_PID=$!
sleep 2
cd "$OUT"
case $MONO in
  Mono)          rosrun ORB_SLAM3 Mono /work/ORB_SLAM3/Vocabulary/ORBvoc.txt "$YAML" > "$OUT/mono.log" 2>&1 & MONO_PID=$! ;;
  Mono_noviewer) /work/mono_noviewer/ORB_SLAM3_noviewer/Mono_noviewer /work/ORB_SLAM3/Vocabulary/ORBvoc.txt "$YAML" > "$OUT/mono.log" 2>&1 & MONO_PID=$! ;;
  *) echo "unknown MONO $MONO" >> "$OUT/meta.txt"; kill $MON_PID $CLAHE_PID $KFLOG_PID $RC_PID; exit 1 ;;
esac
python3 -u $REPO/tools/jetson/thread_sampler.py "$OUT/threads.csv" $MONO > "$OUT/thread_sampler.log" 2>&1 &
TS_PID=$!
sleep 10
touch "$OUT/.ready_for_node"
if [ "$MODE" = resnet18 ]; then
  for i in $(seq 1 600); do [ -e "$OUT/.node_started" ] && break; sleep 0.1; done
  sleep 15
fi
python3 -u $REPO/tools/proposal_v2/euroc_session_publisher.py $SPEED $SEQS > "$OUT/pub.log" 2>&1
sleep 5
rosnode kill /Mono > /dev/null 2>&1
wait $MONO_PID
echo "mono_exit=$?" >> "$OUT/meta.txt"
touch "$OUT/.mono_done"
if [ "$MODE" = resnet18 ]; then
  for i in $(seq 1 300); do [ -e "$OUT/.node_done" ] && break; sleep 0.1; done
fi
kill $CLAHE_PID $KFLOG_PID $TS_PID 2>/dev/null
kill $MON_PID 2>/dev/null; wait $MON_PID 2>/dev/null
kill -INT $RC_PID 2>/dev/null; wait $RC_PID 2>/dev/null
sleep 3
touch "$OUT/.container_done"
