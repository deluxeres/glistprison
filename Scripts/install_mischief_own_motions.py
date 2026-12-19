"""Update only the second character's existing graph and two blend spaces."""
import hashlib
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
base = '/Game/Prison/Characters/Mischief'
dest = base + '/OwnMotions/Prepared'
assert not u.EditorAssetLibrary.does_directory_exist(dest), 'Already installed; preserve edits'
protected = list((root / 'Content/Maps').rglob('*.umap'))
protected += list((root / 'Content/Prison/Characters/InmateV2').rglob('*.uasset'))
protected += list((root / 'Content/Prison/Characters/InmateV3').rglob('*.uasset'))
protected += list((root / 'Content/Prison/Characters/Mischief/LocomotionV2/Animations').rglob('*.uasset'))
hashes = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
clips = {}
for path in u.EditorAssetLibrary.list_assets(base + '/OwnMotions/Source'):
    obj = u.load_asset(path)
    clips[obj.get_name().removeprefix('Mischief_OwnMotions')] = obj
assert len(clips) == 4
for name, axis, sign in [('CrouchForward', 0, 1), ('CrouchLeft', 1, -1), ('CrouchRight', 1, 1)]:
    clip = clips[name]
    first = u.AnimationLibrary.get_bone_pose_for_time(clip, 'mixamorig_Hips', 0., False).translation
    last = u.AnimationLibrary.get_bone_pose_for_time(clip, 'mixamorig_Hips', clip.sequence_length, False).translation
    # The current mesh uses the same -90 degree yaw as the original inmate.
    delta = u.MathLibrary.transform_direction(u.Transform(rotation=u.Rotator(yaw=-90)), last - first)
    u.log('MISCHIEF_DIRECTION ' + name + ' ' + str(delta))
    assert delta.to_tuple()[axis] * sign > 20., (name, delta)
result = u.GlistLocomotionBuilder.update_mischief_own_motions(base + '/LocomotionV2/ABP_Inmate_Advanced', clips, dest)
u.log('MISCHIEF_UPDATE ' + result)
assert result.startswith('SUCCESS'), result
interrupts = u.GlistLocomotionBuilder.allow_crouch_transition_jumps(base + '/LocomotionV2/ABP_Inmate_Advanced')
assert interrupts.startswith('SUCCESS'), interrupts
for path, digest in hashes.items():
    assert hashlib.sha256((root / path).read_bytes()).hexdigest() == digest, path
report = dict(protected_sha256=hashes, source_clips={k: v.get_path_name() for k, v in clips.items()},
              backup=(root / 'Saved/MischiefOwnMotions/backup_path.txt').read_text().strip(), result=result)
(root / 'SourceAssets/Characters/Mischief/OwnMotions/installed.json').write_text(json.dumps(report, indent=2))
u.log('MISCHIEF_UPDATE_SAVED maps_first_character_and_existing_motion_clips_preserved=true')
