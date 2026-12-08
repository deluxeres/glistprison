"""Run in an isolated Unreal commandlet; generated assets only, no world edits."""
import json
from pathlib import Path
import unreal as u
ROOT=Path(__file__).resolve().parents[1]
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
u.SystemLibrary.execute_console_command(world,'Module Load GlistPrison')
u.SystemLibrary.execute_console_command(world,'Module Load GlistPrisonEditor')
assert hasattr(u,'GlistLocomotionBuilder'), 'Native module is unavailable; see Windows application-control policy and Saved logs.'
report=json.loads((ROOT/'Saved/inmate_v2_import.json').read_text())
mesh=u.load_asset(report['meshes'][0]['path'])
clips={}
for entry in report['animations']:
    obj=u.load_asset(entry['path'])
    name=obj.get_name().removeprefix('Inmate_AllMotions')
    clips[name]=obj
result=u.GlistLocomotionBuilder.build_inmate_locomotion(mesh,clips,'/Game/Prison/Characters/InmateV2/Generated')
u.log('GLIST_LOCOMOTION_BUILD '+result)
assert result.startswith('SUCCESS'),result
assets=list(u.EditorAssetLibrary.list_assets('/Game/Prison/Characters/InmateV2/Generated'))
(ROOT/'Saved/locomotion_v2_assets.json').write_text(json.dumps({'result':result,'assets':assets},indent=2))
