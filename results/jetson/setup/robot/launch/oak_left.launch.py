# Our launch for the OAK left mono camera: includes the installed depthai_ros_driver camera.launch.py with our params.
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    drv = get_package_share_directory("depthai_ros_driver")
    params = os.path.expanduser("~/slamnav/robot/config/oak_left.yaml")
    return LaunchDescription([IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(drv, "launch", "camera.launch.py")),
        launch_arguments={"name": "oak", "params_file": params, "rectify_rgb": "false"}.items())])
