#!/bin/bash
# J2 build of patched ORB-SLAM3 inside slamnav container, -j2 throughout (mirrors upstream build.sh order).
set -e
O=/work/ORB_SLAM3
for d in Thirdparty/DBoW2 Thirdparty/g2o Thirdparty/Sophus; do
  echo "=== $d"; mkdir -p $O/$d/build; cd $O/$d/build
  cmake .. -DCMAKE_BUILD_TYPE=Release; make -j2
done
# Sophus headers into /usr/local/include/sophus, as on the laptop (identical to Thirdparty/Sophus/sophus); the ROS example
# CMakeLists has no Thirdparty/Sophus include dir and finds sophus/se3.hpp there
make -C $O/Thirdparty/Sophus/build install
echo "=== vocabulary"; cd $O/Vocabulary; [ -f ORBvoc.txt ] || tar -xf ORBvoc.txt.tar.gz
echo "=== ORB_SLAM3"; mkdir -p $O/build; cd $O/build
cmake .. -DCMAKE_BUILD_TYPE=Release; make -j2
echo "=== ROS Mono"
source /opt/ros/noetic/setup.bash
source /opt/cv_bridge_ws/devel/setup.bash   # OpenCV 4.4 cv_bridge, as laptop ~/cv_bridge_ws
export ROS_PACKAGE_PATH=${ROS_PACKAGE_PATH}:$O/Examples_old/ROS
mkdir -p $O/Examples_old/ROS/ORB_SLAM3/build; cd $O/Examples_old/ROS/ORB_SLAM3/build
cmake .. -DROS_BUILD_TYPE=Release; make -j2 Mono
echo "=== ROS Mono_noviewer"
export ROS_PACKAGE_PATH=${ROS_PACKAGE_PATH}:/work/mono_noviewer
mkdir -p /work/mono_noviewer/ORB_SLAM3_noviewer/build; cd /work/mono_noviewer/ORB_SLAM3_noviewer/build
cmake .. -DROS_BUILD_TYPE=Release; make -j2 Mono_noviewer
echo "=== BUILD_DONE"
