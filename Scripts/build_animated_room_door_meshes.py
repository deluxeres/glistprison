"""Mirror the detailed front onto the back and split stationary frame/moving leaf."""
import sys,runpy,json
from pathlib import Path
import numpy as np
import manifold3d as md
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
runpy.run_path(str(ROOT/'Scripts/prepare_room_door_mesh.py'),run_name='__main__')
from prepare_room_door_mesh import preview,OUT
d=np.load(ROOT/'Saved/Door_OpenGrille.npz')
solid=md.Manifold(md.Mesh(np.hstack([d['vertices'],d['normals'],d['uv']]).astype(np.float32),d['faces'].astype(np.uint32)).merge())
def box(size,center):
    return md.Manifold.cube(size,center=True).translate(center).set_properties(5,lambda p,props:[0,0,1,.1,.1])
front=solid^box((2,3,.5),(0,0,.249))
double=front+front.mirror((0,0,1))
leaf=double^box((.87,1.75,.6),(0,0,0))
frame=double-leaf
assert leaf.volume()>0 and frame.volume()>0
def export(obj,name,pivot=(0,0,0)):
    obj=obj.calculate_normals(55);mesh=obj.to_mesh();vp=np.asarray(mesh.vert_properties);tri=np.asarray(mesh.tri_verts)
    xyz=vp[:,:3]-np.array(pivot)
    with (OUT/(name+'.obj')).open('w',encoding='ascii') as f:
        f.write('o '+name+'\n')
        for x,y,z in xyz:f.write('v %.8g %.8g %.8g\n'%(-z*100,x*100,y*100))
        for x,y,z in vp[:,3:6]:f.write('vn %.8g %.8g %.8g\n'%(-z,x,y))
        for x,y in vp[:,6:8]:f.write('vt %.8g %.8g\n'%(x,1-y))
        for face in tri:f.write('f '+' '.join('%d/%d/%d'%(i+1,i+1,i+1) for i in [face[0],face[2],face[1]])+'\n')
    return len(tri)
leaftris=export(leaf,'SM_RoomDoor_Leaf_DoubleSided',(-.435,0,0))
frametris=export(frame,'SM_RoomDoor_Frame_DoubleSided')
mesh=double.calculate_normals(55).to_mesh();vp=np.asarray(mesh.vert_properties);tri=np.asarray(mesh.tri_verts)
preview(vp[:,:3],tri,vp[:,6:8],'room_door_double_front.png')
preview(vp[:,:3]*np.array([1,1,-1]),tri,vp[:,6:8],'room_door_double_back.png')
slots=[-.141,-.0695,0,.0695,.1395]
assert all(not double.ray_cast((x,.4775,.3),(x,.4775,-.3)) for x in slots)
(OUT/'animation_mesh_report.json').write_text(json.dumps(dict(leaf_triangles=leaftris,frame_triangles=frametris,pivot_gltf=[-.435,0,0],pivot_unreal_cm=[0,-43.5,0],both_faces_from_original_front=True,open_slots=5),indent=2))
print('DOUBLE_SIDED_DOOR_READY',leaftris,frametris)
