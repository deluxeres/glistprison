import unreal as u
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
path='/Game/Tests/OrbitCameraValidation'
if u.EditorAssetLibrary.does_asset_exist(path):
    assert u.EditorLoadingAndSavingUtils.load_map(path)
    for a in ed.get_all_level_actors():
        if isinstance(a,(u.StaticMeshActor,u.PlayerStart,u.GlistOrbitCameraTestProbe)):ed.destroy_actor(a)
else:assert level.new_level(path)
floor=ed.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-10))
c=floor.get_component_by_class(u.StaticMeshComponent);c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));c.set_collision_profile_name('BlockAll')
floor.set_actor_scale3d(u.Vector(200,200,.2))
ed.spawn_actor_from_class(u.PlayerStart,u.Vector(0,0,96))
ed.spawn_actor_from_class(u.GlistOrbitCameraTestProbe,u.Vector(0,0,300))
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
world.get_world_settings().set_editor_property('default_game_mode',u.load_class(None,'/Game/Prison/Characters/Inmate/BP_GlistGameMode.BP_GlistGameMode_C'))
assert level.save_current_level()
u.log('GLIST_ORBIT_VALIDATION_READY')
