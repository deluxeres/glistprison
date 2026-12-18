"""Separate validation arena. Run only in a commandlet, never in the owner's editor."""
import unreal as u
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
context=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
u.SystemLibrary.execute_console_command(context,'Module Load GlistPrison')
assert hasattr(u,'GlistLocomotionTestProbe'), 'Native module is unavailable; validation cannot run.'
world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
editor=u.get_editor_subsystem(u.EditorActorSubsystem)
cube=u.load_asset('/Engine/BasicShapes/Cube.Cube')
def block(name,location,scale,rotation=None):
    a=editor.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*location),rotation or u.Rotator())
    a.set_actor_label(name)
    a.static_mesh_component.set_static_mesh(cube)
    a.static_mesh_component.set_collision_profile_name('BlockAll')
    a.set_actor_scale3d(u.Vector(*scale))
    return a
block('Validation floor',(0,0,-50),(200,140,1))
block('IK ramp 12 degrees',(2200,0,65),(6,5,.25),u.Rotator(pitch=-12,yaw=0,roll=0))
for i in range(5):
    a=editor.spawn_actor_from_class(u.PlayerStart,u.Vector(-2000,(i-2)*700,100),u.Rotator())
    a.set_actor_label('Network start '+str(i+1))
sun=editor.spawn_actor_from_class(u.DirectionalLight,u.Vector(0,0,500),u.Rotator(pitch=-45,yaw=-30,roll=0))
sun.light_component.set_editor_property('intensity',4.0)
sky=editor.spawn_actor_from_class(u.SkyLight,u.Vector(0,0,500))
sky.light_component.set_editor_property('intensity',1.0)
editor.spawn_actor_from_class(u.SkyAtmosphere,u.Vector())
editor.spawn_actor_from_class(u.GlistCrouchTestProbe,u.Vector(0,0,10))
block('Crouch clearance ceiling',(3000,0,170),(4,4,.2))
gm=u.load_class(None,'/Game/Prison/Characters/InmateV2/Generated/BP_GlistGameMode_Advanced.BP_GlistGameMode_Advanced_C')
assert gm
world.get_world_settings().set_editor_property('default_game_mode',gm)
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Tests/InmateCrouchValidation')
u.log('GLIST_VALIDATION_MAP_CREATED')
