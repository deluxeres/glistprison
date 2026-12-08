"""Change only the existing GameMode asset; never load/save the owner's map."""
import json
import shutil
from pathlib import Path
import unreal as u

assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
root=Path(__file__).resolve().parents[1]
report=json.loads((root/'Saved/locomotion_v2_assets.json').read_text())
assert report['result'].startswith('SUCCESS')
asset='/Game/Prison/Characters/Inmate/BP_GlistGameMode'
disk=root/'Content/Prison/Characters/Inmate/BP_GlistGameMode.uasset'
backup=root/'Saved/Backups/locomotion_v2/BP_GlistGameMode_before_v2.uasset'
backup.parent.mkdir(parents=True,exist_ok=True)
if not backup.exists():
    shutil.copy2(disk,backup)
mode=u.load_asset(asset)
assert mode
pawn=u.load_class(None,'/Game/Prison/Characters/InmateV2/Generated/BP_Inmate_Advanced.BP_Inmate_Advanced_C')
assert pawn
before=str(u.get_default_object(mode.generated_class()).get_editor_property('default_pawn_class'))
# Keep the existing Blueprint, its graph and its other class defaults.
u.BlueprintEditorLibrary.reparent_blueprint(mode,u.GlistCoopGameMode)
u.BlueprintEditorLibrary.compile_blueprint(mode)
assert 'ERROR' not in str(mode.get_editor_property('status')).upper()
cdo=u.get_default_object(mode.generated_class())
cdo.modify()
cdo.set_editor_property('default_pawn_class',pawn)
assert u.EditorAssetLibrary.save_loaded_asset(mode)
(root/'Saved/locomotion_v2_activation.json').write_text(json.dumps({'game_mode':asset,'previous_pawn':before,'pawn':str(pawn),'map_edited':False},indent=2))
u.log('GLIST_LOCOMOTION_ACTIVATED '+str(pawn))
