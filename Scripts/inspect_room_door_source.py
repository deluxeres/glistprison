import json,struct
from pathlib import Path
p=Path('C:/Users/us/Downloads/Meshy_AI_Iron_Cell_Door_20261210_texture.glb')
b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];d=json.loads(b[20:20+n])
print(json.dumps({k:d.get(k) for k in ['nodes','meshes','materials']},indent=2)[:12000])
for i,a in enumerate(d['accessors']):
    print(i,a.get('type'),a.get('count'),a.get('min'),a.get('max'))
