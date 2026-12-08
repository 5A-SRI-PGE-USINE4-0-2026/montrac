"""Un driver, journal explicite ; ne démarre pas le serveur fictif."""
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from pathlib import Path


def generate_launch_description():
    config = str(Path(get_package_share_directory('montrac_driver')) / 'config/mock_a1.yaml')
    return LaunchDescription([
        DeclareLaunchArgument('namespace', default_value='montrac'),
        DeclareLaunchArgument('config', default_value=config),
        DeclareLaunchArgument('journal_path', description='Chemin absolu du journal préinitialisé de cette instance'),
        Node(package='montrac_driver', executable='montrac_node', name='driver',
             namespace=LaunchConfiguration('namespace'), output='screen',
             parameters=[LaunchConfiguration('config'), {'journal_path': LaunchConfiguration('journal_path')}]),
    ])
