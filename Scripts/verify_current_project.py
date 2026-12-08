"""Read-only validation of the single canonical gameplay map."""
import json
from pathlib import Path
import unreal as u

assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
root=Path(__file__).resolve().parents[1]
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
assert world
actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
assert len(actors)==2092, len(actors)
mode=world.get_world_settings().get_editor_property('default_game_mode')
assert mode
cdo=u.get_default_object(mode)
pawn=cdo.get_editor_property('default_pawn_class')
assert pawn.get_name()=='BP_Inmate_Advanced_C'
character=u.get_default_object(pawn)
anim=character.mesh.get_editor_property('anim_class')
assert anim.get_name()=='ABP_Inmate_Advanced_C'
assert cdo.get_editor_property('hud_class').get_name()=='GlistControlsHUD'
assert not (root/'Content/Maps/PrisonLayout_WallPreview_Worn.umap').exists()
report={'map':world.get_path_name(),'actors':len(actors),'pawn':pawn.get_path_name(),'animation_blueprint':anim.get_path_name(),'hud':str(cdo.get_editor_property('hud_class')),'old_preview_map_removed':True}
(root/'Saved/current_project_verified.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_CURRENT_PROJECT_VERIFIED '+json.dumps(report,ensure_ascii=False))
