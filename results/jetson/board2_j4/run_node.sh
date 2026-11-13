#!/bin/bash
# J4: run the Jetson timed node (3b0c5144) on one image dir; dump descs; feed via j4_feed.py. Usage: run_node.sh <img_dir> <tag>
source ~/slamnav/ros1env.sh
cd ~/slamnav/repo
python -u ros_nodes/loop_closure_node_jetson.py _dump_path:=$HOME/slamnav/j4/jetson_descs_$2.npz _mode:=xmap _xmap_thresh:=0.8768 > ~/slamnav/j4/jetson_node_$2.log 2>&1 &
NP=$!
sleep 25
python tools/jetson/j4_feed.py $1
sleep 3
kill -INT $NP; wait $NP
grep -E "dumped|node counts|Traceback|Assertion" ~/slamnav/j4/jetson_node_$2.log; echo "DESC-T lines: $(grep -c DESC-T ~/slamnav/j4/jetson_node_$2.log)"
