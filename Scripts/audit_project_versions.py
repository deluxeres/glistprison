"""Read saved map/GameMode versions in an isolated commandlet; never save a map."""
import json
from pathlib import Path
import unreal as u

assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
root=Path(__file__).resolve().parents[1]
report=[]
for path in ['/Game/Maps/PrisonLayout','/Game/Maps/PrisonLayout_WallPreview_Worn']:
    world=u.EditorLoadingAndSavingUtils.load_map(path)
    assert world,path
    actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    mode=world.get_world_settings().get_editor_property('default_game_mode')
    pawn=None
    mesh=None
    anim=None
    hud=None
    if mode:
        cdo=u.get_default_object(mode)
        pawn=cdo.get_editor_property('default_pawn_class')
        hud=cdo.get_editor_property('hud_class')
        character=u.get_default_object(pawn) if pawn else None
        if isinstance(character,u.Character):
            mesh=character.mesh.get_skeletal_mesh_asset()
            anim=character.mesh.get_editor_property('anim_class')
    report.append({'map':path,'actors':len(actors),'game_mode_override':str(mode),'pawn':str(pawn),'mesh':str(mesh),'animation_blueprint':str(anim),'hud':str(hud),
                   'prop_samples':[a.get_actor_label() for a in actors if any(t in a.get_actor_label().lower() for t in ['evidence','calendar','water_cooler','monitor','computer'])][:20]})
(root/'Saved/project_version_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_VERSION_AUDIT '+json.dumps(report,ensure_ascii=False))
