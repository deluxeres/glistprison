"""Activate the new game mode in the live editor without reloading the level."""
import json
from pathlib import Path
import unreal as u

root=Path(__file__).resolve().parents[1]
registry=u.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(['/Game/Prison/Characters/Inmate'],True)
path='/Game/Prison/Characters/Inmate/BP_GlistGameMode.BP_GlistGameMode_C'
gm=u.load_class(None,path)
assert gm,path

world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), 'Stop Play first'
settings=world.get_world_settings()
dirty=bool(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())
if settings.get_editor_property('default_game_mode') != gm:
    settings.modify()
    settings.set_editor_property('default_game_mode',gm)
    if not dirty:
        u.EditorLoadingAndSavingUtils.save_current_level()
cls=u.load_class(None,'/Game/Prison/Characters/Inmate/BP_InmateCharacter.BP_InmateCharacter_C')
cdo=u.get_default_object(cls)
assert cdo.mesh.get_skeletal_mesh_asset()
report={'map':world.get_name(),'game_mode':str(settings.get_editor_property('default_game_mode')),'global_mode':path,'mesh':str(cdo.mesh.get_skeletal_mesh_asset()),'mesh_position':str(cdo.mesh.get_editor_property('relative_location')),'mesh_rotation':str(cdo.mesh.get_editor_property('relative_rotation')),'walk_speed':cdo.character_movement.max_walk_speed,'components':[(c.get_name(),str(c.get_editor_property('relative_location')),str(c.get_editor_property('auto_activate'))) for c in cdo.get_components_by_class(u.CameraComponent)]}
(root/'Saved/inmate_activation.json').write_text(json.dumps(report,indent=2))
u.log('INMATE_ACTIVATED '+json.dumps(report))
