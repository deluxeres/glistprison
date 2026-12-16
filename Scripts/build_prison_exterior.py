"""Build the editor-generated exterior in its own always-loaded level; attach only after validation."""
import unreal as u,json,sys,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'));import exterior_layout as L
A=u.EditorAssetLibrary;AT=u.AssetToolsHelpers.get_asset_tools();E=u.get_editor_subsystem(u.EditorActorSubsystem);LE=u.get_editor_subsystem(u.LevelEditorSubsystem)
BASE='/Game/Prison/Exterior';SOURCE=ROOT/'SourceAssets/Exterior'
assets=json.loads((SOURCE/'Prepared/unreal_assets.json').read_text());groups=json.loads((SOURCE/'Layout/forest_points.json').read_text())
assert not A.does_asset_exist('/Game/Maps/PrisonExterior'), 'Exterior already exists; preserve current authoring.'
world=u.EditorLoadingAndSavingUtils.new_blank_map(False);assert world
land=u.GlistExteriorBuilder.create_terrain(str(SOURCE/'Layout/Terrain.r16'),u.load_asset(BASE+'/Materials/M_ForestGround'),u.Vector(L.CX-L.EXTENT,L.CY-L.EXTENT,0),L.SIZE,L.SPACING);assert land
for name in ['RingRoad','AccessRoad','RingShoulderA','RingShoulderB','AccessShoulderA','AccessShoulderB']:
 mesh=u.load_asset(assets['SM_'+name]);a=E.spawn_actor_from_class(u.StaticMeshActor,u.Vector());a.set_actor_label('PrisonExterior | '+name);a.set_folder_path('PrisonExterior/Roads');c=a.static_mesh_component;c.set_static_mesh(mesh);c.set_mobility(u.ComponentMobility.STATIC);c.set_collision_profile_name('BlockAll' if 'Road' in name else 'NoCollision')
 # Legacy OBJ import converts handedness. Recover intended signed world coordinates from the measured bounds.
 b=mesh.get_bounding_box();expected_y=(L.CY if name.startswith('Ring') else (L.ACCESS_Y+(L.ACCESS_Y-31000))*.5)
 if abs((b.min.y+b.max.y)*.5+expected_y)<abs((b.min.y+b.max.y)*.5-expected_y):a.set_actor_scale3d(u.Vector(1,-1,1))
 expected_x=L.CX
 if name.startswith('Ring') and abs((b.min.x+b.max.x)*.5+expected_x)<abs((b.min.x+b.max.x)*.5-expected_x):
  sc=a.get_actor_scale3d();sc.x=-1;a.set_actor_scale3d(sc)
 a.tags=['PrisonExterior','ServiceRoad' if 'Road' in name else 'GravelShoulder']
# A thin distant haze hides the distant terrain edge without fogging the interior.
fog=E.spawn_actor_from_class(u.ExponentialHeightFog,u.Vector(L.CX,L.CY,0));fog.set_actor_label('PrisonExterior | Distant woodland haze');fog.set_folder_path('PrisonExterior/Atmosphere')
fc=fog.get_component_by_class(u.ExponentialHeightFogComponent);fc.set_editor_property('fog_density',.014);fc.set_editor_property('fog_height_falloff',.12);fc.set_editor_property('start_distance',14000.);fc.set_editor_property('fog_max_opacity',.92);fc.set_editor_property('fog_inscattering_luminance',u.LinearColor(.23,.29,.30,1));fc.set_editor_property('enable_volumetric_fog',False)
collections={
 'TreesNear':([assets['SM_Pine_'+str(i)] for i in [1,2,3]]+[assets['SM_Spruce_'+str(i)] for i in [1,2,3]],22000,True),
 'TreesFar':([assets['SM_Pine_'+str(i)] for i in [1,2,3]]+[assets['SM_Spruce_'+str(i)] for i in [1,2,3]],42000,False),
 'Saplings':([assets['SM_fir_sapling_'+str(i)] for i in [1,2,3]],19000,True),
 'Ferns':([assets['SM_fern_02_'+str(i)] for i in [1,2,3]],15000,False),
 'Grass':([assets['SM_GrassClump_'+str(i)] for i in [1,2,3]],11000,False),
 'Rocks':([assets['SM_MossRock_'+str(i)] for i in [1,2,3]],17000,True),
 'Branches':([assets['SM_dry_branches_medium_01_'+str(i)] for i in [1,2,3]],14000,False),
 'Shrubs':([assets['SM_Shrub']],16000,False)}
