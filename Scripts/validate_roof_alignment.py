"""Read-only verification of roof coverage, unchanged room height and trimmed wall collision."""
import unreal as u,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'Saved/RoofAlignment';plan=json.loads((ROOT/'SourceAssets/BuildingEnvelope/RoofAlignmentPlan.json').read_text());report=json.loads((DEST/'applied.json').read_text());before=json.loads((Path(report['backup'])/'actors.json').read_text())
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
actors={a.get_path_name():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
def snapshot(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),hidden=bool(a.get_editor_property('hidden')),components=[dict(name=c.get_name(),mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
allowed={r['path'] for r in report['walls']+report['roofs']};preserved=0
assert set(before)==set(actors)
for path,snap in before.items():
 if path not in allowed:assert snapshot(actors[path])==snap,('Unrelated owner object changed',path);preserved+=1
rects=[]
for row in report['roofs']:
 a=actors[row['path']];c=a.get_component_by_class(u.StaticMeshComponent);p,e,_=u.SystemLibrary.get_component_bounds(c)
 assert abs(a.get_actor_scale3d().z-2)<.00001
 assert abs(p.z-e.z-row['old_bottom'])<.01 and abs(p.z-e.z-456)<.01
 assert abs(p.z+e.z-656)<.01
 bounds=[p.x-e.x,p.y-e.y,p.x+e.x,p.y+e.y];target=plan['roofs'][row['actor']]
 assert max(abs(bounds[i]-target[i]) for i in range(4))<.01
 assert snapshot(a)['components']==before[row['path']]['components'],'Ceiling finish changed'
 rects.append(bounds)
checks=0
for ix in range(-3524,2654,25):
 for iy in range(-3136,2214,25):
  x,y=ix+.137,iy+.173
  expected=any(l<=x<=r and b<=y<=t for l,b,r,t in plan['outline'])
  count=sum(l<=x<=r and b<=y<=t for l,b,r,t in rects)
  assert count==int(expected),('Roof gap, overlap or overhang',x,y,count,expected)
  checks+=1
closed=0
for row in report['walls']:
 a=actors[row['path']];c=a.get_component_by_class(u.StaticMeshComponent);snap=snapshot(a)
 for field in ['location','rotation','scale','label','hidden']:assert snap[field]==before[row['path']][field]
 assert snap['components'][0]['materials']==before[row['path']]['components'][0]['materials']
 p,e,_=u.SystemLibrary.get_component_bounds(c);bounds=[p.x-e.x,p.y-e.y,p.x+e.x,p.y+e.y]
 assert max(abs(bounds[i]-row['new_bounds'][i]) for i in range(4))<.1
 assert c.static_mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
 dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(c.static_mesh,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 weld=u.GeometryScriptWeldEdgesOptions();weld.set_editor_property('tolerance',.0001);u.GeometryScript_MeshRepair.weld_mesh_edges(dm,weld)
 assert u.GeometryScript_MeshQueries.get_is_closed_mesh(dm),('Open cut wall',row['actor'])
 closed+=1
result=dict(owner_objects_preserved=preserved,roofs=7,walls=6,closed_wall_meshes=closed,roof_scale_z=2,room_ceiling_z_cm=456,roof_top_z_cm=656,coverage_samples=checks,backup=report['backup'])
(DEST/'verified.json').write_text(json.dumps(result,indent=2));u.log('ROOF_ALIGNMENT_VERIFIED '+json.dumps(result))
