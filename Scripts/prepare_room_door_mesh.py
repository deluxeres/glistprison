"""Inspect and cut real grille openings while retaining UV properties."""
import json,struct,shutil
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import manifold3d as md
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/RoomDoor';OUT.mkdir(parents=True,exist_ok=True)
source=OUT/'Original.glb'
if not source.exists():source=Path('C:/Users/us/Downloads/Meshy_AI_Iron_Cell_Door_20261210_texture.glb')
if not (OUT/'Original.glb').exists():shutil.copy2(source,OUT/'Original.glb')
b=source.read_bytes();size=struct.unpack_from('<I',b,12)[0];doc=json.loads(b[20:20+size]);binary=memoryview(b)[28+size:]
def values(idx):
    a=doc['accessors'][idx];v=doc['bufferViews'][a['bufferView']]
    n={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
    dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
    return np.ndarray((a['count'],n),dtype=dtype,buffer=binary,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',np.dtype(dtype).itemsize*n),np.dtype(dtype).itemsize)).copy()
pr=doc['meshes'][0]['primitives'][0];attrs=pr['attributes']
v=values(attrs['POSITION']);uv=values(attrs['TEXCOORD_0']);norm=values(attrs['NORMAL']);faces=values(pr['indices']).reshape(-1,3)
for i,im in enumerate(doc['images']):
    view=doc['bufferViews'][im['bufferView']];start=view.get('byteOffset',0)
    ext='.png' if im['mimeType']=='image/png' else '.jpg'
    (OUT/(['BaseColor','MetallicRoughness','Normal'][i]+ext)).write_bytes(binary[start:start+view['byteLength']])
def preview(vertices,triangles,texcoords,name):
    texture=np.asarray(Image.open(next(OUT.glob('BaseColor.*'))).convert('RGB'))
    pts=np.column_stack(((vertices[:,0]+.58)*700,(1.02-vertices[:,1])*700))
    tuv=np.clip(texcoords[triangles].mean(axis=1),0,1)
    colors=texture[(tuv[:,1]*(texture.shape[0]-1)).astype(int),(tuv[:,0]*(texture.shape[1]-1)).astype(int)]
    img=Image.new('RGB',(812,1428),(42,49,60));draw=ImageDraw.Draw(img)
    order=np.argsort(vertices[triangles,2].mean(axis=1))
    for i in order:draw.polygon([tuple(p) for p in pts[triangles[i]]],fill=tuple(colors[i]))
    img.save(ROOT/'Saved'/name)
if __name__=='__main__':
    preview(v,faces,uv,'room_door_source_front.png')
    preview(v*np.array([1,1,-1]),faces,uv,'room_door_source_back.png')
    mesh=md.Mesh(np.hstack([v,norm,uv]).astype(np.float32),faces.astype(np.uint32)).merge()
    try:
        solid=md.Manifold(mesh)
        print('MANIFOLD_READY',solid.num_tri(),solid.volume())
        # Move only the two protruding hinge housings across the leaf. The handle
        # and main door skin keep their original UVs and position.
        hinge_parts=[]
        for bottom,top in [(.53,.74),(-.62,-.41)]:
            cutter=md.Manifold.cube((.067,top-bottom,.18),center=True).translate((.4185,(bottom+top)/2,.1295))
            cutuv=uv[np.argmin(np.sum((v-np.array([.38,(bottom+top)/2,.018]))**2,axis=1))]
            cutter=cutter.set_properties(5,lambda p,props:[0,0,1,float(cutuv[0]),float(cutuv[1])])
            part=solid^cutter
            assert part.volume()>0
            solid=solid-cutter
            hinge_parts.append(part.mirror((1,0,0)))
        for part in hinge_parts:solid=solid+part
        print('HINGES_RELOCATED',len(hinge_parts))
        slots=[(-.160,-.122),(-.088,-.051),(-.018,.018),(.052,.087),(.121,.158)]
        cutuv=uv[np.argmin(np.sum((v-np.array([-.18,.34,.08]))**2,axis=1))]
        original_volume=solid.volume()
        for lo,hi in slots:
            cutter=md.Manifold.cube((hi-lo,.265,.60),center=True).translate(((lo+hi)/2,.4775,0))
            cutter=cutter.set_properties(5,lambda p,props:[0,0,1,float(cutuv[0]),float(cutuv[1])])
            solid=solid-cutter
        solid=solid.calculate_normals(55)
        out=solid.to_mesh();vp=np.asarray(out.vert_properties);tri=np.asarray(out.tri_verts)
        preview(vp[:,:3],tri,vp[:,6:8],'room_door_open_front.png')
        preview(vp[:,:3]*np.array([1,1,-1]),tri,vp[:,6:8],'room_door_open_back.png')
        np.savez(ROOT/'Saved/Door_OpenGrille.npz',vertices=vp[:,:3],normals=vp[:,3:6],uv=vp[:,6:8],faces=tri)
        # glTF coordinates -> Unreal: thickness X, width Y, height Z, centimeters.
        with (OUT/'SM_RoomDoor_OpenGrille.obj').open('w',encoding='ascii') as f:
            f.write('o RoomDoor_OpenGrille\n')
            for x,y,z in vp[:,:3]:f.write('v %.8g %.8g %.8g\n'%(-z*100,x*100,y*100))
            for x,y,z in vp[:,3:6]:f.write('vn %.8g %.8g %.8g\n'%(-z,x,y))
            for x,y in vp[:,6:8]:f.write('vt %.8g %.8g\n'%(x,1-y))
            for face in tri:
                f.write('f '+' '.join('%d/%d/%d'%(i+1,i+1,i+1) for i in [face[0],face[2],face[1]])+'\n')
        open_rays=[len(solid.ray_cast(((lo+hi)/2,.4775,.30),((lo+hi)/2,.4775,-.30))) for lo,hi in slots]
        bar_rays=[len(solid.ray_cast((x,.4775,.30),(x,.4775,-.30))) for x in [-.103,-.034,.035,.104]]
        assert all(n==0 for n in open_rays),open_rays
        assert all(n>=2 for n in bar_rays),bar_rays
        report=dict(original_triangles=len(faces),cut_triangles=len(tri),original_volume=original_volume,cut_volume=solid.volume(),slots=slots,slot_y=[.345,.610],hinges_moved=2,hinge_side='opposite handle',properties_preserved=['UV','normal'],watertight=True,slot_ray_hits=open_rays,bar_ray_hits=bar_rays)
        (OUT/'cut_report.json').write_text(json.dumps(report,indent=2))
        print('CUT_COMPLETE',len(tri),solid.volume())
    except Exception as ex:print('MANIFOLD_ERROR',str(ex))
