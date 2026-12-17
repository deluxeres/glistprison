"""Repair door surround outer faces and newly added outdoor parapets only."""
import unreal as u,json,datetime,shutil,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];A=u.EditorAssetLibrary;E=u.get_editor_subsystem(u.EditorActorSubsystem)
MAT='/Game/Prison/BuildingEnvelope/PanelFinish/Materials/MI_Exterior_ConcretePanels';BASE='/Game/Prison/BuildingEnvelope/Touchups'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
allactors=list(E.get_all_level_actors());actors={a.get_name():a for a in allactors if a.get_path_name().startswith('/Game/Maps/PrisonLayout.PrisonLayout:PersistentLevel.')}
def snapshot(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),hidden=bool(a.get_editor_property('hidden')),components=[dict(name=c.get_name(),mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
before={a.get_path_name():snapshot(a) for a in allactors}
backup=ROOT/'Saved/Backups'/('ExteriorFaceTouchups_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap');shutil.copy2(ROOT/'Content/Maps/PrisonExterior.umap',backup/'PrisonExterior.umap');(backup/'actors.json').write_text(json.dumps(before,indent=2))
mat=u.load_asset(MAT);assert mat
report=dict(backup=str(backup),material=mat.get_path_name(),caps=[],door_surrounds=[],untouched_objects=0)
allowed=set()
for name in ['StaticMeshActor_272','StaticMeshActor_275','StaticMeshActor_316','StaticMeshActor_333','StaticMeshActor_414','StaticMeshActor_422']:
 a=actors[name];c=a.get_component_by_class(u.StaticMeshComponent);p,e,_=u.SystemLibrary.get_component_bounds(c)
 assert a.get_actor_label().startswith('Bare Wall') and p.z-e.z>630 and p.z+e.z<710,(name,a.get_actor_label(),p,e)
 old=[m.get_path_name() if m else None for m in c.get_materials()];assert len(old)==2
 c.modify()
 for i in range(c.get_num_materials()):c.set_material(i,mat)
 allowed.add(a.get_path_name());report['caps'].append(dict(path=a.get_path_name(),old_materials=old,min_z=p.z-e.z))
for name,plane_x in [('StaticMeshActor_463',100.),('StaticMeshActor_487',100.),('StaticMeshActor_443',-3524.)]:
 a=actors[name];c=a.get_component_by_class(u.StaticMeshComponent);source=c.static_mesh;materials=list(c.get_materials());tr=c.get_world_transform()
 dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(source,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 existing=next((i for i,m in enumerate(materials) if m==mat),None);slot=existing if existing is not None else len(materials)
 u.GeometryScript_Materials.enable_material_i_ds(dm);changes=[];outside=[]
 for tid in range(u.GeometryScript_MeshQueries.get_num_triangle_i_ds(dm)):
  valid,*vs=u.GeometryScript_MeshQueries.get_triangle_positions(dm,tid)
  if not valid:continue
  ws=[u.MathLibrary.transform_location(tr,v) for v in vs]
  if not all(abs(v.x-plane_x)<.1 for v in ws):continue
  outside.append(tid);old,valid=u.GeometryScript_Materials.get_triangle_material_id(dm,tid);assert valid
  if old==slot:continue
  _,valid=u.GeometryScript_Materials.set_triangle_material_id(dm,tid,slot,True);assert valid;changes.append(tid)
 assert outside,(name,plane_x)
 if not changes:
  report['door_surrounds'].append(dict(path=a.get_path_name(),already_correct=True,plane_x=plane_x));continue
 path=BASE+'/Meshes/SM_ExteriorFace_'+name;assert not A.does_asset_exist(path),'Already repaired: '+path
 newmesh=A.duplicate_asset(source.get_path_name(),path);assert newmesh
 final=materials if existing is not None else materials+[mat]
 opts=u.GeometryScriptCopyMeshToAssetOptions();opts.set_editor_property('replace_materials',True);opts.set_editor_property('new_materials',final)
 _,out=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,newmesh,opts,u.GeometryScriptMeshWriteLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS;assert A.save_loaded_asset(newmesh)
 c.modify();c.set_static_mesh(newmesh)
 for i,m in enumerate(final):c.set_material(i,m)
 allowed.add(a.get_path_name());report['door_surrounds'].append(dict(path=a.get_path_name(),original_mesh=source.get_path_name(),mesh=path,plane_x=plane_x,slot=slot,changed_triangles=changes,original_materials=[m.get_path_name() if m else None for m in materials]))
after={a.get_path_name():snapshot(a) for a in E.get_all_level_actors()};assert set(before)==set(after)
for path,snap in before.items():
 if path not in allowed:assert after[path]==snap,('Unrelated owner object changed',path);report['untouched_objects']+=1
 else:
  for field in ['label','location','rotation','scale','hidden']:assert after[path][field]==snap[field],(path,field)
assert len(report['caps'])==6 and sum(not row.get('already_correct',False) for row in report['door_surrounds'])==2
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout')
dest=ROOT/'Saved/ExteriorFaceTouchups';dest.mkdir(parents=True,exist_ok=True);(dest/'applied.json').write_text(json.dumps(report,indent=2))
u.log('EXTERIOR_FACE_TOUCHUPS_DONE '+json.dumps(dict(caps=6,door_surrounds=2,unchanged=report['untouched_objects'])))
