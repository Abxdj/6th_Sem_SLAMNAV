# Our copy of arjuna_slam/launch/slam_mapping.launch.py WITHOUT RViz (their launch has no argument to disable it).
# Same nodes, same packages and the same included launch files (motor driver, odometry incl. EKF + static TF +
# robot_state_publisher, RPLidar C1), and slam_toolbox with OUR config copy:
#   mode:=mapping      -> async_slam_toolbox_node (as theirs), params ~/slamnav/robot/config/slam_mapping.yaml
#   mode:=localization -> localization_slam_toolbox_node, params given by loc_params:= (made by make_loc_config.py)
# Nothing in ~/arjuna_ws is edited; it is only launched.
import os
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def slam_node(context):
    mode = LaunchConfiguration('mode').perform(context)
    if mode == 'mapping':
        exe, params = 'async_slam_toolbox_node', os.path.expanduser('~/slamnav/robot/config/slam_mapping.yaml')
    elif mode == 'localization':
        exe, params = 'localization_slam_toolbox_node', LaunchConfiguration('loc_params').perform(context)
    else:
        raise RuntimeError(f'mode must be mapping or localization, got {mode}')
    return [Node(package='slam_toolbox', executable=exe, name='slam_toolbox', output='screen',
                 parameters=[params, {'use_sim_time': False}])]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('mode', default_value='mapping'),
        DeclareLaunchArgument('loc_params', default_value=''),
        Node(package='arjuna_motor_ops', executable='motor_driver', name='motor_driver'),
        IncludeLaunchDescription(PythonLaunchDescriptionSource([
            PathJoinSubstitution([FindPackageShare('arjuna_odometry'), 'launch', 'odometry.launch.py'])])),
        IncludeLaunchDescription(PythonLaunchDescriptionSource([
            PathJoinSubstitution([FindPackageShare('rplidar_ros'), 'launch', 'rplidar_c1_launch.py'])])),
        OpaqueFunction(function=slam_node),
    ])
