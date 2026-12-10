import os
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    pkg_share = get_package_share_directory('color_seeker')
    seeker_launch = os.path.join(pkg_share, 'launch', 'color_seeker_launch.py')
    nav2_launch = os.path.join(
        get_package_share_directory('nav2_bringup'), 'launch', 'bringup_launch.py'
    )
    map_file = os.path.join(pkg_share, 'maps', 'room.yaml')
    params_file = os.path.join(pkg_share, 'config', 'nav2_params.yaml')
    rviz_file = os.path.join(pkg_share, 'config', 'nav2_view.rviz')

    return LaunchDescription(
        [
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(seeker_launch),
            ),
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(nav2_launch),
                launch_arguments={
                    'map': map_file,
                    'params_file': params_file,
                    'use_sim_time': 'true',
                }.items(),
            ),
            Node(
                package='rviz2',
                executable='rviz2',
                arguments=['-d', rviz_file],
                parameters=[{'use_sim_time': True}],
            ),
        ]
    )
