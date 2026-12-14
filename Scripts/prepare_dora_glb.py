"""Combine the owner's matching Dora rigs into one GLB with Idle_15 and Run_02."""
import copy
import json
import struct
from pathlib import Path

def read(path):
    raw=path.read_bytes()
    magic,version,total=struct.unpack_from('<III',raw)
    assert magic==0x46546c67 and version==2 and total==len(raw)
    size,kind=struct.unpack_from('<II',raw,12)
    doc=json.loads(raw[20:20+size])
    offset=20+size
    binary_size,kind=struct.unpack_from('<II',raw,offset)
    assert kind==0x004e4942
    return doc,bytearray(raw[offset+8:offset+8+binary_size])

def prepare():
    root=Path(__file__).resolve().parents[1]
    downloads=Path.home()/'Downloads'
    base,binary=read(downloads/'Meshy_AI_Defiant_Orange_Doll_20261214_animate.glb')
    run,run_binary=read(downloads/'Meshy_AI_Defiant_Orange_Doll_20261214_animate (1).glb')
    assert base['nodes']==run['nodes'] and base['skins']==run['skins'], 'Dora rigs differ.'
    animation=copy.deepcopy(run['animations'][0])
    views,accessors={},{}
    for sampler in animation['samplers']:
        for key in ('input','output'):
            old=sampler[key]
            if old not in accessors:
                accessor=copy.deepcopy(run['accessors'][old])
                assert 'sparse' not in accessor
                view_index=accessor['bufferView']
                if view_index not in views:
                    view=copy.deepcopy(run['bufferViews'][view_index])
                    assert view.get('buffer',0)==0
                    while len(binary)%4:binary.append(0)
                    offset=view.get('byteOffset',0)
                    payload=run_binary[offset:offset+view['byteLength']]
                    view['byteOffset']=len(binary)
                    binary.extend(payload)
                    views[view_index]=len(base['bufferViews'])
                    base['bufferViews'].append(view)
                accessor['bufferView']=views[view_index]
                accessors[old]=len(base['accessors'])
                base['accessors'].append(accessor)
            sampler[key]=accessors[old]
    base['animations'].append(animation)
    base['buffers'][0]['byteLength']=len(binary)
    doc=json.dumps(base,separators=(',',':')).encode()
    doc+=b' '*((-len(doc))%4)
    binary.extend(b'\0'*((-len(binary))%4))
    total=12+8+len(doc)+8+len(binary)
    path=root/'SourceAssets/Characters/Dora/Dora_Idle_Run.glb'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(struct.pack('<III',0x46546c67,2,total)+struct.pack('<II',len(doc),0x4e4f534a)+doc+struct.pack('<II',len(binary),0x004e4942)+binary)
    return path

if __name__=='__main__':print(prepare())
