"""Attach the new exterior without altering prison actors; retain the superseded outdoor yard asset."""
import unreal as u,json,datetime,shutil,hashlib,sys,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'));import exterior_layout as L
E=u.get_editor_subsystem(u.EditorActorSubsystem);LE=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert LE.load_level('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
def fingerprint(a):
 c=a.get_component_by_class(u.StaticMeshComponent)
 return dict(name=a.get_path_name(),label=a.get_actor_label(),cls=a.get_class().get_name(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),mesh=c.static_mesh.get_path_name() if c and c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()] if c else [])
before={a.get_path_name():fingerprint(a) for a in E.get_all_level_actors()}
backup=ROOT/'Saved/Backups'/('ExteriorAttach_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap');(backup/'actors.json').write_text(json.dumps(before,indent=2,ensure_ascii=False),encoding='utf-8')
level=u.EditorLevelUtils.add_level_to_world(world,'/Game/Maps/PrisonExterior',u.LevelStreamingAlwaysLoaded);assert level
old=[a for a in E.get_all_level_actors() if a.get_name()=='StaticMeshActor_1826' and a.get_path_name() in before]
assert len(old)==1 and old[0].get_actor_label().startswith('Exterior prison yard')
yard=old[0];yard.modify();yard.set_actor_hidden_in_game(True);yard.set_actor_enable_collision(False);yard.static_mesh_component.set_visibility(False,True)
after={a.get_path_name():fingerprint(a) for a in E.get_all_level_actors() if a.get_path_name() in before}
assert before==after,'Original actor transform, mesh or material changed.'
component=[a.get_component_by_class(u.PCGComponent) for a in E.get_all_level_actors() if a.get_actor_label()=='PrisonExterior | Baked PCG woodland'][0];assert component
instances=sum(c.get_instance_count() for c in component.get_owner().get_components_by_class(u.InstancedStaticMeshComponent))
expected=sum(len(v) for v in json.loads((ROOT/'SourceAssets/Exterior/Layout/forest_points.json').read_text()).values());assert instances==expected,instances
assert component.generation_trigger==u.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND
points=json.loads((ROOT/'SourceAssets/Exterior/Layout/forest_points.json').read_text())
for category,pp in points.items():
 for x,y,*rest in pp:
  assert not (abs(x-L.CX)<=L.BX+L.RESERVE and abs(y-L.CY)<=L.BY+L.RESERVE),(category,x,y)
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout')
report=dict(prison_actors_preserved=len(before),instances=instances,reservation_m=20,road_width_m=6,terrain_m=756,backup=str(backup),outdoor_level='/Game/Maps/PrisonExterior',runtime_generation=False)
(ROOT/'Saved/ExteriorResearch/validation.json').write_text(json.dumps(report,indent=2));u.log('EXTERIOR_ATTACHED '+json.dumps(report))
