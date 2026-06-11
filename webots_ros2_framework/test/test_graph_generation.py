"""Tests for graph generation that do not require ROS or Webots."""

from webots_ros2_framework.graph_generation import build_observation_graph
from webots_ros2_framework.graph_generation import build_scene_graph


def test_scene_graph_contains_each_object():
    graph = build_scene_graph([
        {'id': 7, 'DEF': 'Tiago', 'name': 'robot', 'position': [0, 0, 0]},
        {'id': 8, 'DEF': 'TABLE', 'name': 'table', 'position': [1, 0, 0]},
    ])

    assert [node['id'] for node in graph['nodes']] == ['world', 'Tiago', 'TABLE']
    assert graph['edges'] == [
        {'source': 'world', 'relation': 'contains', 'target': 'Tiago'},
        {'source': 'world', 'relation': 'contains', 'target': 'TABLE'},
    ]


def test_observation_graph_links_robot_location_and_detections():
    scene = build_scene_graph([
        {'DEF': 'Tiago', 'name': 'robot', 'position': [0, 0, 0]},
        {'DEF': 'KITCHEN_LOCATION', 'name': 'kitchen', 'position': [0.1, 0, 0]},
    ])

    graph = build_observation_graph(scene, [{'name': 'cup'}])

    assert graph['observer'] == 'Tiago'
    assert {'source': 'Tiago', 'relation': 'located_at',
            'target': 'KITCHEN_LOCATION', 'distance_m': 0.1} in graph['edges']
    assert {'source': 'Tiago', 'relation': 'observes',
            'target': 'cup'} in graph['edges']


def test_observation_graph_does_not_claim_distant_location():
    scene = build_scene_graph([
        {'DEF': 'Tiago', 'position': [0, 0, 0]},
        {'DEF': 'KITCHEN_LOCATION', 'position': [1, 0, 0]},
    ])

    graph = build_observation_graph(scene, [])

    assert not graph['edges']
    assert graph['metadata']['nearest_location'] == 'KITCHEN_LOCATION'
    assert graph['metadata']['nearest_location_distance_m'] == 1.0