graph=AT.create_asset('PCG_PrisonWoodland',BASE+'/PCG',u.PCGGraph,u.PCGGraphFactory());assert graph
for row,(label,points) in enumerate(groups.items()):
 node,settings=graph.add_node_of_type(u.PCGCreatePointsSettings);node.set_node_position(0,row*260)
 settings.set_editor_property('coordinate_space',u.PCGCoordinateSpace.WORLD);settings.set_editor_property('cull_points_outside_volume',False)
 data=[]
 for x,y,z,yaw,sx,sy,sz,seed in points:
  p=u.PCGPoint();p.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(pitch=0,yaw=yaw,roll=0),scale=u.Vector(sx,sy,sz));p.seed=seed;p.density=1.;p.bounds_min=u.Vector(-20,-20,0);p.bounds_max=u.Vector(20,20,50);data.append(p)
 settings.set_editor_property('points_to_create',data)
 spawner,sp=graph.add_node_of_type(u.PCGStaticMeshSpawnerSettings);spawner.set_node_position(350,row*260);sp.set_editor_property('synchronous_load',True);sp.set_editor_property('allow_descriptor_changes',False)
 sp.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
 meshes,cull,shadows=collections[label];entries=[]
 for path in meshes:
  entry=u.PCGMeshSelectorWeightedEntry();d=entry.get_editor_property('descriptor');d.set_editor_property('static_mesh',u.load_asset(path));d.set_editor_property('component_class',u.HierarchicalInstancedStaticMeshComponent);d.set_editor_property('use_default_collision',False)
  d.set_editor_property('instance_start_cull_distance',int(cull*.8));d.set_editor_property('instance_end_cull_distance',cull)
  d.set_editor_property('cast_shadow',shadows);d.set_editor_property('cast_far_shadow',False);d.set_editor_property('affect_distance_field_lighting',label=='TreesNear');d.set_editor_property('can_ever_affect_navigation',False);d.set_editor_property('generate_overlap_events',False)
  d.set_editor_property('visible_in_ray_tracing',label in ['TreesNear','Rocks']);d.set_editor_property('evaluate_world_position_offset',False)
  body=d.get_editor_property('body_instance');body.set_editor_property('collision_enabled',u.CollisionEnabled.NO_COLLISION);body.set_editor_property('collision_profile_name','NoCollision');d.set_editor_property('body_instance',body)
  entry.set_editor_property('descriptor',d);entry.weight=1;entries.append(entry)
 sp.get_editor_property('mesh_selector_parameters').set_editor_property('mesh_entries',entries)
 assert graph.add_edge(node,'Out',spawner,'In')
 assert graph.add_edge(spawner,'Out',graph.get_output_node(),'Out')
assert A.save_loaded_asset(graph)
component=u.GlistExteriorBuilder.create_forest_component(graph,u.Vector(L.CX,L.CY,1000),u.Vector(L.EXTENT,L.EXTENT,6000),'PrisonExterior | Baked PCG woodland');assert component
assert u.GlistExteriorBuilder.generate_forest(component,180.),'PCG generation timed out'
instances=[]
for c in component.get_owner().get_components_by_class(u.InstancedStaticMeshComponent):
 n=c.get_instance_count();instances.append(dict(mesh=c.static_mesh.get_path_name(),count=n,start=c.instance_start_cull_distance,end=c.instance_end_cull_distance));u.log('EXTERIOR_PCG '+str(n)+' '+c.get_name())
assert sum(c['count'] for c in instances)==sum(len(p) for p in groups.values()),instances
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonExterior')
(ROOT/'Saved/ExteriorResearch/generated_instances.json').write_text(json.dumps(instances,indent=2))
u.log('EXTERIOR_LEVEL_READY instances='+str(sum(c['count'] for c in instances)))
