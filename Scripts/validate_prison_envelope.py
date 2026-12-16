"""Read-only reload checks: owner objects, interior surfaces, floor coverage and mesh shape."""
import unreal as u,json,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'Saved/EnvelopeResearch';report=json.loads((DEST/'applied.json').read_text());before=json.loads((Path(report['backup'])/'actors.json').read_text())
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
actors={a.get_path_name():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
def fingerprint(a):
 return dict(label=a.get_actor_label(),cls=a.get_class().get_name(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),hidden=bool(a.get_editor_property('hidden')),components=[dict(name=c.get_name(),mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
allowed={path for path in before if '/Game/Maps/PrisonLayout.PrisonLayout:PersistentLevel.' in path and path.rsplit('.',1)[-1] in {r['actor'] for r in report['floors']+report['walls']}};preserved=0
for path,snap in before.items():
 assert path in actors,('Deleted owner actor',path)
 if path not in allowed:assert fingerprint(actors[path])==snap,('Changed owner object',path);preserved+=1
def inside(x,y):return any(a-.02<=x<=c+.02 and b-.02<=y<=d+.02 for a,b,c,d in report['footprint'])
def triangles(mesh,transform,materials):
 dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(mesh,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 shape=collections.Counter();interior=collections.Counter();outside=[]
 for tid in range(u.GeometryScript_MeshQueries.get_num_triangle_i_ds(dm)):
  valid,*vs=u.GeometryScript_MeshQueries.get_triangle_positions(dm,tid)
  if not valid:continue
  uv1,uv2,uv3,ok=u.GeometryScript_MeshQueries.get_triangle_u_vs(dm,0,tid)
  key=tuple(sorted(tuple(round(float(q),3) for q in v.to_tuple()) for v in vs));shape[key]+=1
  center=u.MathLibrary.transform_location(transform,(vs[0]+vs[1]+vs[2])/3.)
  material,valid=u.GeometryScript_Materials.get_triangle_material_id(dm,tid);assert valid
  if inside(center.x,center.y):
   texkey=tuple(sorted((tuple(round(float(q),3) for q in v.to_tuple()),tuple(round(float(q),4) for q in uv.to_tuple())) for v,uv in zip(vs,[uv1,uv2,uv3])))
   interior[(texkey,materials[material])]+=1
  else:outside.append(materials[material])
 return shape,interior,outside
interior_triangles=0
for row in report['walls']:
 a=next(a for a in actors.values() if a.get_name()==row['actor'] and a.get_path_name().startswith('/Game/Maps/PrisonLayout.PrisonLayout:PersistentLevel.'));old=before[a.get_path_name()];c=a.get_component_by_class(u.StaticMeshComponent);source=u.load_asset(old['components'][0]['mesh']);transform=c.get_world_transform()
 oldshape,oldinside,_=triangles(source,transform,old['components'][0]['materials'])
 shape,nowinside,outside=triangles(c.static_mesh,transform,[m.get_path_name() if m else None for m in c.get_materials()])
 assert shape==oldshape,('Wall geometry changed',row['actor'])
 assert oldinside==nowinside,('Interior UV/material changed',row['actor'])
 assert all(m==report['material'] for m in outside),('Missing exterior finish',row['actor'])
 interior_triangles+=sum(nowinside.values())
floors=[]
for a in actors.values():
 if not (a.get_actor_label().startswith('Floor') or 'Northwest room | Floor' in a.get_actor_label()):continue
 c=a.get_component_by_class(u.StaticMeshComponent);p,e,_=u.SystemLibrary.get_component_bounds(c);floors.append((p.x-e.x,p.y-e.y,p.x+e.x,p.y+e.y))
oldfloors=[]
for row in report['floors']:oldfloors.append(row['old_rect'])
tested=0
for x in range(-3500,2801,25):
 for y in range(-3100,2201,25):
  if not inside(x,y):
   assert not any(a+.1<x<c-.1 and b+.1<y<d-.1 for a,b,c,d in floors),('Floor remains outside',x,y)
  elif any(a<x<c and b<y<d for a,b,c,d in oldfloors):
   assert any(a-.1<=x<=c+.1 and b-.1<=y<=d+.1 for a,b,c,d in floors),('Interior floor gap',x,y)
   tested+=1
result=dict(owner_objects_preserved=preserved,wall_meshes_checked=len(report['walls']),interior_triangles_unchanged=interior_triangles,floor_samples_checked=tested,removed_exterior_floor_m2=round(sum(r['removed_m2'] for r in report['floors']),2),backup=report['backup'])
(DEST/'verified.json').write_text(json.dumps(result,indent=2));u.log('ENVELOPE_VERIFIED '+json.dumps(result))
