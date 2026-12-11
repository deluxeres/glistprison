"""Install three trimmed copies; preserve the complete lower counter and owner scene."""
import unreal as u,json,shutil,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1]
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.')
backup=root/'Saved/Backups'/('kitchen_frame_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
actors={a.get_name():a for a in ed.get_all_level_actors()}
def snapshot():
 result={}
 for name,a in actors.items():
  p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
  result[name]=[round(float(v),5) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]]
 return result
before=snapshot();changes=[]
rows=json.loads((root/'Saved/KitchenMesh/counter_transforms.json').read_text())
dest='/Game/Prison/Props/KitchenServingFrame'
for row in rows:
 if row['name']=='StaticMeshActor_2248':continue
 a=actors[row['name']];c=a.get_component_by_class(u.StaticMeshComponent)
 assert c.static_mesh.get_path_name()==row['mesh'] or '/KitchenServingFrame/' in c.static_mesh.get_path_name()
 name='SM_ServingFrame_'+row['name'].split('_')[-1]
 task=u.AssetImportTask();task.filename=str(root/'SourceAssets/KitchenServingFrame'/(name+'.obj'));task.destination_path=dest;task.destination_name=name;task.automated=True;task.save=True;task.replace_existing=True
 o=u.FbxImportUI();o.import_mesh=True;o.import_materials=False;o.import_textures=False;o.automated_import_should_detect_type=False;o.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
 o.static_mesh_import_data.set_editor_property('convert_scene',False);o.static_mesh_import_data.set_editor_property('convert_scene_unit',False);o.static_mesh_import_data.set_editor_property('combine_meshes',True)
 o.static_mesh_import_data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
 task.options=o;task.factory=u.FbxFactory();u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
 mesh=u.load_asset(dest+'/'+name);assert mesh
 mesh.set_material(0,u.load_asset(row['materials'][0]))
 mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 assert u.EditorAssetLibrary.save_loaded_asset(mesh)
 a.modify();c.modify();c.set_static_mesh(mesh);c.set_material(0,u.load_asset(row['materials'][0]))
 changes.append(dict(actor=row['name'],old=row['mesh'],new=mesh.get_path_name()))
assert snapshot()==before,'Actor transforms changed'
assert len(changes)==3
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'Saved/KitchenMesh/install_report.json').write_text(json.dumps(dict(backup=str(backup),changes=changes,actors_preserved=len(before),countertop_unchanged=True,transforms_unchanged=True),indent=2))
u.log('GLIST_KITCHEN_FRAME_TRIMMED')

