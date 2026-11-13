#!/bin/bash
# Host half of the Jetson J5 harness (see run_euroc_container.sh). Mirrors tools/proposal_v2/run_euroc.sh.
# Usage: run_euroc_jetson.sh <none|resnet18> <run_tag> <speed_mult> <Mono|Mono_noviewer> <seq_dir> [...]   (seq dirs as container paths)
# Output: ~/slamnav/repo/results/jetson/runs/<tag>_<mode>/  (= /work/repo/results/jetson/runs/... in the container)
MODE=${1:?mode}; TAG=${2:?tag}; SPEED=${3:?speed}; MONO=${4:?mono}; shift 4; SEQS="$@"
case $MODE in none|resnet18) ;; *) echo "mode must be none or resnet18"; exit 1 ;; esac
REPO=~/slamnav/repo; OUT=$REPO/results/jetson/runs/${TAG}_${MODE}; COUT=/work/repo/results/jetson/runs/${TAG}_${MODE}
NODE_ARGS="_mode:=xmap _xmap_thresh:=0.8768"
[ -e "$OUT" ] && { echo "$OUT already exists; use a new tag."; exit 1; }
docker exec slamnav pgrep -x rosmaster > /dev/null && { echo "A ROS master is already running in the container."; exit 1; }
mkdir -p "$OUT"
bash $REPO/tools/jetson/bg_state.sh "$OUT/bg_state_before.txt"; CLEAN=$?
source ~/slamnav/ros1env.sh
{
  echo "tag=$TAG"; echo "board=board2 $(cat /proc/device-tree/model | tr -d '\0')"; echo "l4t=$(head -1 /etc/nv_tegra_release)"
  echo "clean_before=$([ $CLEAN = 0 ] && echo yes || echo no)"
  echo "clocks=CPU 1.728 GHz x6, GPU 1.02 GHz, EMC 3.199 GHz (owner: sudo jetson_clocks), MAXN_SUPER; fan pwm 255, automatic control off (owner)"
  echo "node=$REPO/ros_nodes/loop_closure_node_jetson.py"; echo "node_md5=$(md5sum $REPO/ros_nodes/loop_closure_node_jetson.py | cut -d' ' -f1)"; echo "node_args=$NODE_ARGS"
  echo "torch=$(python -c 'import torch; print(torch.__version__, torch.cuda.is_available())' 2>/dev/null)"
  echo "repo_sha=$(git -C $REPO rev-parse HEAD)"; echo "repo_dirty=$(git -C $REPO status --porcelain -- ros_nodes tools | wc -l)"
} > "$OUT/meta.txt"
tegrastats --interval 500 --logfile "$OUT/tegrastats.log" &
TG_PID=$!
docker exec slamnav bash /work/repo/tools/jetson/run_euroc_container.sh $MODE $COUT $SPEED $MONO $SEQS > "$OUT/container.log" 2>&1 &
DX_PID=$!
for i in $(seq 1 600); do [ -e "$OUT/.ready_for_node" ] && break; sleep 0.1; done
DESC_PID=""
if [ "$MODE" = resnet18 ]; then
  python -u $REPO/ros_nodes/loop_closure_node_jetson.py _dump_path:=$OUT/descs.npz $NODE_ARGS > "$OUT/desc.log" 2>&1 &
  DESC_PID=$!; touch "$OUT/.node_started"
fi
while [ ! -e "$OUT/.mono_done" ] && kill -0 $DX_PID 2>/dev/null; do sleep 0.5; done
[ -n "$DESC_PID" ] && { kill -INT $DESC_PID 2>/dev/null; sleep 3; kill $DESC_PID 2>/dev/null; touch "$OUT/.node_done"; }
wait $DX_PID
kill $TG_PID 2>/dev/null; wait $TG_PID 2>/dev/null
bash $REPO/tools/jetson/bg_state.sh "$OUT/bg_state_after.txt" > /dev/null
M=$OUT/mono.log
echo "=== $TAG / $MODE / $MONO: exit=$(grep mono_exit $OUT/meta.txt | cut -d= -f2) maps=$(grep -c 'Creation of new map with id' $M) merges=$(grep -c 'Merge finished' $M) loops=$(grep -c '\*Loop detected' $M) clean_before=$([ $CLEAN = 0 ] && echo yes || echo no)"
grep -E "PROP-FINAL|\[PROP\] accepted" "$M"
