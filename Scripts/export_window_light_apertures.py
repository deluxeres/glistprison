import unreal as u,json,math
from pathlib import Path
R=Path(__file__).resolve().parents[1];assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout');E=u.get_editor_subsystem(u.EditorActorSubsystem);aa=list(E.get_all_level_actors());lights=[a for a in aa if isinstance(a,u.SpotLight) and a.get_name() in ['SpotLight_0','SpotLight_6','SpotLight_15','SpotLight_17']]
rows=[]
for light in lights:
 origin=light.get_actor_location();f=light.get_actor_forward_vector();center=origin+f*((-2200-origin.y)/f.y);c=light.get_component_by_class(u.SpotLightComponent);candidates=[]
 for a in aa:
  for sc in a.get_components_by_class(u.StaticMeshComponent):
   if not sc.static_mesh or 'Meshy_AI_model_20261212_texture' not in sc.static_mesh.get_path_name():continue
   p,e,_=u.SystemLibrary.get_component_bounds(sc)
   if abs(p.y+2200)>25 or abs(p.x-center.x)>120 or not(40<e.x<120 and 50<e.z<140 and e.y<30):continue
   candidates.append((a,sc,p,e))
 u.log('APERTURE_CANDIDATES '+light.get_name()+' '+str([(a.get_actor_label(),sc.static_mesh.get_path_name(),p,e) for a,sc,p,e in candidates]))
 assert len(candidates)==1,(light.get_name(),len(candidates))
 a,sc,p,e=candidates[0];dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sc.static_mesh,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 tr=sc.get_world_transform();tri=[]
 for tid in range(u.GeometryScript_MeshQueries.get_num_triangle_i_ds(dm)):
  valid,*vs=u.GeometryScript_MeshQueries.get_triangle_positions(dm,tid)
  if valid:tri.append([list(u.MathLibrary.transform_location(tr,v).to_tuple()) for v in vs])
 rows.append(dict(light=light.get_name(),origin=list(origin.to_tuple()),forward=list(f.to_tuple()),right=list(light.get_actor_right_vector().to_tuple()),up=list(light.get_actor_up_vector().to_tuple()),cone=c.outer_cone_angle,window=a.get_actor_label(),center=list(p.to_tuple()),extent=list(e.to_tuple()),triangles=tri))
(R/'Saved/WindowFillRepair/apertures.json').write_text(json.dumps(rows));u.log('APERTURES_EXPORTED')
