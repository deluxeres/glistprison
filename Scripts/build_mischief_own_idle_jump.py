"""Build skin 2's updated graph with her own idle and jump, retaining her walk and main-character other motions."""
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
A = u.EditorAssetLibrary
base = '/Game/Prison/Characters/Mischief'
dest = base + '/LocomotionV2'
previous = json.loads((root / 'SourceAssets/Characters/Mischief/locomotion.json').read_text())
mesh = u.load_asset(previous['mesh'])
clips = {key: u.load_asset(path) for key, path in previous['main_character_motions'].items()}
clips['Walking'] = u.load_asset(previous['forward_walk'])
idle = u.load_asset(base + '/OwnIdleJump/Mischief_OwnIdleJumpIdle_12')
jump = u.load_asset(base + '/OwnIdleJump/Mischief_OwnIdleJumpRegular_Jump')
assert mesh and idle and jump
clips.update(Idle_11=idle, Regular_Jump=jump, Back_Jump=jump)
crouch = {key: u.load_asset(path) for key, path in previous['crouch_motions'].items()}
assert not A.does_asset_exist(dest + '/ABP_Inmate_Advanced'), 'Updated graph already exists; preserve manual edits.'
result = u.GlistLocomotionBuilder.build_inmate_locomotion(mesh, clips, dest, False)
assert result.startswith('SUCCESS'), result
result = u.GlistLocomotionBuilder.add_inmate_crouch(dest + '/ABP_Inmate_Advanced', crouch, dest + '/Crouch', 45.)
assert result.startswith('SUCCESS'), result
report = {'mesh': mesh.get_path_name(), 'anim_class': dest + '/ABP_Inmate_Advanced.ABP_Inmate_Advanced_C',
          'own_idle': idle.get_path_name(), 'own_jump': jump.get_path_name(), 'own_walk': previous['forward_walk'],
          'clips': {key: value.get_path_name() for key, value in clips.items()}, 'crouch_motions': previous['crouch_motions']}
(root / 'SourceAssets/Characters/Mischief/locomotion_own_idle_jump.json').write_text(json.dumps(report, indent=2))
u.log('MISCHIEF_OWN_LOCOMOTION_READY ' + json.dumps(report))
