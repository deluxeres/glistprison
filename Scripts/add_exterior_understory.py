"""Append CC0 low shrubs to the exterior PCG graph without replacing its other layers."""
import unreal as u,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'));import exterior_layout as L
A=u.EditorAssetLibrary;AT=u.AssetToolsHelpers.get_asset_tools();SOURCE=ROOT/'SourceAssets/Exterior';BASE='/Game/Prison/Exterior'
dest=BASE+'/Foliage/SM_Shrub'
if not A.does_directory_exist(dest):
 t=u.AssetImportTask();t.filename=str(SOURCE/'Prepared/SM_Shrub.glb');t.destination_path=dest;t.automated=True;t.save=True;AT.import_asset_tasks([t])
paths=A.list_assets(dest,True,False);meshes=[u.load_asset(p) for p in paths if A.find_asset_data(p).asset_class_path.asset_name=='StaticMesh'];assert len(meshes)==1
mesh=meshes[0];assert u.GlistExteriorBuilder.configure_forest_mesh(mesh);assert A.save_loaded_asset(mesh)
assets=json.loads((SOURCE/'Prepared/unreal_assets.json').read_text());assets['SM_Shrub']=mesh.get_path_name();(SOURCE/'Prepared/unreal_assets.json').write_text(json.dumps(assets,indent=2))
groups=json.loads((SOURCE/'Layout/forest_points.json').read_text());groups['Shrubs']=L.shrub_points();(SOURCE/'Layout/forest_points.json').write_text(json.dumps(groups,separators=(',',':')))
meta=json.loads((SOURCE/'Layout/layout.json').read_text());meta['counts']={k:len(v) for k,v in groups.items()};(SOURCE/'Layout/layout.json').write_text(json.dumps(meta,indent=2))
graph=u.load_asset(BASE+'/PCG/PCG_PrisonWoodland')
if len([n for n in graph.get_editor_property('nodes') if isinstance(n.get_settings(),u.PCGCreatePointsSettings)])==7:
 n,s=graph.add_node_of_type(u.PCGCreatePointsSettings);n.set_node_position(0,1820);s.set_editor_property('coordinate_space',u.PCGCoordinateSpace.WORLD);s.set_editor_property('cull_points_outside_volume',False)
 sp,settings=graph.add_node_of_type(u.PCGStaticMeshSpawnerSettings);sp.set_node_position(350,1820);settings.set_editor_property('synchronous_load',True);settings.set_editor_property('allow_descriptor_changes',False);settings.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
 entry=u.PCGMeshSelectorWeightedEntry();d=entry.get_editor_property('descriptor');d.set_editor_property('static_mesh',mesh);d.set_editor_property('component_class',u.HierarchicalInstancedStaticMeshComponent)
 d.set_editor_property('use_default_collision',False);d.set_editor_property('instance_start_cull_distance',12800);d.set_editor_property('instance_end_cull_distance',16000)
 for key in ['cast_shadow','cast_far_shadow','affect_distance_field_lighting','can_ever_affect_navigation','generate_overlap_events','visible_in_ray_tracing','evaluate_world_position_offset']:d.set_editor_property(key,False)
 body=d.get_editor_property('body_instance');body.set_editor_property('collision_enabled',u.CollisionEnabled.NO_COLLISION);body.set_editor_property('collision_profile_name','NoCollision');d.set_editor_property('body_instance',body)
 entry.set_editor_property('descriptor',d);entry.weight=1;settings.get_editor_property('mesh_selector_parameters').set_editor_property('mesh_entries',[entry]);assert graph.add_edge(n,'Out',sp,'In');assert graph.add_edge(sp,'Out',graph.get_output_node(),'Out')
assert A.save_loaded_asset(graph)
exec(compile((ROOT/'Scripts/finalize_exterior_foliage.py').read_text(encoding='utf-8'),str(ROOT/'Scripts/finalize_exterior_foliage.py'),'exec'))
u.log('EXTERIOR_UNDERSTORY_ADDED '+str(len(groups['Shrubs'])))
