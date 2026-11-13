# ROS 1 client env on the host: strip Humble's Python paths, use the ros1py venv
unset PYTHONPATH AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY
source ~/slamnav/ros1py/bin/activate   # new board: venv inside ~/slamnav (was ~/ros1py)
export ROS_IP=127.0.0.1
export ROS_MASTER_URI=http://127.0.0.1:11311
# NVIDIA libs unpacked in ~/slamnav/nvlibs (cuDSS, cuSPARSELt): add every dir holding a .so
NVLIB_DIRS=$(find ~/slamnav/nvlibs -name 'lib*.so*' -printf '%h\n' 2>/dev/null | sort -u | paste -sd:)
[ -n "$NVLIB_DIRS" ] && export LD_LIBRARY_PATH="$NVLIB_DIRS${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
# opencv-python-headless (node preprocessing uses cv2.cvtColor); pip --target, not in ~/ros1py
export PYTHONPATH=$HOME/slamnav/pylibs
# rospypi rospy ships no python_logging.conf (loginfo silently dropped): use the official Noetic one, copied from the
# slamnav container (/opt/ros/noetic/etc/ros/python_logging.conf); keep ROS_HOME/logs under ~/slamnav
export ROS_PYTHON_LOG_CONFIG_FILE=$HOME/slamnav/rosfs/python_logging.conf
export ROS_HOME=$HOME/slamnav/rosfs
export ROS_LOG_DIR=$HOME/slamnav/rosfs/log
# new board: torchvision weights cache inside ~/slamnav (resnet18-f37072fd.pth copied from laptop, md5 e0b1c919)
export TORCH_HOME=$HOME/slamnav/torch
