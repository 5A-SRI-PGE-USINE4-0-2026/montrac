"""Profil direct fictif ; namespace YAML sauf surcharge explicite."""
from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from montrac_driver.direct_config import load_config


def setup(context):
    path=LaunchConfiguration('config').perform(context)
    c=load_config(path)
    namespace=LaunchConfiguration('namespace').perform(context) or c['namespace']
    return [Node(package='montrac_driver',executable='direct_montrac_node',namespace=namespace,
                 parameters=[dict(config_path=path,uncertainty_path=LaunchConfiguration('uncertainty_path').perform(context))],output='screen')]


def generate_launch_description():
    default=str(Path(get_package_share_directory('montrac_driver'))/'config/direct_mock.yaml')
    return LaunchDescription([DeclareLaunchArgument('config',default_value=default),
        DeclareLaunchArgument('namespace',default_value=''),DeclareLaunchArgument('uncertainty_path'),OpaqueFunction(function=setup)])
