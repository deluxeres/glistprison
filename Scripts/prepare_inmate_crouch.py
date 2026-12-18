"""Prepare the five supplied crouch motions on the existing inmate rig. Dependencies: numpy, scipy."""
import json,struct,sys,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
R=Path(__file__).resolve().parents[1];DEST=R/'SourceAssets/Characters/InmateCrouch';DEST.mkdir(parents=True,exist_ok=True)
FILES=[Path(x) for x in sys.argv[1:]]
LABELS={'01a28b5e':'CrouchIdle','01a28b5f':'CrouchForward','01a28b61':'CrouchLeft','01a28b62':'CrouchRight','01a28b63':'CrouchBackward'}
assert len(FILES)==5

def glb(raw):
 size=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+size]),raw[28+size:]
def array(d,b,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];return np.frombuffer(b,dtype=np.float32,count=a['count']*{'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
def matrix(n):
 m=np.eye(4);m[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);return m
old,raw=glb((R/'SourceAssets/Characters/InmateV2/Inmate_AllMotions.glb').read_bytes());blob=bytearray(raw);old['animations']=[]
parents={ch:i for i,n in enumerate(old['nodes']) for ch in n.get('children',[])}
def globals_for(nodes):
 out={}
 def get(i):
  if i not in out:out[i]=(get(parents[i]) if i in parents else np.eye(4))@matrix(nodes[i])
  return out[i]
 return [get(i) for i in range(len(nodes))]
oldbind=globals_for(old['nodes'])
def store(a):
 while len(blob)%4:blob.append(0)
 a=np.asarray(a,dtype='<f4');offset=len(blob);blob.extend(a.tobytes());vi=len(old['bufferViews']);old['bufferViews'].append(dict(buffer=0,byteOffset=offset,byteLength=a.nbytes));ai=len(old['accessors']);old['accessors'].append(dict(bufferView=vi,componentType=5126,count=len(a),type={1:'SCALAR',3:'VEC3',4:'VEC4'}[a.shape[1]],min=a.min(0).tolist(),max=a.max(0).tolist()));return ai
report=[]
for file in FILES:
 name=next(v for k,v in LABELS.items() if k in file.name);source=file.read_bytes();d,b=glb(source)
 assert len(d['nodes'])==len(old['nodes']) and all(n.get('children')==o.get('children') for n,o in zip(d['nodes'],old['nodes']))
 newbind=globals_for(d['nodes']);basis=[np.linalg.inv(n)@o for n,o in zip(newbind,oldbind)];assert max(np.linalg.norm(n[:3,3]-o[:3,3]) for n,o in zip(newbind,oldbind))<.0001
 src=d['animations'][0];duration=max(float(array(d,b,s['input'])[-1,0]) for s in src['samplers']);frames=round(duration*30);times=np.linspace(0,duration,frames+1);timeidx=store(times[:,None]);channels={}
 for ch in src['channels']:
  sm=src['samplers'][ch['sampler']];channels[(ch['target']['node'],ch['target']['path'])]=(array(d,b,sm['input']).ravel(),array(d,b,sm['output']))
 result=dict(name=name,samplers=[],channels=[])
 for i,node in enumerate(d['nodes']):
  if (i,'rotation') not in channels:continue
  ti,qu=channels[(i,'rotation')];rot=Slerp(ti,Rotation.from_quat(qu))(np.clip(times,ti[0],ti[-1])).as_matrix();pt,pv=channels[(i,'translation')];pos=np.column_stack([np.interp(times,pt,pv[:,axis]) for axis in range(3)])
  invp=np.linalg.inv(basis[parents[i]]) if i in parents else np.eye(4);mat=np.repeat(np.eye(4)[None],len(times),axis=0);mat[:,:3,:3]=rot;mat[:,:3,3]=pos;converted=invp[None]@mat@basis[i][None]
  for path,values in [('translation',converted[:,:3,3]),('rotation',Rotation.from_matrix(converted[:,:3,:3]).as_quat())]:
   si=len(result['samplers']);result['samplers'].append(dict(input=timeidx,output=store(values),interpolation='LINEAR'));result['channels'].append(dict(sampler=si,target=dict(node=i,path=path)))
 old['animations'].append(result);report.append(dict(clip=name,file=file.name,sha256=hashlib.sha256(source).hexdigest(),duration=duration))
old['buffers']=[dict(byteLength=len(blob))];js=json.dumps(old,separators=(',',':')).encode();js+=b' '*((-len(js))%4);blob+=b'\0'*((-len(blob))%4)
out=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(blob))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(blob),0x004E4942)+blob
(DEST/'Inmate_CrouchMotions.glb').write_bytes(out);(DEST/'sources.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
