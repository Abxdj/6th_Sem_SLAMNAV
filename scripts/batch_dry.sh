#!/bin/bash
cd ~/mono-slam-cnn-loop-closure
for i in 6 7 8 9 10; do
  if [ $((i % 2)) -eq 0 ]; then ORDER="none resnet18_dry"; else ORDER="resnet18_dry none"; fi
  for m in $ORDER; do
    ./scripts/replay_bag.sh $m bags/drive1.bag full_r$i 0.5
    sleep 20
  done
done
echo "BATCH DONE $(date)"
