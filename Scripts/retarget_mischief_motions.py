"""Copy the main character's motions onto the new rig; keep her supplied walk separate."""
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
A = u.EditorAssetLibrary
source_mesh = u.load_asset('/Game/Prison/Characters/InmateV2/Source/Inmate_AllMotions/SkeletalMeshes/Inmate_AllMotions')
target_mesh = u.load_asset('/Game/Prison/Characters/Mischief/Source/Mischief_Walks/SkeletalMeshes/Mischief_Walks')
retargeter = u.load_asset('/Game/Prison/Characters/Mischief/Retarget/RTG_InmateToMischief')
paths = []
for folder in ('/Game/Prison/Characters/InmateV3/Source', '/Game/Prison/Characters/InmateCrouch/Source'):
    for path in A.list_assets(folder):
        obj = u.load_asset(path)
        if isinstance(obj, u.AnimSequence) and not obj.get_name().endswith('Walking'):
            paths.append(path)
assert len(paths) == 12, paths
assets = u.IKRetargetBatchOperation.duplicate_and_retarget(
    [A.find_asset_data(path) for path in paths], source_mesh, target_mesh, retargeter,
    target_path='/Game/Prison/Characters/Mischief/Retargeted', use_source_path=False,
    include_referenced_assets=False, overwrite_existing_files=True)
result = []
for data in assets:
    anim = data.get_asset()
    assert isinstance(anim, u.AnimSequence) and anim.get_editor_property('skeleton') == target_mesh.skeleton
    anim.set_editor_property('enable_root_motion', False)
    anim.set_editor_property('force_root_lock', False)
    assert A.save_loaded_asset(anim)
    result.append({'path': anim.get_path_name(), 'length': anim.sequence_length})
assert len(result) == 12, result
(root / 'Saved/mischief_retargeted.json').write_text(json.dumps(result, indent=2))
u.log('MISCHIEF_RETARGETED ' + json.dumps(result))
