"""Read-only validation against this installation's saved-map baseline."""
import hashlib
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
report = json.loads((root / 'Saved/CrouchRepair/installed.json').read_text())
for path, digest in report['protected_sha256'].items():
    assert hashlib.sha256((root / path).read_bytes()).hexdigest() == digest, path

bp = u.load_asset('/Game/Prison/Characters/InmateV2/Generated/BP_Inmate_Advanced')
cdo = u.get_default_object(bp.generated_class())
mesh = cdo.get_editor_property('mesh')
assert mesh.get_editor_property('global_anim_rate_scale') == 1.0
for name, value in report['music'].items():
    actual = cdo.get_editor_property(name)
    actual = actual.get_path_name() if isinstance(actual, u.Object) else str(actual)
    assert actual == value, name
move = cdo.get_editor_property('character_movement')
for name, value in [('walk_speed', 120.), ('sprint_speed', 280.),
                    ('max_walk_speed_crouched', 45.), ('crouched_half_height', 70.)]:
    assert move.get_editor_property(name) == value, name
assert move.get_editor_property('nav_agent_props').get_editor_property('can_crouch')

for path in ['/Game/Prison/Characters/InmateV3/Locomotion/BS_Inmate_Directional2D',
             '/Game/Prison/Characters/InmateCrouch/Generated/BS_CrouchDirectional']:
    blend = u.load_asset(path)
    assert blend, path
    samples = blend.get_editor_property('sample_data')
    for sample in samples:
        assert sample.get_editor_property('rate_scale') == 1.0, path
        clip = sample.get_editor_property('animation')
        assert clip.get_editor_property('rate_scale') == 1.0, clip.get_name()
    u.log('CROUCH_VALIDATION rates=1 sample_count=' + str(len(samples)) + ' ' + path)
u.log('CROUCH_VALIDATION PASS maps_jump_clips_music_preserved rates_original movement_and_capsule_configured')
