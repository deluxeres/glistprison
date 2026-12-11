"""Remove side partitions above the unchanged trays, preserving UVs for all fittings."""
import trimesh,numpy as np,manifold3d as md,json,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'SourceAssets/ShowerStalls';out.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Saved/ShowerMesh/OriginalStall.obj',out/'OriginalStall_UEExport.obj')
m=trimesh.load(out/'OriginalStall_UEExport.obj',force='mesh',process=False)
# The UE exporter emits X/Y-up/Z-depth. Preserve these during the Boolean operation.
props=np.hstack([m.vertices,m.vertex_normals,m.visual.uv]).astype(np.float32)
solid=md.Manifold(md.Mesh(props,m.faces.astype(np.uint32)).merge())
assert str(solid.status())=='No error',solid.status()
def cutter(sign):
    # Leave the floor (Y <= -89.5) and the back wall (Z <= -36.8) intact.
    c=md.Manifold.cube((35,180,110),center=True).translate((sign*(46.5+17.5),.5,18.2))
    return c.set_properties(5,lambda p,props:[sign,0,0,.5,.5])
report=[]
for name,sides in [('NoPartitions',[-1,1]),('KeepNegativeEnd',[1]),('KeepPositiveEnd',[-1])]:
    s=solid
    for sign in sides:s=s-cutter(sign)
    s=s.calculate_normals(55)
    data=s.to_mesh();vp=np.asarray(data.vert_properties);tri=np.asarray(data.tri_verts)
    center=vp[tri,:3].mean(axis=1)
    concrete=(center[:,1]>-89.4)&((center[:,2]<-36.1)|(np.abs(center[:,0])>46.4))
    # Convert exporter coordinates back to UE centimeters, compensating the OBJ importer's Y flip.
    verts=vp[:,[0,2,1]]*np.array([1,-1,1]);norm=vp[:,[3,5,4]]*np.array([1,-1,1])
    path=out/('SM_Shower_'+name+'.obj')
    with path.open('w',encoding='ascii') as f:
        f.write('o Shower_'+name+'\n')
        for p in verts:f.write('v %.8g %.8g %.8g\n'%tuple(p))
        for p in norm:f.write('vn %.8g %.8g %.8g\n'%tuple(p))
        for uv in vp[:,6:8]:f.write('vt %.8g %.8g\n'%tuple(uv))
        for slot,selection in [('OriginalFittingsFloor',~concrete),('OwnerTileConcrete',concrete)]:
            f.write('g '+slot+'\nusemtl '+slot+'\n')
            for face in tri[selection]:f.write('f '+' '.join('%d/%d/%d'%(i+1,i+1,i+1) for i in face)+'\n')
    # Floors and center-mounted shower fittings are below/away from all cutters.
    floor_rays=[len(s.ray_cast((x,-85,z),(x,-100,z))) for x,z in [(0,0),(-25,10),(25,10)]]
    assert all(v>=2 for v in floor_rays),floor_rays
    for sign in sides:
        assert not s.ray_cast((sign*40,0,0),(sign*65,0,0)),'Partition still blocks the opening'
    report.append(dict(name=name,triangles=len(tri),tile_triangles=int(concrete.sum()),volume=s.volume(),floor_rays=floor_rays,removed_sides=sides))
(out/'mesh_edit_report.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
