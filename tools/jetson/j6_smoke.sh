#!/bin/bash
# J6: two smoke runs (not counted), injection arm, MH_02 -> MH_05, speed 1.0: Mono (viewer on :1) then Mono_noviewer.
H=~/slamnav/repo/tools/jetson
D=/work/data/euroc
L=~/slamnav/repo/results/jetson/J6_smoke.log
echo "J6 start $(date -Iseconds)" >> $L
bash $H/run_euroc_jetson.sh resnet18 XJ_smoke_viewer 1.0 Mono $D/MH_02_easy/extracted $D/MH_05_difficult/extracted >> $L 2>&1
sleep 20
bash $H/run_euroc_jetson.sh resnet18 XJ_smoke_noviewer 1.0 Mono_noviewer $D/MH_02_easy/extracted $D/MH_05_difficult/extracted >> $L 2>&1
echo "J6 end $(date -Iseconds)" >> $L
