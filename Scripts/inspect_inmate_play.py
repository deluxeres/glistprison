"""Read the running pawn and record movement samples for editor verification."""
import json,time
from pathlib import Path
import unreal as u

root=Path(__file__).resolve().parents[1]
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
assert world
pawn=u.GameplayStatics.get_player_pawn(world,0)
report={'class':pawn.get_class().get_path_name(),'location':str(pawn.get_actor_location()),'components':[]}
for c in pawn.get_components_by_class(u.SceneComponent):
    report['components'].append({'name':c.get_name(),'class':c.get_class().get_name(),'location':str(c.get_relative_location()) if hasattr(c,'get_relative_location') else str(c.get_editor_property('relative_location')),'active':c.is_active()})
if isinstance(pawn,u.Character):
    report.update(first_person=pawn.get_editor_property('FirstPerson'),anim=str(pawn.mesh.get_anim_instance()),bones=pawn.mesh.get_num_bones(),speed=pawn.character_movement.max_walk_speed)
bp=u.load_asset('/Game/Prison/Characters/Inmate/BP_InmateCharacter')
g=u.BlueprintGraphEditor.get_graph_editor_by_name(bp,'EventGraph')
report['keys']=[p.get_pin_value() for n in g.list_all_nodes() for p in n.list_input_pins() if str(p.get_pin_name())=='Key']
(root/'Saved/inmate_play_report.json').write_text(json.dumps(report,indent=2))
u.log('INMATE_PLAY_REPORT '+json.dumps(report))
