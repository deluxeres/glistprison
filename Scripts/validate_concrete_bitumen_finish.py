"""Reload verification: bitumen tops, concrete sides, original ceiling undersides and shape."""
import unreal as u,json,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'Saved/ConcreteBitumenFinish';r=json.loads((DEST/'applied.json').read_text());before=json.loads((Path(r['backup'])/'actors.json').read_text())
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
actors={a.get_path_name():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
def snapshot(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),hidden=bool(a.get_editor_property('hidden')),components=[dict(name=c.get_name(),mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
allowed={row['path'] for row in r['roofs']};preserved=0;assert set(before)==set(actors)
for path,snap in before.items():
 now=snapshot(actors[path])
 if path not in allowed:assert now==snap,('Unrelated actor changed',path);preserved+=1
 else:
  for field in ['label','location','rotation','scale','hidden']:assert now[field]==snap[field]
concrete=u.load_asset(r['concrete_instance']);assert abs(u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(concrete,'TextureScale')-.5)<.00001
width=u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(concrete,'PanelWidthCm')/.5;height=u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(concrete,'PanelHeightCm')/.5;assert width==800 and height==400
roofmi=u.load_asset(r['roof_instance']);assert isinstance(roofmi,u.MaterialInstanceConstant)
assert u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(roofmi,'Roughness')>=.85
for row in r['walls']:
 c=next(c for c in actors[row['path']].get_components_by_class(u.StaticMeshComponent) if c.get_name()==row['component']);assert c.get_material(row['slot'])==concrete
def triangles(mesh,materials):
 dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(mesh,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 shape=collections.Counter();bottom=collections.Counter();top=[];sides=[];bb=mesh.get_bounding_box()
 for tid in range(u.GeometryScript_MeshQueries.get_num_triangle_i_ds(dm)):
  valid,*vs=u.GeometryScript_MeshQueries.get_triangle_positions(dm,tid)
  if not valid:continue
  uv1,uv2,uv3,ok=u.GeometryScript_MeshQueries.get_triangle_u_vs(dm,0,tid)
  key=tuple(sorted((tuple(round(float(q),3) for q in v.to_tuple()),tuple(round(float(q),4) for q in uv.to_tuple())) for v,uv in zip(vs,[uv1,uv2,uv3])));shape[key]+=1
  index,valid=u.GeometryScript_Materials.get_triangle_material_id(dm,tid);assert valid
  if all(abs(v.z-bb.min.z)<.001 for v in vs):bottom[(key,materials[index])]+=1
  elif all(abs(v.z-bb.max.z)<.001 for v in vs):top.append(materials[index])
  else:sides.append(materials[index])
 return shape,bottom,top,sides
roof_triangles=0
for row in r['roofs']:
 a=actors[row['path']];c=a.get_component_by_class(u.StaticMeshComponent);source=u.load_asset(row['original_mesh'])
 oldshape,oldbottom,_,_=triangles(source,[row['underside_material'],r['concrete_instance']]);shape,bottom,top,sides=triangles(c.static_mesh,[m.get_path_name() for m in c.get_materials()])
 assert shape==oldshape and bottom==oldbottom,('Roof geometry, UV or ceiling finish changed',row['path'])
 assert top and all(m==r['roof_instance'] for m in top),('Roof top still has concrete',row['path'])
 assert sides and all(m==r['concrete_instance'] for m in sides),('Vertical fascia finish missing',row['path'])
 assert abs(a.get_actor_scale3d().z-2)<.00001
 p,e,_=u.SystemLibrary.get_component_bounds(c);assert abs(p.z-e.z-456)<.01 and abs(p.z+e.z-656)<.01;roof_triangles+=len(top)
result=dict(actor_states_preserved=preserved,vertical_concrete_wall_slots=len(r['walls']),roof_tops_bitumen=7,top_triangles_bitumen=roof_triangles,geometry_uv_unchanged=True,interior_ceilings_preserved=True,effective_panel_cm=[width,height],concrete_instance=r['concrete_instance'],roof_instance=r['roof_instance'],backup=r['backup'])
(DEST/'verified.json').write_text(json.dumps(result,indent=2));u.log('CONCRETE_BITUMEN_VERIFIED '+json.dumps(result))
