# ROS 2 Webots Graph Framework

This repository is an early-stage helper for generating:

- **scene graphs** from objects visible to a Webots supervisor;
- **observation graphs** from a robot, its nearest named location, and its
  recognition detections.

The graph generation code is independent of ROS 2 and Webots. The
`webots_ros2_framework.oracle.Oracle` class is a thin
[`webots_ros2_driver`](https://github.com/cyberbotics/webots_ros2) plugin that
collects simulator state and exposes graph snapshots through ROS 2 services.

## Graph Format

Graphs are JSON documents with `nodes` and directed `edges`. Scene graphs link
the `world` node to each known object with `contains`. Observation graphs use
`located_at` and `observes` relations.

At present, scene graphs contain **top-level Webots nodes only**. Nested node
traversal and semantic spatial relations such as `on`, `inside`, and `near`
still need to be designed.

## ROS 2 Services

Build the package and launch the kitchen simulation:

```bash
cd ~/ros2_phd
colcon build --packages-select webots_ros2_framework
source install/setup.bash
ros2 launch webots_ros2_framework simulation.launch.py
```

In another sourced terminal, create a scene graph:

```bash
ros2 service call /oracle/get_scene_graph std_srvs/srv/Trigger
```

The launch file also enables Tiago's RGB camera. View its ROS 2 topic with:

```bash
ros2 topic echo /head_front_camera/rgb/image_raw
```

Graphs are written to `~/.ros/webots_ros2_framework` by default. Set
`WEBOTS_GRAPH_OUTPUT_DIR` or the plugin's `output_dir` property to override it.

The observation plugin expects a `std_srvs/srv/Trigger` detection service at
`/Tiago/builtin_recognition/detections`. Its response message must contain a
JSON list. This service name can be overridden with the plugin's
`detections_service` property.

The launch file starts a camera-only controller for Tiago. It does not start
navigation or motor controllers. The world also has no named `LOCATION` nodes,
so robot-location observations are not meaningful yet.

## Development

Build from the ROS 2 workspace root:

```bash
colcon build --packages-select webots_ros2_framework
colcon test --packages-select webots_ros2_framework
colcon test-result --verbose
```
