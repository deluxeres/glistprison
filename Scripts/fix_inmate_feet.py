"""Upgrade only the character animation graph. Never loads or saves a map."""
from pathlib import Path
import shutil
import unreal as u

assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
root=Path(__file__).resolve().parents[1]
path='/Game/Prison/Characters/InmateV2/Generated/ABP_Inmate_Advanced'
source=root/'Content/Prison/Characters/InmateV2/Generated/ABP_Inmate_Advanced.uasset'
backup=root/'Saved/Backups/feet_fix/ABP_Inmate_Advanced_before_feet_fix.uasset'
backup.parent.mkdir(parents=True,exist_ok=True)
if not backup.exists(): shutil.copy2(source,backup)
result=u.GlistLocomotionBuilder.upgrade_foot_placement(path)
u.log('GLIST_FEET_UPGRADE '+result)
assert result.startswith('SUCCESS'),result
