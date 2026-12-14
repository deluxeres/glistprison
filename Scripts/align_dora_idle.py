"""Bake Dora's idle upright and ground its boot soles. Requires numpy, run outside UE."""
import copy
import json
import math
import struct
from pathlib import Path
import numpy as np
from prepare_dora_glb import read

def rotation(q):
    x,y,z,w=np.array(q)/np.linalg.norm(q)
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                     [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                     [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])

def quaternion(m):
    # Stable matrix-to-quaternion conversion, including 180-degree rotations.
    candidates=np.array([1+m[0,0]-m[1,1]-m[2,2],1-m[0,0]+m[1,1]-m[2,2],1-m[0,0]-m[1,1]+m[2,2],1+np.trace(m)])
    i=int(np.argmax(candidates));q=np.zeros(4);q[i]=math.sqrt(max(0,candidates[i]))*.5
    k=4*q[i]
    if i==3:q[:3]=[(m[2,1]-m[1,2])/k,(m[0,2]-m[2,0])/k,(m[1,0]-m[0,1])/k]
    elif i==0:q[1:]=[(m[0,1]+m[1,0])/k,(m[0,2]+m[2,0])/k,(m[2,1]-m[1,2])/k]
    elif i==1:q[[0,2,3]]=[(m[0,1]+m[1,0])/k,(m[1,2]+m[2,1])/k,(m[0,2]-m[2,0])/k]
    else:q[[0,1,3]]=[(m[0,2]+m[2,0])/k,(m[1,2]+m[2,1])/k,(m[1,0]-m[0,1])/k]
    return q/np.linalg.norm(q)

