"""Optional editor preview: run after restarting Unreal; does not reload or save the owner's open map."""
import unreal as u

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.'), 'Open PrisonLayout first.'
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), 'Stop Play first.'
assert hasattr(u, 'GlistLaundryWater'), 'Restart Unreal to load the new water class.'
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
existing = u.GameplayStatics.get_all_actors_of_class(world, u.GlistLaundryWater)
assert len(existing) <= 1, 'Multiple wet-floor actors: check manually before adding another.'
if not existing:
    # Only add one undoable actor; keep the loaded map and all unsaved owner edits in place.
    with u.ScopedEditorTransaction('Thin puddles in laundry'):
        water = ed.spawn_actor_from_class(u.GlistLaundryWater, u.Vector(-734,1450,0))
        water.set_actor_label('Laundry | Thin water, ripples and small splashes')
        water.set_folder_path('Prison/Laundry/Water')
u.log('LAUNDRY_WATER_READY: water is present; automatic editor preview and gameplay need no manual map changes.')
