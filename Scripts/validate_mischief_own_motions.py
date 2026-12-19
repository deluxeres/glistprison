"""Read-only checks for clip routing, authored stance transitions and protected assets."""
import hashlib
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
report = json.loads((root / 'SourceAssets/Characters/Mischief/OwnMotions/installed.json').read_text())
for path, digest in report['protected_sha256'].items():
    assert hashlib.sha256((root / path).read_bytes()).hexdigest() == digest, path
base = '/Game/Prison/Characters/Mischief'
dest = base + '/OwnMotions/Prepared'
gait = u.load_asset(base + '/LocomotionV2/BS_Inmate_Directional2D')
crouch = u.load_asset(base + '/LocomotionV2/Crouch/BS_CrouchDirectional')
run_count = 0
for sample in gait.get_editor_property('sample_data'):
    anim = sample.get_editor_property('animation')
    if 'Running' in anim.get_name():
        assert anim.get_path_name().startswith(dest + '/A_Running.')
        assert sample.get_editor_property('rate_scale') == 1.
        run_count += 1
assert run_count == 5
for sample in crouch.get_editor_property('sample_data'):
    v = sample.get_editor_property('sample_value')
    name = 'A_CrouchIdleAuthored' if v.length() < 1 else 'A_CrouchForward' if v.x > 1 else 'A_CrouchLeft' if v.y < -1 else 'A_CrouchRight' if v.y > 1 else None
    if name:
        assert sample.get_editor_property('animation').get_path_name().startswith(dest + '/' + name + '.')
    assert sample.get_editor_property('rate_scale') == 1.

def bone_cs(anim, bone, time):
    # These are the existing Mixamo skeleton's direct leg/root chains.
    chains = {'mixamorig_LeftFoot': ['mixamorig_LeftFoot', 'mixamorig_LeftLeg', 'mixamorig_LeftUpLeg', 'mixamorig_Hips'],
              'mixamorig_RightFoot': ['mixamorig_RightFoot', 'mixamorig_RightLeg', 'mixamorig_RightUpLeg', 'mixamorig_Hips'],
              'mixamorig_Hips': ['mixamorig_Hips']}
    pose = u.Transform()
    for name in chains[bone]:
        local = u.AnimationLibrary.get_bone_pose_for_time(anim, name, time, False)
        pose = u.MathLibrary.compose_transforms(pose, local)
    return pose.translation

standing = u.load_asset(base + '/LocomotionV2/Animations/A_Idle_11')
idle = u.load_asset(dest + '/A_CrouchIdleAuthored')
max_error = 0.
for name, reverse in [('A_CrouchEnterAuthored', False), ('A_CrouchExitAuthored', True)]:
    anim = u.load_asset(dest + '/' + name)
    assert abs(anim.sequence_length - .4) < .001
    assert anim.get_editor_property('rate_scale') == 1.
    heights = []
    for frame in range(13):
        time = frame / 30.
        alpha = frame / 12.
        alpha = alpha * alpha * (3 - 2 * alpha)
        if reverse:
            alpha = 1 - alpha
        for foot in ['mixamorig_LeftFoot', 'mixamorig_RightFoot']:
            expected = u.MathLibrary.v_lerp(bone_cs(standing, foot, 0), bone_cs(idle, foot, 0), alpha)
            actual = bone_cs(anim, foot, time)
            error = (expected - actual).length()
            max_error = max(max_error, error)
            assert error < .5, (name, frame, foot, error)
        heights.append(bone_cs(anim, 'mixamorig_Hips', time).z)
    assert max(abs(b - a) for a, b in zip(heights, heights[1:])) < 10.
    assert (heights[-1] - heights[0]) * (1 if reverse else -1) > 15.
    u.log('MISCHIEF_TRANSITION_VALIDATED ' + name + ' hip_heights=' + str(heights))
u.log('MISCHIEF_OWN_VALIDATION PASS run_samples=5 own_crouch_routes=true planted_feet_max_error_cm=' + str(max_error) + ' protected_assets_unchanged=true')