def align():
    root=Path(__file__).resolve().parents[1]
    doc,binary=read(root/'SourceAssets/Characters/Dora/Dora_Motions.glb')
    def values(index):
        a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
        dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        item=np.dtype(dtype).itemsize
        data=np.ndarray((a['count'],dim),dtype=dtype,buffer=binary,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',dim*item),item)).copy()
        if a.get('normalized') and a['componentType']!=5126:data=data/np.iinfo(dtype).max
        return data
    anim=next(a for a in doc['animations'] if a['name']=='Idle_9')
    tracks={}
    for channel in anim['channels']:
        sampler=anim['samplers'][channel['sampler']]
        tracks[channel['target']['node'],channel['target']['path']]=(values(sampler['input'])[:,0],values(sampler['output']))
    parents={child:i for i,n in enumerate(doc['nodes']) for child in n.get('children',[])}
    names={n.get('name'):i for i,n in enumerate(doc['nodes'])}
    hips=names['mixamorig:Hips'];neck=names['mixamorig:Neck']
    feet=[names['mixamorig:LeftFoot'],names['mixamorig:RightFoot']]
    def pose(t):
        local=[]
        for i,node in enumerate(doc['nodes']):
            props={}
            for path,default in [('translation',[0,0,0]),('rotation',[0,0,0,1]),('scale',[1,1,1])]:
                if (i,path) in tracks:
                    times,data=tracks[i,path];j=max(0,min(len(times)-2,np.searchsorted(times,t)-1));alpha=np.clip((t-times[j])/(times[j+1]-times[j]),0,1)
                    a,b=data[j],data[j+1]
                    if path=='rotation' and np.dot(a,b)<0:b=-b
                    props[path]=a*(1-alpha)+b*alpha
                else:props[path]=node.get(path,default)
            m=np.eye(4);m[:3,:3]=rotation(props['rotation'])*props['scale'];m[:3,3]=props['translation'];local.append(m)
        world={}
        def cs(i):
            if i not in world:world[i]=(cs(parents[i])@local[i]) if i in parents else local[i]
            return world[i]
        for i in range(len(local)):cs(i)
        return local,world
    duration=max(float(times[-1]) for times,data in tracks.values())
    times=np.linspace(0,duration,round(duration*60)+1)
    poses=[pose(t) for t in times]
    axes=[]
    for local,world in poses:
        anchor=(world[feet[0]][:3,3]+world[feet[1]][:3,3])*.5
        axes.append(world[neck][:3,3]-anchor)
    axis=np.mean(axes,axis=0);axis/=np.linalg.norm(axis);up=np.array([0.,1.,0.])
    cross=np.cross(axis,up);q=np.r_[cross,1+np.dot(axis,up)];q/=np.linalg.norm(q);correction=rotation(q)
    primitive=doc['meshes'][0]['primitives'][0];attributes=primitive['attributes']
    positions=values(attributes['POSITION']);mask=positions[:,1]<.22
    positions=np.c_[positions[mask],np.ones(np.count_nonzero(mask))]
    joints=values(attributes['JOINTS_0'])[mask].astype(int);weights=values(attributes['WEIGHTS_0'])[mask];weights/=weights.sum(axis=1,keepdims=True)
    skin=doc['skins'][0];inverse=values(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    output={hips:{'translation':[],'rotation':[]},feet[0]:{'rotation':[]},feet[1]:{'rotation':[]}}
    before_heights=[];after_heights=[];after_angles=[]
    for local,world in poses:
        pivot=(world[feet[0]][:3,3]+world[feet[1]][:3,3])*.5
        transform=np.eye(4);transform[:3,:3]=correction;transform[:3,3]=pivot-correction@pivot
        adjusted={i:transform@world[i] for i in world}
        # Keep the boots' original orientation while straightening the body.
        for foot in feet:
            adjusted[foot][:3,:3]=world[foot][:3,:3]
            def children(parent):
                for child in doc['nodes'][parent].get('children',[]):
                    adjusted[child]=adjusted[parent]@local[child];children(child)
            children(foot)
        def sole_height(bones):
            matrices=np.array([bones[i] for i in skin['joints']])@inverse
            vertices=np.einsum('vkij,vj->vki',matrices[joints],positions)
            return float(np.min(np.sum(vertices*weights[:,:,None],axis=1)[:,1]))
        before_heights.append(sole_height(world))
        height=sole_height(adjusted)
        for m in adjusted.values():m[1,3]-=height
        after_heights.append(sole_height(adjusted))
        parent=adjusted[parents[hips]] if parents.get(hips) in adjusted else np.eye(4)
        # The rig parent stays fixed; only the hips and foot rotations are baked.
        parent=world[parents[hips]] if hips in parents else np.eye(4)
        hip_local=np.linalg.inv(parent)@adjusted[hips]
        output[hips]['translation'].append(hip_local[:3,3]);output[hips]['rotation'].append(quaternion(hip_local[:3,:3]))
        for foot in feet:
            foot_local=np.linalg.inv(adjusted[parents[foot]])@adjusted[foot]
            output[foot]['rotation'].append(quaternion(foot_local[:3,:3]))
        v=adjusted[neck][:3,3]-(adjusted[feet[0]][:3,3]+adjusted[feet[1]][:3,3])*.5
        after_angles.append(math.degrees(math.atan2(np.linalg.norm(v[[0,2]]),v[1])))
    result=copy.deepcopy(anim)
    result['channels']=[c for c in result['channels'] if not (c['target']['node'] in output and c['target']['path'] in output[c['target']['node']])]
    def append(data,kind):
        while len(binary)%4:binary.append(0)
        data=np.asarray(data,dtype='<f4');offset=len(binary);binary.extend(data.tobytes())
        view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':data.nbytes})
        accessor={'bufferView':view,'componentType':5126,'count':len(data),'type':kind}
        if kind=='SCALAR':accessor.update(min=[float(data.min())],max=[float(data.max())])
        index=len(doc['accessors']);doc['accessors'].append(accessor);return index
    time_accessor=append(times,'SCALAR')
    for node,paths in output.items():
        for path,data in paths.items():
            if path=='rotation':
                for i in range(1,len(data)):
                    if np.dot(data[i-1],data[i])<0:data[i]=-data[i]
            sampler=len(result['samplers']);result['samplers'].append({'input':time_accessor,'output':append(data,'VEC4' if path=='rotation' else 'VEC3'),'interpolation':'LINEAR'})
            result['channels'].append({'sampler':sampler,'target':{'node':node,'path':path}})
    result['name']='Idle_9_Aligned';doc['animations']=[result]
    doc['buffers'][0]['byteLength']=len(binary)
    payload=json.dumps(doc,separators=(',',':')).encode();payload+=b' '*((-len(payload))%4);binary.extend(b'\0'*((-len(binary))%4))
    dest=root/'SourceAssets/Characters/Dora/Dora_Idle_Aligned.glb'
    dest.write_bytes(struct.pack('<III',0x46546c67,2,28+len(payload)+len(binary))+struct.pack('<II',len(payload),0x4e4f534a)+payload+struct.pack('<II',len(binary),0x004e4942)+binary)
    report={'correction_degrees':math.degrees(math.acos(np.clip(np.dot(axis,up),-1,1))),'sole_height_before_cm':[min(before_heights)*100,max(before_heights)*100],'sole_height_after_cm':[min(after_heights)*100,max(after_heights)*100],'upright_angle_after_degrees':[min(after_angles),max(after_angles)],'frames':len(times)}
    (root/'Saved/dora_alignment_geometry.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

if __name__=='__main__':align()
