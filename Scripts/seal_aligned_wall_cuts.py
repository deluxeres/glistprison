"""Rebuild only six private clipped wall assets with geometrically welded cut boundaries."""
import unreal as u,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];r=json.loads((ROOT/'Saved/RoofAlignment/applied.json').read_text());plan=json.loads((ROOT/'SourceAssets/BuildingEnvelope/RoofAlignmentPlan.json').read_text())
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
actors={a.get_path_name():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
for row in r['walls']:
 a=actors[row['path']];c=a.get_component_by_class(u.StaticMeshComponent);source=u.load_asset(row['original_mesh']);dm=u.DynamicMesh()
 dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(source,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 weld=u.GeometryScriptWeldEdgesOptions();weld.set_editor_property('tolerance',.0001);u.GeometryScript_MeshRepair.weld_mesh_edges(dm,weld)
 assert u.GeometryScript_MeshQueries.get_is_closed_mesh(dm),('Open source',row['actor'])
 old=row['old_bounds'];new=row['new_bounds'];p=a.get_actor_location();tr=c.get_world_transform();scale=a.get_actor_scale3d()
 for i,(before,after) in enumerate(zip(old,new)):
  if abs(before-after)<.1:continue
  axis=i%2;sign=-1 if i<2 else 1;point=u.Vector(p.x,p.y,p.z)
  if axis==0:point.x=after;normal=u.Vector(sign,0,0)
  else:point.y=after;normal=u.Vector(0,sign,0)
  lp=u.MathLibrary.inverse_transform_location(tr,point);ln=u.MathLibrary.inverse_transform_direction(tr,normal);ln=u.Vector(ln.x*scale.x,ln.y*scale.y,ln.z*scale.z)
  opts=u.GeometryScriptMeshPlaneCutOptions();opts.set_editor_property('hole_fill_material_id',1)
  u.GeometryScript_MeshBooleans.apply_mesh_plane_cut(dm,u.Transform(location=lp,rotation=u.MathLibrary.make_rot_from_z(ln)),opts)
 u.GeometryScript_MeshRepair.weld_mesh_edges(dm,weld);assert u.GeometryScript_MeshQueries.get_is_closed_mesh(dm),('Open cut',row['actor'])
 opts=u.GeometryScriptCopyMeshToAssetOptions();opts.set_editor_property('replace_materials',True);opts.set_editor_property('new_materials',list(c.get_materials()))
 _,out=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,c.static_mesh,opts,u.GeometryScriptMeshWriteLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 c.static_mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 assert u.EditorAssetLibrary.save_loaded_asset(c.static_mesh);u.log('ROOF_WALL_SEALED '+row['actor'])
