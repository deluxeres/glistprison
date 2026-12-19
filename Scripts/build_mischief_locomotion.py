"""Build the same native movement graph for skin 2, using its own forward walk."""
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
A = u.EditorAssetLibrary
mesh = u.load_asset('/Game/Prison/Characters/Mischief/Source/Mischief_Walks/SkeletalMeshes/Mischief_Walks')
base = '/Game/Prison/Characters/Mischief'
dest = base + '/Locomotion'
clips = {}
crouch = {}
for path in A.list_assets(base + '/Retargeted'):
    obj = u.load_asset(path)
    if not isinstance(obj, u.AnimSequence):
        continue
    name = obj.get_name()
    if name.startswith('Inmate_SelectedMotions'):
        clips[name.removeprefix('Inmate_SelectedMotions')] = obj
    elif name.startswith('Inmate_CrouchMotions'):
        crouch[name.removeprefix('Inmate_CrouchMotions')] = obj
walk = u.load_asset(base + '/Source/Mischief_Walks/SkeletalMeshes/Mischief_WalksWalking_Woman')
assert mesh and walk and len(clips) == 7 and len(crouch) == 5
clips['Walking'] = walk
assert not A.does_asset_exist(dest + '/ABP_Inmate_Advanced'), 'Locomotion already built; retain existing assets.'
result = u.GlistLocomotionBuilder.build_inmate_locomotion(mesh, clips, dest, False)
assert result.startswith('SUCCESS'), result
result = u.GlistLocomotionBuilder.add_inmate_crouch(dest + '/ABP_Inmate_Advanced', crouch, dest + '/Crouch', 45.)
assert result.startswith('SUCCESS'), result
report = {'mesh': mesh.get_path_name(), 'anim_class': dest + '/ABP_Inmate_Advanced.ABP_Inmate_Advanced_C',
          'forward_walk': walk.get_path_name(), 'main_character_motions': {k: v.get_path_name() for k, v in clips.items() if k != 'Walking'},
          'crouch_motions': {k: v.get_path_name() for k, v in crouch.items()}}
(root / 'SourceAssets/Characters/Mischief/locomotion.json').write_text(json.dumps(report, indent=2))
u.log('MISCHIEF_LOCOMOTION_READY ' + json.dumps(report))
