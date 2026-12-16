"""Read-only acceptance checks for the attached exterior and preserved original map actors."""
import unreal as u,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'));import exterior_layout as L
report=json.loads((ROOT/'Saved/ExteriorResearch/validation.json').read_text());before=json.loads((Path(report['backup'])/'actors.json').read_text(encoding='utf-8'))
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout');E=u.get_editor_subsystem(u.EditorActorSubsystem);actors=E.get_all_level_actors()
def fingerprint(a):
 c=a.get_component_by_class(u.StaticMeshComponent)
 return dict(name=a.get_path_name(),label=a.get_actor_label(),cls=a.get_class().get_name(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),mesh=c.static_mesh.get_path_name() if c and c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()] if c else [])
after={a.get_path_name():fingerprint(a) for a in actors if a.get_path_name() in before};assert before==after
forest=[a for a in actors if a.get_actor_label()=='PrisonExterior | Baked PCG woodland'][0];component=forest.get_component_by_class(u.PCGComponent);assert component.generation_trigger==u.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND
counts={};upright=0
for c in forest.get_components_by_class(u.InstancedStaticMeshComponent):
 n=c.get_instance_count();counts[c.get_name()]=n
 assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
 assert c.get_editor_property('lighting_channels').channel1
 for i in range(n):
  t=c.get_instance_transform(i,world_space=True);up=u.MathLibrary.transform_direction(t,u.Vector(0,0,1));assert up.z>.999,(c.get_name(),i,up);upright+=1
groups=json.loads((ROOT/'SourceAssets/Exterior/Layout/forest_points.json').read_text())
expected=sum(len(v) for v in groups.values())
assert upright==expected
for pp in groups.values():
 for x,y,*rest in pp:
  assert not (abs(x-L.CX)<=L.BX+L.RESERVE and abs(y-L.CY)<=L.BY+L.RESERVE)
  assert L.allowed(x,y,200)
for a in actors:
 if a.get_path_name() in before:
  for c in a.get_components_by_class(u.PrimitiveComponent):assert not c.get_editor_property('lighting_channels').channel1,(a.get_actor_label(),c.get_name())
report.update(instances=upright,upright_instances=upright,existing_objects_verified=len(before),original_objects_use_exterior_light_channel=False)
(ROOT/'Saved/ExteriorResearch/validation_final.json').write_text(json.dumps(report,indent=2));u.log('EXTERIOR_ACCEPTANCE_PASSED '+json.dumps(report))
