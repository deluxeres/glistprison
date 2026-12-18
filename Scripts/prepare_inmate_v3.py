"""Convert the owner's UE-labelled GLB joint bases to the existing inmate rig, preserving world poses.
Authoring dependencies: numpy, scipy. Run with the path to the downloaded ZIP as the first argument.
"""
import json,struct,zipfile,sys,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
R=Path(__file__).resolve().parents[1]
ZIP=Path(sys.argv[1]);DEST=R/'SourceAssets/Characters/InmateV3';DEST.mkdir(parents=True,exist_ok=True)
names=['Idle_11','Walking','Running','Walk_Backward','Idle_Turn_Left','Idle_Turn_Right','Regular_Jump','Back_Jump']
def glb(raw):
 size=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+size]),raw[28+size:]
def array(d,b,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];return np.frombuffer(b,dtype=np.float32,count=a['count']*{'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
def matrix(n):
 m=np.eye(4);m[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);return m
old,raw=glb((R/'SourceAssets/Characters/InmateV2/Inmate_AllMotions.glb').read_bytes());blob=bytearray(raw)
parents={ch:i for i,n in enumerate(old['nodes']) for ch in n.get('children',[])}
def globals_for(nodes):
 out={}
 def get(i):
  if i not in out:out[i]=(get(parents[i]) if i in parents else np.eye(4))@matrix(nodes[i])
  return out[i]
 return [get(i) for i in range(len(nodes))]
oldbind=globals_for(old['nodes']);old['animations']=[];report=[]
def store(a):
 while len(blob)%4:blob.append(0)
 a=np.asarray(a,dtype='<f4');offset=len(blob);blob.extend(a.tobytes());vi=len(old['bufferViews']);old['bufferViews'].append(dict(buffer=0,byteOffset=offset,byteLength=a.nbytes));ai=len(old['accessors']);old['accessors'].append(dict(bufferView=vi,componentType=5126,count=len(a),type={1:'SCALAR',3:'VEC3',4:'VEC4'}[a.shape[1]],min=a.min(0).tolist(),max=a.max(0).tolist()));return ai
with zipfile.ZipFile(ZIP) as z:
 for name in names:
  item=next(i for i in z.infolist() if i.filename.endswith('_'+name+'.glb'));d,b=glb(z.read(item));assert len(d['nodes'])==len(old['nodes']);assert all(n.get('children')==o.get('children') for n,o in zip(d['nodes'],old['nodes']))
  newbind=globals_for(d['nodes']);basis=[np.linalg.inv(n)@o for n,o in zip(newbind,oldbind)]
  max_bind_difference=max(float(np.linalg.norm(n[:3,3]-o[:3,3])) for n,o in zip(newbind,oldbind));assert max_bind_difference<.0001,max_bind_difference
  src=d['animations'][0];duration=max(float(array(d,b,s['input'])[-1,0]) for s in src['samplers']);frames=round(duration*30);times=np.linspace(0,duration,frames+1);timeidx=store(times[:,None]);channels={}
  for ch in src['channels']:
   sm=src['samplers'][ch['sampler']];channels[(ch['target']['node'],ch['target']['path'])]=(array(d,b,sm['input']).ravel(),array(d,b,sm['output']))
  result=dict(name=name,samplers=[],channels=[])
  for i,node in enumerate(d['nodes']):
   if (i,'rotation') not in channels:continue
   ti,qu=channels[(i,'rotation')];rot=Slerp(ti,Rotation.from_quat(qu))(np.clip(times,ti[0],ti[-1])).as_matrix()
   pt,pv=channels[(i,'translation')];pos=np.column_stack([np.interp(times,pt,pv[:,axis]) for axis in range(3)])
   qp=basis[parents[i]] if i in parents else np.eye(4);invp=np.linalg.inv(qp);qc=basis[i]
   mat=np.repeat(np.eye(4)[None],len(times),axis=0);mat[:,:3,:3]=rot;mat[:,:3,3]=pos
   converted=invp[None]@mat@qc[None]
   for path,values in [('translation',converted[:,:3,3]),('rotation',Rotation.from_matrix(converted[:,:3,:3]).as_quat())]:
    si=len(result['samplers']);result['samplers'].append(dict(input=timeidx,output=store(values),interpolation='LINEAR'));result['channels'].append(dict(sampler=si,target=dict(node=i,path=path)))
  old['animations'].append(result);report.append(dict(clip=name,duration=duration,keys=frames+1,max_bind_position_difference_m=max_bind_difference,archive_entry=item.filename))
old['buffers']=[dict(byteLength=len(blob))];js=json.dumps(old,separators=(',',':')).encode();js+=b' '*((-len(js))%4);blob+=b'\0'*((-len(blob))%4)
out=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(blob))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(blob),0x004E4942)+blob
(DEST/'Inmate_SelectedMotions.glb').write_bytes(out);(DEST/'conversion.json').write_text(json.dumps(dict(source_zip=ZIP.name,source_sha256=hashlib.sha256(ZIP.read_bytes()).hexdigest(),joint_mapping={n['name']:o['name'] for n,o in zip(d['nodes'],old['nodes'])},clips=report),indent=2))
print(json.dumps(report,indent=2));print('Saved',len(out))
