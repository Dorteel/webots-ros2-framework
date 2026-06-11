"""Webots supervisor plugin exposing scene and observation graph services."""

import json
import os
from pathlib import Path
from time import time_ns

import rclpy
from std_srvs.srv import Trigger

from webots_ros2_framework.graph_generation import build_observation_graph
from webots_ros2_framework.graph_generation import build_scene_graph

DEFAULT_OUTPUT_DIR = Path(__file__).parents[2] / 'scene_graphs'

GET_SCENE_GRAPH_SERVICE = '/oracle/get_scene_graph'
GET_OBSERVATION_GRAPH_SERVICE = '/oracle/get_observation_graph'
DETECTIONS_SERVICE = '/Tiago/builtin_recognition/detections'
CACHE_PERIOD_SECONDS = 0.25


class Oracle:
    """Create graph snapshots from a Webots supervisor and robot detections."""

    def init(self, webots_node, properties):
        """Initialize the Webots driver plugin."""
        self._robot = webots_node.robot
        self._output_dir = Path(
            properties.get(
                'output_dir',
                os.environ.get('WEBOTS_GRAPH_OUTPUT_DIR', DEFAULT_OUTPUT_DIR),
            )
        ).expanduser()
        self._robot_name = properties.get('robot_name', 'Tiago')
        self._location_marker = properties.get('location_marker', 'LOCATION')
        self._world_objects = []
        self._recognized_objects = []
        self._last_cache_update_time = -1.0
        self._last_detection_request_time = -1.0
        self._detection_request = None

        if not rclpy.ok():
            rclpy.init(args=None)
        self._node = rclpy.create_node('webots_graph_oracle')
        self._detection_client = self._node.create_client(
            Trigger,
            properties.get('detections_service', DETECTIONS_SERVICE),
        )
        self._node.create_service(
            Trigger,
            GET_SCENE_GRAPH_SERVICE,
            self._handle_get_scene_graph,
        )
        self._node.create_service(
            Trigger,
            GET_OBSERVATION_GRAPH_SERVICE,
            self._handle_get_observation_graph,
        )
        self._node.get_logger().info('Webots graph oracle initialized.')

    def step(self):
        """Process ROS callbacks and refresh cached simulator state."""
        rclpy.spin_once(self._node, timeout_sec=0)
        self._update_world_cache()
        self._update_recognized_objects()

    def _handle_get_scene_graph(self, request, response):
        del request
        return self._write_service_response(
            response,
            'scene_graph.json',
            lambda: build_scene_graph(self._require_world_cache()),
        )

    def _handle_get_observation_graph(self, request, response):
        del request

        def graph_factory():
            scene_graph = build_scene_graph(self._require_world_cache())
            return build_observation_graph(
                scene_graph,
                self._recognized_objects,
                robot_name=self._robot_name,
                location_marker=self._location_marker,
            )

        filename = f'observation_graph_{time_ns()}.json'
        return self._write_service_response(response, filename, graph_factory)

    def _write_service_response(self, response, filename, graph_factory):
        try:
            output_path = self._write_graph(filename, graph_factory())
        except Exception as exc:
            response.success = False
            response.message = f'Could not write graph: {exc}'
            self._node.get_logger().error(response.message)
            return response

        response.success = True
        response.message = str(output_path)
        self._node.get_logger().info(f'Wrote graph to {output_path}')
        return response

    def _write_graph(self, filename, graph):
        self._output_dir.mkdir(parents=True, exist_ok=True)
        output_path = self._output_dir / filename
        output_path.write_text(
            json.dumps(graph, indent=2, sort_keys=True) + '\n',
            encoding='utf-8',
        )
        return output_path

    def _update_world_cache(self):
        now = self._robot.getTime()
        if now - self._last_cache_update_time < CACHE_PERIOD_SECONDS:
            return
        try:
            self._world_objects = self._get_top_level_objects()
            self._last_cache_update_time = now
        except Exception as exc:
            self._node.get_logger().warning(
                f'Could not update world state cache: {exc}'
            )

    def _require_world_cache(self):
        if not self._world_objects:
            self._update_world_cache()
        if not self._world_objects:
            raise RuntimeError('World state cache is not ready yet.')
        return self._world_objects

    def _get_top_level_objects(self):
        children = self._robot.getRoot().getField('children')
        return [
            self._describe_node(children.getMFNode(index))
            for index in range(children.getCount())
            if children.getMFNode(index) is not None
        ]

    def _describe_node(self, node):
        return {
            'id': self._safe_call(node.getId, 'unknown'),
            'DEF': self._safe_call(node.getDef, 'none') or 'none',
            'name': self._safe_name(node),
            'position': self._safe_translation(node),
        }

    def _update_recognized_objects(self):
        if self._detection_request is not None:
            if not self._detection_request.done():
                return
            try:
                response = self._detection_request.result()
                if response.success:
                    self._recognized_objects = json.loads(response.message)
                else:
                    self._node.get_logger().warning(response.message)
            except Exception as exc:
                self._node.get_logger().warning(
                    f'Could not call detections service: {exc}'
                )
            self._detection_request = None

        now = self._robot.getTime()
        if now - self._last_detection_request_time < CACHE_PERIOD_SECONDS:
            return
        if not self._detection_client.service_is_ready():
            return

        self._last_detection_request_time = now
        self._detection_request = self._detection_client.call_async(
            Trigger.Request()
        )

    @classmethod
    def _safe_name(cls, node):
        field = cls._safe_call(lambda: node.getField('name'), None)
        return cls._safe_call(field.getSFString, 'none') if field else 'none'

    @classmethod
    def _safe_translation(cls, node):
        field = cls._safe_call(lambda: node.getField('translation'), None)
        position = cls._safe_call(field.getSFVec3f, None) if field else None
        return [round(value, 3) for value in position] if position else None

    @staticmethod
    def _safe_call(function, fallback):
        try:
            return function()
        except Exception:
            return fallback
