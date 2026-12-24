"""Prepare the supplied sleep clip and first-person forearm meshes from the project rigs."""
import argparse
import copy
import json
import struct
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
CHARACTERS = ROOT / 'SourceAssets/Characters'
DESTINATION = CHARACTERS / 'FirstPersonInteractions'
DIMENSIONS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
FORMATS = {5121: '<u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}


def read_glb(path):
    raw = path.read_bytes()
    length, = struct.unpack_from('<I', raw, 12)
    return json.loads(raw[20:20 + length]), raw[28 + length:]


def write_glb(path, document, buffer):
    buffer += bytes(-len(buffer) % 4)
    document['buffers'] = [{'byteLength': len(buffer)}]
    encoded = json.dumps(document, separators=(',', ':')).encode()
    encoded += b' ' * (-len(encoded) % 4)
    path.write_bytes(
        struct.pack('<III', 0x46546C67, 2, 28 + len(encoded) + len(buffer))
        + struct.pack('<II', len(encoded), 0x4E4F534A) + encoded
        + struct.pack('<II', len(buffer), 0x004E4942) + buffer
    )


def accessor(document, raw, index):
    entry = document['accessors'][index]
    view = document['bufferViews'][entry['bufferView']]
    dtype = np.dtype(FORMATS[entry['componentType']])
    width = DIMENSIONS[entry['type']]
    start = view.get('byteOffset', 0) + entry.get('byteOffset', 0)
    return np.ndarray(
        (entry['count'], width), dtype, raw, start,
        (view.get('byteStride', dtype.itemsize * width), dtype.itemsize)
    )


def world_matrices(document):
    parents = {child: index for index, node in enumerate(document['nodes']) for child in node.get('children', [])}
    cache = {}

    def transform(index):
        if index not in cache:
            node = document['nodes'][index]
            x, y, z, w = node.get('rotation', [0, 0, 0, 1])
            matrix = np.eye(4)
            matrix[:3, :3] = np.array([
                [1 - 2 * (y*y + z*z), 2 * (x*y - z*w), 2 * (x*z + y*w)],
                [2 * (x*y + z*w), 1 - 2 * (x*x + z*z), 2 * (y*z - x*w)],
                [2 * (x*z - y*w), 2 * (y*z + x*w), 1 - 2 * (x*x + y*y)],
            ]) * node.get('scale', [1, 1, 1])
            matrix[:3, 3] = node.get('translation', [0, 0, 0])
            cache[index] = transform(parents[index]) @ matrix if index in parents else matrix
        return cache[index]

    return [transform(index) for index in range(len(document['nodes']))]


def prepare_sleep(path):
    document, raw = read_glb(path)
    assert [clip['name'] for clip in document['animations']] == ['Sleep_Normally']
    required = set()
    for mesh in document['meshes']:
        for primitive in mesh['primitives']:
            primitive.pop('material', None)
            required.update(primitive['attributes'].values())
            required.add(primitive['indices'])
    for skin in document['skins']:
        required.add(skin['inverseBindMatrices'])
    for clip in document['animations']:
        for sampler in clip['samplers']:
            required.update((sampler['input'], sampler['output']))
    # Keep accessor indices stable and omit texture and material data.
    views = {document['accessors'][i]['bufferView'] for i in required}
    buffer = bytearray()
    for index, view in enumerate(document['bufferViews']):
        original_offset = view.get('byteOffset', 0)
        if index in views:
            buffer.extend(bytes(-len(buffer) % 4))
            view['byteOffset'] = len(buffer)
            buffer.extend(raw[original_offset:original_offset + view['byteLength']])
    document['bufferViews'] = [view for index, view in enumerate(document['bufferViews']) if index in views]
    mapping = {old: new for new, old in enumerate(sorted(views))}
    for entry in document['accessors']:
        entry['bufferView'] = mapping[entry['bufferView']]
    for key in ('images', 'textures', 'samplers', 'materials', 'extensionsUsed', 'extensionsRequired'):
        document.pop(key, None)
    write_glb(DESTINATION / 'InmateSleep.glb', document, buffer)


def prepare_forearms(path, character):
    source, raw = read_glb(path)
    primitive = source['meshes'][0]['primitives'][0]
    attributes = {name: accessor(source, raw, index) for name, index in primitive['attributes'].items()}
    faces = accessor(source, raw, primitive['indices']).reshape(-1, 3)
    nodes = source['nodes']
    skeleton = source['skins'][0]['joints']
    bind = world_matrices(source)
    model = next(bind[index] for index, node in enumerate(nodes) if node.get('mesh') == 0)
    points = attributes['POSITION'] @ model[:3, :3].T + model[:3, 3]
    normals = attributes['NORMAL'] @ np.linalg.inv(model[:3, :3])
    side = 'Right'
    forearm = next(i for i, n in enumerate(nodes) if n['name'].endswith(':'+side+'ForeArm'))
    hand = next(i for i, n in enumerate(nodes) if n['name'].endswith(':'+side+'Hand'))
    arm_joints = [
        i for i, node_index in enumerate(skeleton)
        if node_index == forearm or nodes[node_index]['name'].split(':')[-1].startswith(side+'Hand')
    ]
    elbow = bind[forearm][:3, 3]
    forward = bind[hand][:3, 3] - elbow
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    axes = np.stack((right, up, -forward), axis=1)
    arm_weights = np.sum(attributes['WEIGHTS_0'] * np.isin(attributes['JOINTS_0'], arm_joints), axis=1)
    selected = faces[np.mean(arm_weights[faces], axis=1) > .62]
    used, indices = np.unique(selected.flatten(), return_inverse=True)
    assert len(indices) > 90
    pos = (points[used] - elbow) @ axes
    norm = normals[used] @ axes
    norm /= np.linalg.norm(norm, axis=1, keepdims=True)
    arrays = (pos, norm, attributes['TEXCOORD_0'][used], indices[:, None])
    document = {
        'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
        'nodes': [{'name': f'{character}_{side}Forearm', 'mesh': 0}],
        'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3}]}],
        'bufferViews': [], 'accessors': [],
    }
    buffer = bytearray()
    for index, array in enumerate(arrays):
        data = array.astype('<u4' if index == 3 else '<f4')
        buffer.extend(bytes(-len(buffer) % 4))
        document['bufferViews'].append(dict(buffer=0, byteOffset=len(buffer), byteLength=data.nbytes))
        buffer.extend(data.tobytes())
        document['accessors'].append(dict(
            bufferView=index, componentType=5125 if index == 3 else 5126,
            count=len(data), type=('VEC3', 'VEC3', 'VEC2', 'SCALAR')[index],
            min=data.min(axis=0).tolist(), max=data.max(axis=0).tolist()
        ))
    name = f'{character}_{side}Forearm'
    write_glb(DESTINATION / f'{name}.glb', document, buffer)
    print(name, len(indices)//3, np.round(pos.min(axis=0), 3), np.round(pos.max(axis=0), 3))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sleep_glb', type=Path)
    args = parser.parse_args()
    DESTINATION.mkdir(exist_ok=True)
    prepare_sleep(args.sleep_glb)
    prepare_forearms(CHARACTERS/'InmateV2/Inmate_AllMotions.glb', 'Inmate')
    prepare_forearms(CHARACTERS/'Mischief/Mischief_Walks.glb', 'Mischief')
