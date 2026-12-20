"""Add and select one editable puddle; never fill the room or reload/save the open map."""
import unreal as u

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.'), 'Open PrisonLayout first.'
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), 'Stop Play first.'
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
bp = u.load_asset('/Game/Prison/Water/Puddles/BP_Puddle')
assert bp, 'Install BP_Puddle first.'
with u.ScopedEditorTransaction('Add one editable puddle'):
    water = ed.spawn_actor_from_class(bp.generated_class(), u.Vector(-734,1450,0))
    water.set_actor_label('Puddle | New')
    water.set_folder_path('Prison/Laundry/Puddles')
    ed.set_selected_level_actors([water])
u.log('EDITABLE_PUDDLE_ADDED: move, rotate or scale the selected puddle; save the scene normally.')
