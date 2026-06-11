"""Launch the PDDL kitchen and the scene graph service."""

import os

from ament_index_python.packages import get_package_share_directory
import launch
from launch import LaunchDescription
from webots_ros2_driver.webots_controller import WebotsController
from webots_ros2_driver.webots_launcher import WebotsLauncher


def generate_launch_description():
    package_dir = get_package_share_directory('webots_ros2_framework')
    world = os.path.join(package_dir, 'worlds', 'pddl_kitchen.wbt')
    supervisor_urdf = os.path.join(
        package_dir,
        'resource',
        'graph_supervisor.urdf',
    )
    tiago_camera_urdf = os.path.join(
        package_dir,
        'resource',
        'tiago_camera.urdf',
    )

    webots = WebotsLauncher(
        world=world,
        ros2_supervisor=True,
    )

    graph_supervisor = WebotsController(
        robot_name='Ros2Supervisor',
        parameters=[{'robot_description': supervisor_urdf}],
    )

    tiago_camera = WebotsController(
        robot_name='Tiago',
        parameters=[{'robot_description': tiago_camera_urdf}],
    )

    stop_launch_when_webots_exits = launch.actions.RegisterEventHandler(
        launch.event_handlers.OnProcessExit(
            target_action=webots,
            on_exit=[launch.actions.EmitEvent(event=launch.events.Shutdown())],
        )
    )

    return LaunchDescription([
        webots,
        graph_supervisor,
        tiago_camera,
        stop_launch_when_webots_exits,
    ])
