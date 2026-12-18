"""Animate the owner-placed outdoor exit using the existing replicated keypad gate/UI."""
import unreal as u,json,datetime,shutil,gc
from pathlib import Path
R=Path(__file__).resolve().parents[1];E=u.get_editor_subsystem(u.EditorActorSubsystem);A=u.EditorAssetLibrary
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors=list(E.get_all_level_actors());main={a.get_name():a for a in actors if a.get_path_name().startswith('/Game/Maps/PrisonLayout.')}
old=main['StaticMeshActor_716'];keypad=main['StaticMeshActor_719'];c=old.static_mesh_component;source=c.static_mesh
assert 'Industrial_Bunker_Door_20261216' in source.get_path_name()
assert sum((x-y)**2 for x,y in zip(old.get_actor_location().to_tuple(),[120,-2640,154]))<.01
existing=next((a for a in actors if isinstance(a,u.GlistCodeGate) and a.get_editor_property('keypad')==keypad),None)
def snap(a):return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=a.get_actor_rotation().export_text(),scale=list(a.get_actor_scale3d().to_tuple()),hidden=a.get_editor_property('hidden'),meshes=[dict(mesh=sc.static_mesh.get_path_name() if sc.static_mesh else None,materials=[m.get_path_name() if m else None for m in sc.get_materials()],visible=sc.is_visible(),collision=str(sc.get_collision_enabled())) for sc in a.get_components_by_class(u.StaticMeshComponent)])
before={a.get_path_name():snap(a) for a in actors}
backup=R/'Saved/Backups'/('ExitCodeGate_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
for name in ['PrisonLayout','PrisonExterior']:shutil.copy2(R/('Content/Maps/'+name+'.umap'),backup/(name+'.umap'))
(backup/'actors.json').write_text(json.dumps(before,indent=2))
base='/Game/Prison/Props/ExitCodeGate';origin=u.Vector(120,-2640,0);materials=list(c.get_materials());meshes={}
# Geometry is baked into the gate's unit-scale local frame, preserving the owner's dimensions and UVs.
for part in ['Frame','Left','Right']:
 dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(source,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD(lod_type=u.GeometryScriptLODType.RENDER_DATA));assert out==u.GeometryScriptOutcomePins.SUCCESS
 u.GeometryScript_MeshTransforms.transform_mesh(dm,old.get_actor_transform());u.GeometryScript_MeshTransforms.translate_mesh(dm,u.Vector(-120,2640,0))
 cutter=u.DynamicMesh();u.GeometryScript_Primitives.append_box(cutter,u.GeometryScriptPrimitiveOptions(),u.Transform(location=u.Vector(0,0,141.3)),100,251,292.6,origin=u.GeometryScriptPrimitiveOriginMode.CENTER)
 u.GeometryScript_MeshBooleans.apply_mesh_boolean(dm,u.Transform(),cutter,u.Transform(),u.GeometryScriptBooleanOperation.SUBTRACT if part=='Frame' else u.GeometryScriptBooleanOperation.INTERSECTION,u.GeometryScriptMeshBooleanOptions())
 if part!='Frame':
  cut=u.Transform(rotation=u.MathLibrary.make_rot_from_z(u.Vector(0,1,0)))
  opt=u.GeometryScriptMeshPlaneCutOptions();opt.set_editor_property('flip_cut_side',part=='Right');u.GeometryScript_MeshBooleans.apply_mesh_plane_cut(dm,cut,opt)
  u.GeometryScript_MeshTransforms.translate_mesh(dm,u.Vector(0,121.5 if part=='Left' else -121.5,0))
 path=base+'/SM_ExitGate_'+part+'_Playable';assert not A.does_asset_exist(path)
 mesh=A.duplicate_asset('/Engine/BasicShapes/Cube',path);assert mesh
 opts=u.GeometryScriptCopyMeshToAssetOptions();opts.set_editor_property('replace_materials',True);opts.set_editor_property('new_materials',materials);opts.set_editor_property('enable_recompute_tangents',True)
 _,out=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,mesh,opts,u.GeometryScriptMeshWriteLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom');agg.set_editor_property('box_elems',[]);mesh.get_editor_property('body_setup').set_editor_property('agg_geom',agg)
 mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 assert A.save_loaded_asset(mesh);meshes[part]=mesh;del dm;gc.collect()
gate=existing or E.spawn_actor_from_class(u.GlistCodeGate,origin,u.Rotator());gate.set_actor_location(origin,False,True);gate.set_actor_label('Outdoor Exit | Code 0000');gate.set_folder_path('Gameplay/CodeGates')
gate.set_editor_property('keypad',keypad);gate.set_editor_property('access_code','0000');gate.set_editor_property('motion_seconds',1.5);gate.set_editor_property('swing_degrees',95.)
gate.get_editor_property('left_hinge').set_relative_location(u.Vector(0,-121.5,0),False,True);gate.get_editor_property('right_hinge').set_relative_location(u.Vector(0,121.5,0),False,True)
for prop,part in [('frame','Frame'),('left_leaf','Left'),('right_leaf','Right')]:
 sc=gate.get_editor_property(prop);sc.set_static_mesh(meshes[part])
 for i,m in enumerate(materials):sc.set_material(i,m)
old.modify();c.modify();old.set_actor_hidden_in_game(True);old.set_is_temporarily_hidden_in_editor(True);old.set_actor_enable_collision(False);c.set_visibility(False);old.set_folder_path('Archive/OriginalExitGate')
for a in actors:
 if a!=old and a!=existing:assert snap(a)==before[a.get_path_name()],a.get_path_name()
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout')
assert (R/'Content/Maps/PrisonExterior.umap').read_bytes()==(backup/'PrisonExterior.umap').read_bytes()
report=dict(backup=str(backup),original=old.get_path_name(),gate=gate.get_path_name(),keypad=keypad.get_path_name(),origin=list(origin.to_tuple()),hinge_width=121.5,meshes={k:v.get_path_name() for k,v in meshes.items()},unchanged_owner_actors=len(actors)-1)
(R/'Saved/ExitCodeGate/installed.json').write_text(json.dumps(report,indent=2));u.log('EXIT_CODE_GATE_INSTALLED '+json.dumps(report))
# Isolated functional copy: only the new gate is exercised by the existing acceptance probe.
for a in actors:
 if isinstance(a,u.GlistCodeGate) and a!=gate:E.destroy_actor(a)
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Tests/ExitCodeGateValidation')
