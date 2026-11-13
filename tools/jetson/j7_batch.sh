#!/bin/bash
# J7 timing runs: MH_02 -> MH_05, speed 1.0, Mono_noviewer, interleaved C, I, C, I, C, I (n = 3 per arm, descriptive).
# Before each run: wait up to 10 min for bg_state.sh to report clean (load < 0.5, no other containers, no ollama model,
# no robot/browser processes, clocks locked, MAXN_SUPER, disk >= 8 GB); if never clean, STOP the batch.
# Stop after 3 consecutive crashes (non-zero exit and no saved all-maps trajectory).
H=~/slamnav/repo/tools/jetson; D=/work/data/euroc; RUNS=~/slamnav/repo/results/jetson/runs
L=~/slamnav/repo/results/jetson/J7_batch.log; mkdir -p ~/slamnav/tmp
echo "J7 start $(date -Iseconds)" >> $L
crash=0
for spec in "none 1" "resnet18 1" "none 2" "resnet18 2" "none 3" "resnet18 3"; do
  set -- $spec; MODE=$1; R=$2; TAG=XJ_MH0205_r$R
  ok=1
  for i in $(seq 1 20); do bash $H/bg_state.sh ~/slamnav/tmp/bg_wait.txt > /dev/null && { ok=0; break; }; sleep 30; done
  if [ $ok != 0 ]; then
    echo "STOP before ${TAG}_${MODE}: machine not clean after 10 min: $(tail -1 ~/slamnav/tmp/bg_wait.txt)" >> $L
    cp ~/slamnav/tmp/bg_wait.txt ~/slamnav/repo/results/jetson/J7_stop_bg_state.txt; rm -f ~/slamnav/tmp/bg_wait.txt
    echo "J7 stopped $(date -Iseconds)" >> $L; exit 2
  fi
  rm -f ~/slamnav/tmp/bg_wait.txt
  bash $H/run_euroc_jetson.sh $MODE $TAG 1.0 Mono_noviewer $D/MH_02_easy/extracted $D/MH_05_difficult/extracted >> $L 2>&1
  O=$RUNS/${TAG}_${MODE}; ex=$(grep mono_exit $O/meta.txt | cut -d= -f2)
  if [ "$ex" != 0 ] && [ ! -s $O/KeyFrameTrajectory_allmaps.txt ]; then crash=$((crash+1)); else crash=0; fi
  [ $crash -ge 3 ] && { echo "STOP: 3 consecutive crashes" >> $L; exit 3; }
  sleep 20
done
echo "J7 end $(date -Iseconds)" >> $L
