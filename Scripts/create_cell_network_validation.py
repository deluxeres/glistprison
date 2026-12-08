"""Separate network test map; never saves the source gameplay map."""
import unreal as u
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
assert world
editor=u.get_editor_subsystem(u.EditorActorSubsystem)
control=next(a for a in editor.get_all_level_actors() if isinstance(a,u.GlistCellDoorControl))
for a in editor.get_all_level_actors():
    if isinstance(a,u.PlayerStart): editor.destroy_actor(a)
panel=control.get_editor_property('panel')
p=panel.get_actor_location()
for dx in [-42,42]:
    editor.spawn_actor_from_class(u.PlayerStart,u.Vector(p.x+dx,p.y+137,94),u.Rotator(yaw=-90))
editor.spawn_actor_from_class(u.GlistCellDoorTestProbe,u.Vector(0,0,20))
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Tests/CellDoorNetworkValidation')
u.log('GLIST_CELL_NETWORK_MAP_CREATED')
