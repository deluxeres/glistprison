"""Trim masonry ends and align seven roof slabs. Roof Scale Z=2 grows upwards only."""
import unreal as u,json,datetime,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];PLAN=json.loads((ROOT/'SourceAssets/BuildingEnvelope/RoofAlignmentPlan.json').read_text())
E=u.get_editor_subsystem(u.EditorActorSubsystem);A=u.EditorAssetLibrary;BASE='/Game/Prison/BuildingEnvelope/RoofAlignment/Meshes'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
allactors=list(E.get_all_level_actors());actors={a.get_name():a for a in allactors if a.get_path_name().startswith('/Game/Maps/PrisonLayout.PrisonLayout:PersistentLevel.')}
def snapshot(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),hidden=bool(a.get_editor_property('hidden')),components=[dict(name=c.get_name(),mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
before={a.get_path_name():snapshot(a) for a in allactors}
backup=ROOT/'Saved/Backups'/('RoofAlignmentApply_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap');(backup/'actors.json').write_text(json.dumps(before,indent=2))
report=dict(backup=str(backup),roofs=[],walls=[],untouched_objects=0);allowed=set()
for row in PLAN['walls']:
 assert row['rectangular'];a=actors[row['actor']];c=a.get_component_by_class(u.StaticMeshComponent);source=c.static_mesh;materials=list(c.get_materials());assert len(materials)==2
 dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(source,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 weld=u.GeometryScriptWeldEdgesOptions();weld.set_editor_property('tolerance',.0001);u.GeometryScript_MeshRepair.weld_mesh_edges(dm,weld)
 assert u.GeometryScript_MeshQueries.get_is_closed_mesh(dm),('Source wall is not watertight',a.get_name())
 tr=c.get_world_transform();scale=a.get_actor_scale3d();p,e,_=u.SystemLibrary.get_component_bounds(c)
 assert max(abs((p.x-e.x,p.y-e.y,p.x+e.x,p.y+e.y)[i]-row['old'][i]) for i in range(4))<.1,'Wall changed since survey'
 for i,(old,new) in enumerate(zip(row['old'],row['new'])):
  if abs(old-new)<.1:continue
  axis=i%2;sign=-1 if i<2 else 1
  point=u.Vector(p.x,p.y,p.z)
  if axis==0:point.x=new;normal=u.Vector(sign,0,0)
  else:point.y=new;normal=u.Vector(0,sign,0)
  lp=u.MathLibrary.inverse_transform_location(tr,point);ln=u.MathLibrary.inverse_transform_direction(tr,normal)
  # Plane normals transform by transpose(M), including non-uniform actor scale.
  ln=u.Vector(ln.x*scale.x,ln.y*scale.y,ln.z*scale.z)
  cut=u.Transform(location=lp,rotation=u.MathLibrary.make_rot_from_z(ln))
  opts=u.GeometryScriptMeshPlaneCutOptions();opts.set_editor_property('hole_fill_material_id',1);opts.set_editor_property('fill_holes',True);opts.set_editor_property('fill_spans',True)
  u.GeometryScript_MeshBooleans.apply_mesh_plane_cut(dm,cut,opts)
 u.GeometryScript_MeshRepair.weld_mesh_edges(dm,weld)
 assert u.GeometryScript_MeshQueries.get_is_closed_mesh(dm),('Cut wall is not watertight',a.get_name())
 path=BASE+'/SM_Flush_'+a.get_name();assert not A.does_asset_exist(path),'Already aligned: '+path
 mesh=A.duplicate_asset(source.get_path_name(),path);assert mesh
 opts=u.GeometryScriptCopyMeshToAssetOptions();opts.set_editor_property('replace_materials',True);opts.set_editor_property('new_materials',materials)
 _,out=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,mesh,opts,u.GeometryScriptMeshWriteLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 assert A.save_loaded_asset(mesh)
 c.modify();c.set_static_mesh(mesh)
 for i,m in enumerate(materials):c.set_material(i,m)
 q,f,_=u.SystemLibrary.get_component_bounds(c);bounds=[q.x-f.x,q.y-f.y,q.x+f.x,q.y+f.y]
 assert max(abs(bounds[i]-row['new'][i]) for i in range(4))<.1,(a.get_name(),bounds,row['new'])
 report['walls'].append(dict(actor=a.get_name(),path=a.get_path_name(),original_mesh=source.get_path_name(),mesh=path,old_bounds=row['old'],new_bounds=bounds))
 allowed.add(a.get_path_name());u.log('ROOF_WALL_TRIMMED '+a.get_name())
for name,(l,b,r,t) in PLAN['roofs'].items():
 a=actors[name];c=a.get_component_by_class(u.StaticMeshComponent);p,e,_=u.SystemLibrary.get_component_bounds(c);old_bottom=p.z-e.z
 assert abs(old_bottom-PLAN['underside_z'])<.01,(name,old_bottom)
 rot=a.get_actor_rotation();assert abs(rot.pitch)+abs(rot.yaw)+abs(rot.roll)<.01
 box=c.static_mesh.get_bounding_box();size=box.max-box.min;center=(box.min+box.max)/2
 assert abs(size.z-100)<.01,(name,size)
 sc=u.Vector((r-l)/size.x,(t-b)/size.y,PLAN['scale_z'])
 a.modify();a.set_actor_scale3d(sc)
 a.set_actor_location(u.Vector((l+r)/2-center.x*sc.x,(b+t)/2-center.y*sc.y,PLAN['underside_z']-box.min.z*sc.z),False,True)
 q,f,_=u.SystemLibrary.get_component_bounds(c)
 assert abs(q.z-f.z-old_bottom)<.01 and abs(a.get_actor_scale3d().z-2)<.00001
 report['roofs'].append(dict(actor=name,path=a.get_path_name(),old_bottom=old_bottom,new_bottom=q.z-f.z,new_top=q.z+f.z,bounds=[q.x-f.x,q.y-f.y,q.x+f.x,q.y+f.y],scale_z=a.get_actor_scale3d().z))
 allowed.add(a.get_path_name());u.log('ROOF_SLAB_ALIGNED '+name)
after={a.get_path_name():snapshot(a) for a in E.get_all_level_actors()}
assert set(before)==set(after),'An actor was added or removed'
for path,snap in before.items():
 if path not in allowed:assert after[path]==snap,('Unrelated owner object changed',path);report['untouched_objects']+=1
 elif path in {r['path'] for r in report['walls']}:
  for field in ['location','rotation','scale','label','hidden']:assert after[path][field]==snap[field]
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout')
dest=ROOT/'Saved/RoofAlignment';dest.mkdir(parents=True,exist_ok=True);(dest/'applied.json').write_text(json.dumps(report,indent=2))
u.log('ROOF_ALIGNMENT_DONE '+json.dumps(dict(walls=len(report['walls']),roofs=len(report['roofs']),preserved=report['untouched_objects'],underside=PLAN['underside_z'],scale_z=2)))
