import unreal as u,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];E=u.get_editor_subsystem(u.EditorActorSubsystem);LE=u.get_editor_subsystem(u.LevelEditorSubsystem);assert LE.load_level('/Game/Maps/PrisonExterior')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
graph=u.load_asset('/Game/Prison/Exterior/PCG/PCG_PrisonWoodland');groups=json.loads((ROOT/'SourceAssets/Exterior/Layout/forest_points.json').read_text())
nodes=[n for n in graph.get_editor_property('nodes') if isinstance(n.get_settings(),u.PCGCreatePointsSettings)];assert len(nodes)==len(groups)
for node,rows in zip(nodes,groups.values()):
 pp=[]
 for x,y,z,yaw,sx,sy,sz,seed in rows:
  p=u.PCGPoint();p.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(pitch=0,yaw=yaw,roll=0),scale=u.Vector(sx,sy,sz));p.seed=seed;p.density=1.;p.bounds_min=u.Vector(-20,-20,0);p.bounds_max=u.Vector(20,20,50);pp.append(p)
 node.get_settings().set_editor_property('points_to_create',pp)
for node in graph.get_editor_property('nodes'):
 s=node.get_settings()
 if isinstance(s,u.PCGStaticMeshSpawnerSettings):
  selector=s.get_editor_property('mesh_selector_parameters');entries=selector.get_editor_property('mesh_entries')
  for entry in entries:
   d=entry.get_editor_property('descriptor');d.set_editor_property('lighting_channels',u.LightingChannels(channel0=True,channel1=True,channel2=False));entry.set_editor_property('descriptor',d)
  selector.set_editor_property('mesh_entries',entries)
assert u.EditorAssetLibrary.save_loaded_asset(graph)
actors=E.get_all_level_actors()
for a in actors:
 if isinstance(a,u.LandscapeProxy):a.set_editor_property('lighting_channels',u.LightingChannels(channel0=True,channel1=True,channel2=False))
 if isinstance(a,u.StaticMeshActor):a.static_mesh_component.set_editor_property('lighting_channels',u.LightingChannels(channel0=True,channel1=True,channel2=False))
component=[a.get_component_by_class(u.PCGComponent) for a in actors if a.get_actor_label()=='PrisonExterior | Baked PCG woodland'][0]
assert u.GlistExteriorBuilder.generate_forest(component,180.)
# PCG's serialized managed components may retain their old descriptor channels.
for c in component.get_owner().get_components_by_class(u.InstancedStaticMeshComponent):
 c.set_editor_property('lighting_channels',u.LightingChannels(channel0=True,channel1=True,channel2=False))
found=[a for a in actors if a.get_actor_label()=='PrisonExterior | Soft woodland sky fill - exterior channel only']
light=found[0] if found else E.spawn_actor_from_class(u.DirectionalLight,u.Vector(0,0,5000),u.Rotator(pitch=-42,yaw=-140,roll=0));light.set_actor_label('PrisonExterior | Soft woodland sky fill - exterior channel only');light.set_folder_path('PrisonExterior/Atmosphere')
c=light.get_component_by_class(u.DirectionalLightComponent);c.set_mobility(u.ComponentMobility.MOVABLE);c.set_intensity(3.5);c.set_editor_property('use_temperature',True);c.set_editor_property('temperature',7000.);c.set_editor_property('light_source_angle',5.);c.set_editor_property('indirect_lighting_intensity',0.);c.set_editor_property('lighting_channels',u.LightingChannels(channel0=False,channel1=True,channel2=False));c.set_editor_property('atmosphere_sun_light',False)
for label,pitch,yaw,intensity in [('Woodland diffuse backfill',-35,40,1.25),('Woodland diffuse overhead',-85,0,.75)]:
 label='PrisonExterior | '+label
 found=[a for a in actors if a.get_actor_label()==label]
 a=found[0] if found else E.spawn_actor_from_class(u.DirectionalLight,u.Vector(0,0,5000),u.Rotator(pitch=pitch,yaw=yaw,roll=0))
 a.set_actor_label(label);a.set_folder_path('PrisonExterior/Atmosphere')
 c=a.get_component_by_class(u.DirectionalLightComponent);c.set_mobility(u.ComponentMobility.MOVABLE);c.set_intensity(intensity)
 c.set_editor_property('cast_shadows',False);c.set_editor_property('indirect_lighting_intensity',0.)
 c.set_editor_property('use_temperature',True);c.set_editor_property('temperature',7500.)
 c.set_editor_property('lighting_channels',u.LightingChannels(channel0=False,channel1=True,channel2=False));c.set_editor_property('atmosphere_sun_light',False)
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonExterior')
u.log('EXTERIOR_TREES_UPRIGHT_AND_FILL_SAVED')
