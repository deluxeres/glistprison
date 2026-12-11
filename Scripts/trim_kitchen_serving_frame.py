"""Trim the four owner-arranged steel counter parts to the marked serving frame."""
import trimesh,numpy as np,manifold3d as md,json,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'SourceAssets/KitchenServingFrame';out.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Saved/KitchenMesh/OriginalCounter.obj',out/'OriginalCounter_UEExport.obj')
rows=json.loads((root/'Saved/KitchenMesh/counter_transforms.json').read_text())
m=trimesh.load(out/'OriginalCounter_UEExport.obj',force='mesh',process=False)
# OBJ exporter coordinates are X, Z, Y relative to Unreal.
local=m.vertices[:,[0,2,1]]
report=[]
for row in rows:
 basis=np.array(row['basis']);origin=basis[0];linear=(basis[1:]-origin).T
 world=local@linear.T+origin
 props=np.hstack([world,np.zeros_like(world),m.visual.uv]).astype(np.float32)
 solid=md.Manifold(md.Mesh(props,m.faces[:,::-1].astype(np.uint32)).merge());assert str(solid.status())=='No error',solid.status()
 # Straight common boundaries, keeping the complete existing countertop and lower panel.
 low=np.array([1400,1145 if row['name'] in ['StaticMeshActor_2249','StaticMeshActor_2251'] else 1130,140 if row['name'] in ['StaticMeshActor_2249','StaticMeshActor_2251'] else -20]);high=np.array([1800,1709 if row['name'] in ['StaticMeshActor_2249','StaticMeshActor_2251'] else 1725,330])
 box=md.Manifold.cube(tuple(high-low)).translate(tuple(low))
 box=box.set_properties(5,lambda p,props:[0,0,1,.25,.25])
 result=(solid^box).calculate_normals(55)
 assert str(result.status())=='No error',result.status()
 data=result.to_mesh();vp=np.asarray(data.vert_properties);tri=np.asarray(data.tri_verts)[:,::-1]
 assert len(tri)>0
 # Convert back to the original actor's local space. OBJ importer flips local Y.
 verts=(vp[:,:3]-origin)@np.linalg.inv(linear).T
 worldnorm=vp[:,3:6];norm=worldnorm@linear;norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-8)
 verts[:,1]*=-1;norm[:,1]*=-1
 path=out/('SM_ServingFrame_'+row['name'].split('_')[-1]+'.obj')
 with path.open('w') as f:
  f.write('o ServingFrame\n')
  for p in verts:f.write('v %.9g %.9g %.9g\n'%tuple(p))
  for p in norm:f.write('vn %.9g %.9g %.9g\n'%tuple(p))
  for uv in vp[:,6:8]:f.write('vt %.9g %.9g\n'%tuple(uv))
  f.write('g OriginalSteel\nusemtl OriginalSteel\n')
  for face in tri:f.write('f '+' '.join('%d/%d/%d'%(i+1,i+1,i+1) for i in face)+'\n')
 bounds=np.array([vp[:,:3].min(axis=0),vp[:,:3].max(axis=0)])
 assert bounds[0,1]>=1129.99 and bounds[1,1]<=1725.01 and bounds[1,2]<=330.01,bounds
 report.append(dict(actor=row['name'],file=path.name,triangles=len(tri),bounds=bounds.tolist(),original_volume=solid.volume(),kept_volume=result.volume()))
(out/'trim_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))



