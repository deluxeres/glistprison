"""Reload verification for exterior-only finish, identical geometry and adjustable MI scale."""
import unreal as u,json,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'Saved/ExteriorPanelFinish';report=json.loads((DEST/'applied.json').read_text());before=json.loads((Path(report['backup'])/'actors.json').read_text())
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
actors={a.get_path_name():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
def snapshot(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),hidden=bool(a.get_editor_property('hidden')),components=[dict(name=c.get_name(),mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
allowed={r['path'] for r in report['walls']+report['roofs']};preserved=0
assert set(before)==set(actors)
for path,snap in before.items():
 now=snapshot(actors[path])
 if path not in allowed:assert now==snap,('Unrelated owner object changed',path);preserved+=1
 else:
  for field in ['label','location','rotation','scale','hidden']:assert now[field]==snap[field],(path,field)
mi=u.load_asset(report['instance']);assert isinstance(mi,u.MaterialInstanceConstant)
names=set(map(str,u.MaterialEditingLibrary.get_scalar_parameter_names(mi)));assert {'TextureScale','PanelWidthCm','PanelHeightCm'}<=names
for k,v in report['parameters'].items():assert abs(u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mi,k)-v)<.0001
u.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi,'TextureScale',1.25)
assert abs(u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mi,'TextureScale')-1.25)<.0001,'MI scale is not adjustable'
u.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi,'TextureScale',1.)
for row in report['walls']:
 a=actors[row['path']];c=next(c for c in a.get_components_by_class(u.StaticMeshComponent) if c.get_name()==row['component']);old=before[row['path']]['components']
 old=next(c for c in old if c['name']==row['component']);assert c.static_mesh.get_path_name()==old['mesh']
 for i,m in enumerate(c.get_materials()):
  assert m.get_path_name()==(report['instance'] if i==row['slot'] else old['materials'][i]),('Interior wall material changed',row['path'],i)
def triangles(mesh,materials):
 dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(mesh,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 shape=collections.Counter();bottom=collections.Counter();top=[];minz=mesh.get_bounding_box().min.z
 for tid in range(u.GeometryScript_MeshQueries.get_num_triangle_i_ds(dm)):
  valid,*vs=u.GeometryScript_MeshQueries.get_triangle_positions(dm,tid)
  if not valid:continue
  uv1,uv2,uv3,ok=u.GeometryScript_MeshQueries.get_triangle_u_vs(dm,0,tid)
  key=tuple(sorted((tuple(round(float(q),3) for q in v.to_tuple()),tuple(round(float(q),4) for q in uv.to_tuple())) for v,uv in zip(vs,[uv1,uv2,uv3])))
  shape[key]+=1;idx,valid=u.GeometryScript_Materials.get_triangle_material_id(dm,tid);assert valid
  if all(abs(v.z-minz)<.001 for v in vs):bottom[(key,materials[idx])]+=1
  else:top.append(materials[idx])
 return shape,bottom,top
bottom_triangles=0
for row in report['roofs']:
 a=actors[row['path']];c=a.get_component_by_class(u.StaticMeshComponent);source=u.load_asset(row['original_mesh'])
 oldshape,oldbottom,_=triangles(source,[row['underside_material']]);shape,bottom,top=triangles(c.static_mesh,[m.get_path_name() for m in c.get_materials()])
 assert shape==oldshape,('Roof geometry or UV changed',row['path'])
 assert bottom==oldbottom,('Interior ceiling finish changed',row['path'])
 assert all(m==report['instance'] for m in top),('Roof exterior finish missing',row['path'])
 assert abs(a.get_actor_scale3d().z-2)<.00001
 p,e,_=u.SystemLibrary.get_component_bounds(c);assert abs(p.z-e.z-456)<.01 and abs(p.z+e.z-656)<.01
 bottom_triangles+=sum(bottom.values())
tex=u.load_asset(report['texture']);assert not tex.get_editor_property('virtual_texture_streaming')
result=dict(owner_objects_preserved=preserved,exterior_wall_slots=len(report['walls']),roof_meshes=len(report['roofs']),roof_bottom_triangles_preserved=bottom_triangles,panel_cm=[400,200],texture_scale_parameter_verified=True,geometry_unchanged=True,room_ceiling_z_cm=456,roof_top_z_cm=656,instance=report['instance'],backup=report['backup'])
(DEST/'verified.json').write_text(json.dumps(result,indent=2));u.log('EXTERIOR_PANELS_VERIFIED '+json.dumps(result))
