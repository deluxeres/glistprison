"""Split the owner's six current cell fronts into stationary frames and sliding leaves."""
import unreal as u,json,datetime,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];E=u.get_editor_subsystem(u.EditorActorSubsystem);A=u.EditorAssetLibrary
BASE='/Game/Prison/Props/CellReleaseUpdated';SOURCE='/Game/Prison/Props/main_cameras/Meshy_AI_Cell_Block_A_1101_20261215_texture/StaticMeshes/Meshy_AI_Cell_Block_A_1101_20261215_texture'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors=list(E.get_all_level_actors())
def snap(a):
 return dict(label=a.get_actor_label(),transform=[list(a.get_actor_location().to_tuple()),list(a.get_actor_rotation().to_tuple()),list(a.get_actor_scale3d().to_tuple())],tags=[str(t) for t in a.tags],components=[dict(mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
before={a.get_path_name():snap(a) for a in actors}
backup=ROOT/'Saved/Backups'/('UpdatedCellGates_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
for name in ['PrisonLayout','PrisonExterior']:shutil.copy2(ROOT/('Content/Maps/'+name+'.umap'),backup/(name+'.umap'))
(backup/'actors.json').write_text(json.dumps(before,indent=2))
source=u.load_asset(SOURCE);assert source
fronts=[a for a in actors if a.get_path_name().startswith('/Game/Maps/PrisonLayout.') and any(c.static_mesh==source for c in a.get_components_by_class(u.StaticMeshComponent))]
assert len(fronts)==6,len(fronts)
assert not any('CellRelease.Moving' in [str(t) for t in a.tags] for a in actors),'Already configured'
control=next(a for a in actors if isinstance(a,u.GlistCellDoorControl))
materials=list(fronts[0].static_mesh_component.get_materials());assert len(materials)==1
meshes={}
for part in ['Frame','Leaf']:
 dm=u.DynamicMesh();dm,result=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(source,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert result==u.GeometryScriptOutcomePins.SUCCESS
 tool=u.DynamicMesh();u.GeometryScript_Primitives.append_box(tool,u.GeometryScriptPrimitiveOptions(),u.Transform(location=u.Vector(.4,0,-2.6)),50,30,83.2,origin=u.GeometryScriptPrimitiveOriginMode.CENTER)
 u.GeometryScript_MeshBooleans.apply_mesh_boolean(dm,u.Transform(),tool,u.Transform(),u.GeometryScriptBooleanOperation.SUBTRACT if part=='Frame' else u.GeometryScriptBooleanOperation.INTERSECTION,u.GeometryScriptMeshBooleanOptions())
 path=BASE+'/SM_CellFront_'+part
 mesh=u.load_asset(path) if A.does_asset_exist(path) else A.duplicate_asset(SOURCE,path);assert mesh
 opts=u.GeometryScriptCopyMeshToAssetOptions();opts.set_editor_property('replace_materials',True);opts.set_editor_property('new_materials',materials);opts.set_editor_property('enable_recompute_tangents',True)
 _,result=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,mesh,opts,u.GeometryScriptMeshWriteLOD());assert result==u.GeometryScriptOutcomePins.SUCCESS
 mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 assert A.save_loaded_asset(mesh);meshes[part]=mesh
report=dict(backup=str(backup),doors=[],travel=[0,-128,0],leaf_local_box=[[-24.6,-15,-44.2],[25.4,15,39]])
allowed={control.get_path_name()}
for index,a in enumerate(sorted(fronts,key=lambda a:(a.get_actor_location().x,a.get_actor_location().y)),1):
 c=a.static_mesh_component;original=list(c.get_materials());a.modify();c.modify();c.set_static_mesh(meshes['Frame']);c.set_collision_profile_name('BlockAll')
 for i,m in enumerate(original):c.set_material(i,m)
 leaf=E.spawn_actor_from_class(u.StaticMeshActor,a.get_actor_location(),a.get_actor_rotation());assert leaf
 leaf.set_actor_label('Cell %02d | Sliding grille leaf'%index);leaf.set_folder_path('Gameplay/Guard cell release/Updated grilles')
 lc=leaf.static_mesh_component;lc.set_mobility(u.ComponentMobility.MOVABLE);lc.set_static_mesh(meshes['Leaf'])
 leaf.set_actor_scale3d(a.get_actor_scale3d())
 # Seat the slider on the corridor-side track, clear of the stationary bars.
 leaf.set_actor_location(a.get_actor_location()+a.get_actor_right_vector()*10,False,True)
 for i,m in enumerate(original):lc.set_material(i,m)
 lc.set_collision_profile_name('BlockAll');leaf.tags=['CellRelease.Moving','CellRelease.Collision']
 allowed.add(a.get_path_name());report['doors'].append(dict(frame=a.get_path_name(),leaf=leaf.get_path_name(),closed=list(leaf.get_actor_location().to_tuple()),offset=10))
control.modify();control.set_editor_property('travel',u.Vector(0,-128,0))
for a in actors:
 if a.get_path_name() not in allowed:assert snap(a)==before[a.get_path_name()],a.get_path_name()
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout')
(ROOT/'Saved/CellGateRepair/applied.json').write_text(json.dumps(report,indent=2))
u.log('UPDATED_CELL_GATES_INSTALLED '+str(len(fronts)))
# Functional test runs only on an isolated copy of the owner's current map.
E.spawn_actor_from_class(u.GlistCellDoorTestProbe,u.Vector(0,0,20))
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Tests/UpdatedCellDoorValidation')

