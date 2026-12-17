"""Verify saved cell repairs and prepare a separate client/server test level."""
import unreal as u,json,hashlib
from pathlib import Path
R=Path('D:/glistprison');report=json.loads((R/'Saved/CellGateRepair/applied.json').read_text());before=json.loads((Path(report['backup'])/'actors.json').read_text())
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout');assert world
E=u.get_editor_subsystem(u.EditorActorSubsystem);actors={a.get_path_name():a for a in E.get_all_level_actors()}
allowed={d['frame'] for d in report['doors']}
control=next(a for a in actors.values() if isinstance(a,u.GlistCellDoorControl));allowed.add(control.get_path_name())
def snap(a):return dict(label=a.get_actor_label(),transform=[list(a.get_actor_location().to_tuple()),list(a.get_actor_rotation().to_tuple()),list(a.get_actor_scale3d().to_tuple())],tags=[str(t) for t in a.tags],components=[dict(mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
for path,old in before.items():
 assert path in actors,path
 if path not in allowed:assert snap(actors[path])==old,path
for d in report['doors']:
 f=actors[d['frame']];leaf=actors[d['leaf']]
 assert snap(f)['transform']==before[d['frame']]['transform']
 assert f.static_mesh_component.get_materials()==leaf.static_mesh_component.get_materials()
 assert leaf.static_mesh_component.mobility==u.ComponentMobility.MOVABLE
 assert set(str(t) for t in leaf.tags)=={'CellRelease.Moving','CellRelease.Collision'}
 assert list(leaf.get_actor_location().to_tuple())==d['closed']
 assert leaf.static_mesh_component.static_mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
assert control.get_editor_property('travel')==u.Vector(0,-128,0)
assert hashlib.sha256((R/'Content/Maps/PrisonExterior.umap').read_bytes()).digest()==hashlib.sha256((Path(report['backup'])/'PrisonExterior.umap').read_bytes()).digest()
(R/'Saved/CellGateRepair/verified.json').write_text(json.dumps(dict(doors=6,unchanged_actors=len(before)-len(allowed),original_frame_transforms_preserved=True,materials_preserved=True,exterior_map_unchanged=True),indent=2))
for a in list(actors.values()):
 if isinstance(a,u.PlayerStart):E.destroy_actor(a)
p=control.get_editor_property('panel').get_actor_location()
for dx in [-42,42]:E.spawn_actor_from_class(u.PlayerStart,u.Vector(p.x+dx,p.y+137,94),u.Rotator(yaw=-90))
E.spawn_actor_from_class(u.GlistCellDoorTestProbe,u.Vector(0,0,20))
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Tests/UpdatedCellDoorNetworkValidation')
u.log('UPDATED_CELL_GATES_VERIFIED')
