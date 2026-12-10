"""Install native hinged room doors while preserving all existing interior objects."""
import unreal as u,json,shutil,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/'SourceAssets/RoomDoor';DEST='/Game/Prison/Props/RoomDoor'
A=u.EditorAssetLibrary;TOOLS=u.AssetToolsHelpers.get_asset_tools()
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
backup=ROOT/'Saved/Backups'/('animated_room_doors_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True);shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
def snapshot():
    result={}
    for a in ed.get_all_level_actors():
        p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
        result[a.get_name()]=dict(transform=[round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],meshes=[c.static_mesh.get_path_name() if c.static_mesh else None for c in a.get_components_by_class(u.StaticMeshComponent)])
    return result
before=snapshot()
mat=u.load_asset(DEST+'/M_RoomDoor_OriginalPBR');assert mat
meshes={}
for name in ['SM_RoomDoor_Leaf_DoubleSided','SM_RoomDoor_Frame_DoubleSided']:
    path=DEST+'/'+name
    if not A.does_asset_exist(path):
        task=u.AssetImportTask();task.filename=str(SRC/(name+'.obj'));task.destination_path=DEST;task.destination_name=name;task.automated=True;task.save=True
        o=u.FbxImportUI();o.import_mesh=True;o.import_materials=False;o.import_textures=False;o.automated_import_should_detect_type=False;o.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        o.static_mesh_import_data.set_editor_property('convert_scene',False);o.static_mesh_import_data.set_editor_property('convert_scene_unit',False);o.static_mesh_import_data.set_editor_property('combine_meshes',True)
        o.static_mesh_import_data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        task.options=o;task.factory=u.FbxFactory();TOOLS.import_asset_tasks([task])
    mesh=u.load_asset(path);assert mesh
    mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    mesh.set_material(0,mat);assert A.save_loaded_asset(mesh);meshes[name]=mesh
sources=[]
for a in ed.get_all_level_actors():
    p,e=a.get_actor_bounds(False)
    if a.get_actor_label().startswith(('Guard Door Leaf','Washroom Solid Steel Leaf')) and e.z>110:sources.append(a)
assert len(sources)==6
doors=[]
for old in sources:
    label='Room Door | '+old.get_actor_label()
    existing=[a for a in ed.get_all_level_actors() if isinstance(a,u.GlistRoomDoor) and a.get_actor_label()==label]
    door=existing[0] if existing else ed.spawn_actor_from_class(u.GlistRoomDoor,old.get_actor_location(),old.get_actor_rotation())
    door.set_actor_scale3d(old.get_actor_scale3d());door.set_actor_label(label);door.set_folder_path('Gameplay/RoomDoors')
    door.get_editor_property('hinge').set_relative_location(u.Vector(0,43.5,0),False,False)
    door.get_editor_property('frame').set_static_mesh(meshes['SM_RoomDoor_Frame_DoubleSided'])
    door.get_editor_property('frame').set_material(0,mat)
    door.get_editor_property('leaf').set_static_mesh(meshes['SM_RoomDoor_Leaf_DoubleSided'])
    door.get_editor_property('leaf').set_material(0,mat)
    if old.get_actor_label().startswith('Guard'):door.tags=[u.Name('RoomDoor.Guard')]
    for c in old.get_components_by_class(u.StaticMeshComponent):
        c.modify();c.set_visibility(False);c.set_hidden_in_game(True);c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    doors.append(dict(name=door.get_name(),source=old.get_name(),label=label))
after=snapshot()
assert all(after[name]==state for name,state in before.items()),'Existing transforms or meshes changed'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(ROOT/'Saved/animated_room_doors_install_report.json').write_text(json.dumps(dict(backup=str(backup),doors=doors,existing_objects_preserved=len(before)),ensure_ascii=False,indent=2),encoding='utf-8')
# Separate validation level: a real player, one door and a floor, no owner interior edits.
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
testpath='/Game/Tests/RoomDoorAnimationValidationV2'
if A.does_asset_exist(testpath):
    assert u.EditorLoadingAndSavingUtils.load_map(testpath)
    for actor in ed.get_all_level_actors():
        if isinstance(actor,(u.StaticMeshActor,u.GlistRoomDoor,u.PlayerStart,u.GlistRoomDoorTestProbe)):ed.destroy_actor(actor)
else:assert level.new_level(testpath)
floor=ed.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-10))
c=floor.get_component_by_class(u.StaticMeshComponent);c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));c.set_collision_profile_name('BlockAll');floor.set_actor_scale3d(u.Vector(12,12,.2))
testdoor=ed.spawn_actor_from_class(u.GlistRoomDoor,u.Vector(0,0,117.5))
testdoor.set_actor_scale3d(u.Vector(.8,1.052,1.234))
testdoor.get_editor_property('frame').set_static_mesh(meshes['SM_RoomDoor_Frame_DoubleSided'])
testdoor.get_editor_property('leaf').set_static_mesh(meshes['SM_RoomDoor_Leaf_DoubleSided'])
for y in [-35,35]:ed.spawn_actor_from_class(u.PlayerStart,u.Vector(-150,y,96))
ed.spawn_actor_from_class(u.GlistRoomDoorTestProbe,u.Vector(0,0,300))
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
world.get_world_settings().set_editor_property('default_game_mode',u.load_class(None,'/Game/Prison/Characters/Inmate/BP_GlistGameMode.BP_GlistGameMode_C'))
assert level.save_current_level()
u.log('GLIST_ANIMATED_ROOM_DOORS_INSTALLED')
