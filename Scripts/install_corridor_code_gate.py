"""Create cut copies and install a native code gate, preserving the owner's scene."""
import unreal as u,json,datetime,shutil,gc
from pathlib import Path
root=Path(__file__).resolve().parents[1];A=u.EditorAssetLibrary
backup=root/'Saved/Backups'/('corridor_code_gate_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
ed=u.get_editor_subsystem(u.EditorActorSubsystem);actors={a.get_name():a for a in ed.get_all_level_actors()}
old=actors['StaticMeshActor_709'];comp=old.get_component_by_class(u.StaticMeshComponent);source=comp.static_mesh;mat=comp.get_material(0)
origin=u.Vector(-1150,500,0);base='/Game/Prison/Props/CorridorCodeGate'
report={'backup':str(backup),'cuts':[],'meshes':[]}
def load_world(a,offset):
 dm=u.DynamicMesh();c=a.get_component_by_class(u.StaticMeshComponent)
 dm,result=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(c.static_mesh,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
 assert result==u.GeometryScriptOutcomePins.SUCCESS,result
 u.GeometryScript_MeshTransforms.transform_mesh(dm,a.get_actor_transform())
 u.GeometryScript_MeshTransforms.translate_mesh(dm,offset)
 return dm
def box():
 dm=u.DynamicMesh()
 u.GeometryScript_Primitives.append_box(dm,u.GeometryScriptPrimitiveOptions(),u.Transform(location=u.Vector(0,0,(6.875+302.975)/2)),100,303.1,302.975-6.875,origin=u.GeometryScriptPrimitiveOriginMode.CENTER)
 return dm
def write(dm,name,material,template=source):
 path=base+'/'+name
 mesh=u.load_asset(path) if A.does_asset_exist(path) else A.duplicate_asset(template.get_path_name(),path);assert mesh
 opts=u.GeometryScriptCopyMeshToAssetOptions();opts.set_editor_property('replace_materials',True);opts.set_editor_property('new_materials',[material]);opts.set_editor_property('enable_recompute_tangents',True)
 dm,result=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,mesh,opts,u.GeometryScriptMeshWriteLOD())
 assert result==u.GeometryScriptOutcomePins.SUCCESS,result
 mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 assert A.save_loaded_asset(mesh)
 report['meshes'].append(dict(path=path,bounds=str(mesh.get_bounding_box())))
 return mesh
meshes={}
for part in ['Frame','Left','Right']:
 if part=='Frame' and A.does_asset_exist(base+'/SM_CodeGate_Frame'):
  meshes[part]=u.load_asset(base+'/SM_CodeGate_Frame');continue
 dm=load_world(old,u.Vector(1150,-500,0))
 u.log('GATE_BUILD_'+part)
 u.GeometryScript_MeshBooleans.apply_mesh_boolean(dm,u.Transform(),box(),u.Transform(),u.GeometryScriptBooleanOperation.SUBTRACT if part=='Frame' else u.GeometryScriptBooleanOperation.INTERSECTION,u.GeometryScriptMeshBooleanOptions())
 if part!='Frame':
  # Plane normal +Y; default cut retains its negative side.
  cut=u.Transform(rotation=u.MathLibrary.make_rot_from_z(u.Vector(0,1,0)),location=u.Vector(0,0,0))
  opts=u.GeometryScriptMeshPlaneCutOptions();opts.set_editor_property('flip_cut_side',part=='Right')
  u.GeometryScript_MeshBooleans.apply_mesh_plane_cut(dm,cut,opts)
  u.GeometryScript_MeshTransforms.translate_mesh(dm,u.Vector(0,151.55 if part=='Left' else -151.55,0))
 meshes[part]=write(dm,'SM_CodeGate_'+part,mat)
 del dm;gc.collect()
existing=[a for a in ed.get_all_level_actors() if isinstance(a,u.GlistCodeGate)]
gate=existing[0] if existing else ed.spawn_actor_from_class(u.GlistCodeGate,u.Vector(-1150,500,0),u.Rotator())
gate.set_actor_location(u.Vector(-1150,500,0),False,False);gate.set_actor_label('Corridor Gate | Code 0000');gate.set_folder_path('Gameplay/CodeGates')
gate.get_editor_property('left_hinge').set_relative_location(u.Vector(0,-151.55,0),False,False)
gate.get_editor_property('right_hinge').set_relative_location(u.Vector(0,151.55,0),False,False)
gate.set_editor_property('keypad',actors['StaticMeshActor_2059'])
for prop,part in [('frame','Frame'),('left_leaf','Left'),('right_leaf','Right')]:
 c=gate.get_editor_property(prop);c.set_static_mesh(meshes[part]);c.set_material(0,mat)
old.set_actor_hidden_in_game(True);old.set_is_temporarily_hidden_in_editor(True);old.set_actor_enable_collision(False)
comp.set_visibility(False)
old.set_folder_path('Archive/OriginalCodeGate')
# Only trim the two mesh sections over these doors. The other meshes are shared assets.
top=317.7539176940918+.3
for name in ['StaticMeshActor_975','StaticMeshActor_1076']:
 if A.does_asset_exist(base+'/SM_TrimmedHeader_'+name):continue
 a=actors[name];c=a.get_component_by_class(u.StaticMeshComponent);dm=load_world(a,u.Vector())
 opts=u.GeometryScriptMeshPlaneCutOptions();opts.set_editor_property('flip_cut_side',True)
 u.GeometryScript_MeshBooleans.apply_mesh_plane_cut(dm,u.Transform(location=u.Vector(0,0,top)),opts)
 # Restore the original actor transform and edit only its mesh reference.
 u.GeometryScript_MeshTransforms.inverse_transform_mesh(dm,a.get_actor_transform())
 material=c.get_material(0)
 if material.get_path_name().startswith('/Engine/'):
  material=u.load_asset('/Game/Prison/Materials/M_002_Iron')
 c.set_static_mesh(write(dm,'SM_TrimmedHeader_'+name,material,c.static_mesh));c.set_material(0,material)
 report['cuts'].append(dict(actor=name,world_bottom_cm=top))
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
report['gate']=gate.get_name();report['saved']=True
(root/'Saved/corridor_code_gate_install.json').write_text(json.dumps(report,indent=2))
