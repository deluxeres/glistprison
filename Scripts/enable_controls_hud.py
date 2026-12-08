"""Assign only HUD classes; preserve the GameMode graph, Pawn and map content."""
import json
import shutil
from pathlib import Path
import unreal as u

assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
root=Path(__file__).resolve().parents[1]
backup=root/'Saved/Backups/controls_hud'
backup.mkdir(parents=True,exist_ok=True)
report=[]
for path in ['/Game/Prison/Characters/Inmate/BP_GlistGameMode',
             '/Game/Prison/Characters/InmateV2/Generated/BP_GlistGameMode_Advanced']:
    bp=u.load_asset(path)
    assert bp,path
    disk=root/'Content'/Path(path.removeprefix('/Game/')+'.uasset')
    target=backup/disk.name
    if not target.exists(): shutil.copy2(disk,target)
    cdo=u.get_default_object(bp.generated_class())
    pawn=cdo.get_editor_property('default_pawn_class')
    cdo.modify()
    cdo.set_editor_property('hud_class',u.GlistControlsHUD)
    assert u.EditorAssetLibrary.save_loaded_asset(bp)
    assert pawn==cdo.get_editor_property('default_pawn_class')
    report.append({'game_mode':path,'hud':str(cdo.get_editor_property('hud_class')),'pawn_unchanged':True})
(root/'Saved/controls_hud_activation.json').write_text(json.dumps(report,indent=2))
u.log('GLIST_CONTROLS_HUD_ENABLED '+json.dumps(report))
