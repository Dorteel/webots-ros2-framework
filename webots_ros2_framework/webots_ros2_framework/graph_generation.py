"""Pure helpers for creating scene and robot-observation graphs."""

import math

SCHEMA_VERSION = '0.1'
WORLD_NODE_ID = 'world'


def build_scene_graph(objects):
    """Build a graph containing the objects known by the Webots supervisor."""
    nodes = [_world_node()]
    edges = []

    for index, obj in enumerate(objects):
        node = _object_node(obj, index)
        nodes.append(node)
        edges.append({
            'source': WORLD_NODE_ID,
            'relation': 'contains',
            'target': node['id'],
        })

    return {
        'schema_version': SCHEMA_VERSION,
        'graph_type': 'scene',
        'nodes': nodes,
        'edges': edges,
    }


def build_observation_graph(
        scene_graph,
        recognized_objects,
        robot_name='Tiago',
        location_marker='LOCATION',
        location_tolerance_m=0.3,
):
    """Build a graph describing what a robot observes and where it is."""
    scene_nodes = scene_graph.get('nodes', [])
    robot = _find_node(scene_nodes, robot_name)
    observation_nodes = [dict(robot)] if robot else []
    edges = []

    location_match = _nearest_location(
        robot,
        scene_nodes,
        location_marker,
        location_tolerance_m,
    )
    if location_match['location'] is not None:
        location = location_match['location']
        observation_nodes.append(dict(location))
        edges.append({
            'source': robot['id'],
            'relation': 'located_at',
            'target': location['id'],
            'distance_m': location_match['distance_m'],
        })

    for index, recognized in enumerate(recognized_objects or []):
        node = _recognized_node(recognized, index)
        observation_nodes.append(node)
        if robot:
            edges.append({
                'source': robot['id'],
                'relation': 'observes',
                'target': node['id'],
            })

    return {
        'schema_version': SCHEMA_VERSION,
        'graph_type': 'observation',
        'observer': robot['id'] if robot else None,
        'nodes': _deduplicate_nodes(observation_nodes),
        'edges': edges,
        'metadata': {
            'location_tolerance_m': location_tolerance_m,
            'nearest_location': location_match['nearest_location'],
            'nearest_location_distance_m': location_match['nearest_distance_m'],
        },
    }


def _world_node():
    return {'id': WORLD_NODE_ID, 'type': 'world', 'name': 'world'}


def _object_node(obj, index):
    node = dict(obj)
    node['id'] = _stable_id(
        obj.get('DEF'),
        obj.get('name'),
        obj.get('id'),
        fallback=f'object_{index}',
    )
    node['type'] = obj.get('type', 'object')
    return node


def _recognized_node(recognized, index):
    if isinstance(recognized, dict):
        node = dict(recognized)
        node['id'] = _stable_id(
            recognized.get('id'),
            recognized.get('DEF'),
            recognized.get('name'),
            fallback=f'recognized_{index}',
        )
        node['type'] = recognized.get('type', 'recognized_object')
        return node

    return {
        'id': f'recognized_{index}',
        'type': 'recognized_object',
        'value': recognized,
    }


def _stable_id(*candidates, fallback):
    for candidate in candidates:
        if candidate not in (None, '', 'none', 'unknown'):
            return str(candidate)
    return fallback


def _find_node(nodes, name):
    for node in nodes:
        if name in (node.get('id'), node.get('DEF'), node.get('name')):
            return node
    return None


def _nearest_location(robot, nodes, marker, tolerance_m):
    result = {
        'location': None,
        'nearest_location': None,
        'distance_m': None,
        'nearest_distance_m': None,
    }
    if robot is None or not _is_position(robot.get('position')):
        return result

    nearest = None
    nearest_distance = None
    for node in nodes:
        if marker not in str(node.get('DEF', '')):
            continue
        if not _is_position(node.get('position')):
            continue
        distance = math.dist(robot['position'][:2], node['position'][:2])
        if nearest_distance is None or distance < nearest_distance:
            nearest = node
            nearest_distance = distance

    if nearest is None:
        return result

    rounded_distance = round(nearest_distance, 3)
    result['nearest_location'] = nearest['id']
    result['nearest_distance_m'] = rounded_distance
    if nearest_distance <= tolerance_m:
        result['location'] = nearest
        result['distance_m'] = rounded_distance
    return result


def _is_position(value):
    return isinstance(value, (list, tuple)) and len(value) >= 2


def _deduplicate_nodes(nodes):
    unique = {}
    for node in nodes:
        unique[node['id']] = node
    return list(unique.values())
