"""Pack supplied Mixamo motions onto the existing girl's identical bind rig."""
import copy
import hashlib
import json
import struct
from pathlib import Path

root = Path(__file__).resolve().parents[1]
dest = root / 'SourceAssets/Characters/Mischief/OwnMotions'
dest.mkdir(parents=True, exist_ok=True)
downloads = Path.home() / 'Downloads'
sources = {'Running': 'Running', '01a28e5b': 'CrouchForward',
           '01a28e5c': 'CrouchLeft', '01a28e5e': 'CrouchRight'}

def load(path):
    raw = path.read_bytes()
    size = struct.unpack_from('<I', raw, 12)[0]
    return json.loads(raw[20:20 + size]), raw[28 + size:]

data, binary = load(root / 'SourceAssets/Characters/Mischief/Mischief_Walks.glb')
blob = bytearray(binary)
data['animations'] = []
report = []
for identifier, name in sources.items():
    matches = list(downloads.glob('Meshy_AI_Mischief_in_Orange_20261219_animated_mixamo_*' + identifier + '*.glb'))
    assert len(matches) == 1, (identifier, matches)
    path = matches[0]
    src, buf = load(path)
    assert src['nodes'] == data['nodes'], 'Bind rig changed: retarget explicitly instead'
    animation = copy.deepcopy(src['animations'][0])
    animation['name'] = name
    remap = {}
    for sampler in animation['samplers']:
        for field in ('input', 'output'):
            old = sampler[field]
            if old not in remap:
                accessor = copy.deepcopy(src['accessors'][old])
                view = src['bufferViews'][accessor['bufferView']]
                assert 'byteStride' not in view
                while len(blob) % 4:
                    blob.append(0)
                offset = len(blob)
                start = view.get('byteOffset', 0)
                blob.extend(buf[start:start + view['byteLength']])
                accessor['bufferView'] = len(data['bufferViews'])
                data['bufferViews'].append(dict(buffer=0, byteOffset=offset, byteLength=view['byteLength']))
                remap[old] = len(data['accessors'])
                data['accessors'].append(accessor)
            sampler[field] = remap[old]
    data['animations'].append(animation)
    report.append(dict(clip=name, file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
data['buffers'] = [dict(byteLength=len(blob))]
js = json.dumps(data, separators=(',', ':')).encode()
js += b' ' * (-len(js) % 4)
blob += b'\0' * (-len(blob) % 4)
output = struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob))
output += struct.pack('<II', len(js), 0x4E4F534A) + js
output += struct.pack('<II', len(blob), 0x004E4942) + blob
(dest / 'Mischief_OwnMotions.glb').write_bytes(output)
(dest / 'sources.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
