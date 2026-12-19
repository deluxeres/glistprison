"""Copy the existing movement arena for water integration checks; never touches PrisonLayout."""
import unreal as u
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Tests/LocomotionV3Validation')
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
water = ed.spawn_actor_from_class(u.GlistLaundryWater, u.Vector(0,0,0))
water.set_editor_property('half_extent',u.Vector2D(4500,4500))
floor_mat = u.load_asset('/Game/Prison/Materials/M_010_PolishedConcrete_v1')
for a in ed.get_all_level_actors():
    if a.get_actor_label() == 'Validation floor':
        a.static_mesh_component.set_material(0,floor_mat)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Tests/LaundryWaterValidation')
u.log('LAUNDRY_WATER_VALIDATION_READY')
