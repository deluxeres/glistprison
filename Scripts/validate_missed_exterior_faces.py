"""Reload checks for material-only touchups, preserved door geometry and interior faces."""
import unreal as u,json,collections,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'Saved/ExteriorFaceTouchups';r=json.loads((DEST/'applied.json').read_text());before=json.loads((Path(r['backup'])/'actors.json').read_text())
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
actors={a.get_path_name():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
def snapshot(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),hidden=bool(a.get_editor_property('hidden')),components=[dict(name=c.get_name(),mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
allowed={row['path'] for row in r['caps']}|{row['path'] for row in r['door_surrounds'] if not row.get('already_correct',False)};assert set(before)==set(actors);preserved=0
for path,snap in before.items():
 now=snapshot(actors[path])
 if path not in allowed:assert now==snap,('Unrelated owner object changed',path);preserved+=1
 else:
  for field in ['label','location','rotation','scale','hidden']:assert now[field]==snap[field]
for row in r['caps']:
 c=actors[row['path']].get_component_by_class(u.StaticMeshComponent);assert c.static_mesh.get_path_name()==before[row['path']]['components'][0]['mesh']
 assert all(m and m.get_path_name()==r['material'] for m in c.get_materials())
 p,e,_=u.SystemLibrary.get_component_bounds(c);assert p.z-e.z>630
def triangles(mesh,materials,transform,plane,expected=False):
 dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(mesh,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 result=collections.Counter();outer=0
 for tid in range(u.GeometryScript_MeshQueries.get_num_triangle_i_ds(dm)):
  valid,*vs=u.GeometryScript_MeshQueries.get_triangle_positions(dm,tid)
  if not valid:continue
  uv1,uv2,uv3,ok=u.GeometryScript_MeshQueries.get_triangle_u_vs(dm,0,tid)
  key=tuple(sorted((tuple(round(float(q),3) for q in v.to_tuple()),tuple(round(float(q),4) for q in uv.to_tuple())) for v,uv in zip(vs,[uv1,uv2,uv3])))
  index,valid=u.GeometryScript_Materials.get_triangle_material_id(dm,tid);assert valid;material=materials[index]
  west=all(abs(u.MathLibrary.transform_location(transform,v).x-plane)<.1 for v in vs)
  if west:
   outer+=1
   if expected:material=r['material']
   else:assert material==r['material'],'Missing exterior concrete'
  result[(key,material)]+=1
 return result,outer
outer=0
for row in r['door_surrounds']:
 if row.get('already_correct',False):continue
 a=actors[row['path']];c=a.get_component_by_class(u.StaticMeshComponent);tr=c.get_world_transform()
 expected,n=triangles(u.load_asset(row['original_mesh']),row['original_materials'],tr,row['plane_x'],True)
 actual,m=triangles(c.static_mesh,[q.get_path_name() if q else None for q in c.get_materials()],tr,row['plane_x'])
 assert actual==expected and n==m,('Door wall geometry, UV or interior finish changed',row['path']);outer+=n
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(ROOT/'Content/Maps/PrisonExterior.umap')==sha(Path(r['backup'])/'PrisonExterior.umap'),'Owner exterior map changed'
result=dict(untouched_objects=preserved,outdoor_parapets=6,door_surrounds=2,corrected_outer_triangles=outer,geometry_uv_unchanged=True,interior_faces_preserved=True,owner_exterior_map_unchanged=True,backup=r['backup'])
(DEST/'verified.json').write_text(json.dumps(result,indent=2));u.log('EXTERIOR_FACE_TOUCHUPS_VERIFIED '+json.dumps(result))
