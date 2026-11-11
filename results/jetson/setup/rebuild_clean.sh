#!/bin/bash
# Wipe ORB-SLAM3 build outputs (built against OpenCV 4.2, as container root) and rebuild against 4.4.
set -e
cd /work/ORB_SLAM3
rm -rf Thirdparty/DBoW2/build Thirdparty/DBoW2/lib Thirdparty/g2o/build Thirdparty/g2o/lib Thirdparty/Sophus/build build lib Examples_old/ROS/ORB_SLAM3/build /work/mono_noviewer/ORB_SLAM3_noviewer/build
git config --global --add safe.directory /work/ORB_SLAM3
echo "status:"; git status --short --ignored
echo "DIFF_MD5 $(git diff 4452a3c | md5sum)"
[ -f /work/logs/orbslam_build2.log ] && mv /work/logs/orbslam_build2.log /work/logs/orbslam_build2_aborted.log
tmux new-session -d -s build "bash /work/build_orbslam.sh > /work/logs/orbslam_build2.log 2>&1; echo EXIT=\$? >> /work/logs/orbslam_build2.log"
