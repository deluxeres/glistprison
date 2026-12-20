"""Update the active movement assets for both playable variants without loading the map."""
import hashlib
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
base = '/Game/Prison/Characters/'
variants = [
    ('InmateV3/Locomotion', 'InmateCrouch/Generated'),
    ('Mischief/LocomotionV2', 'Mischief/LocomotionV2/Crouch'),
]
protected = list((root / 'Content/Maps').glob('*.umap'))
for graph, _ in variants:
    protected.extend(path for path in (root / 'Content/Prison/Characters' / graph / 'Animations').glob('*.uasset')
                     if path.stem != 'A_Walk_Backward')
before = {p: hashlib.sha256(p.read_bytes()).digest() for p in protected}

pawn = u.load_asset(base + 'InmateV2/Generated/BP_Inmate_Advanced')
move = u.get_default_object(pawn.generated_class()).get_editor_property('character_movement')
walk, run, crouch = (
    move.get_editor_property('walk_speed') * 1.15 * 1.15,
    move.get_editor_property('sprint_speed') * 1.20 * 1.15,
    move.get_editor_property('max_walk_speed_crouched') * 1.15,
)

def signature(path):
    return sorted((s.get_editor_property('animation').get_path_name(), s.get_editor_property('rate_scale'))
                  for s in u.load_asset(path).get_editor_property('sample_data'))

for graph, crouch_folder in variants:
    blueprint = base + graph + '/ABP_Inmate_Advanced'
    gait = base + graph + '/BS_Inmate_Directional2D'
    crouch_space = base + crouch_folder + '/BS_CrouchDirectional'
    clips = (signature(gait), signature(crouch_space))
    report = u.GlistLocomotionBuilder.update_landing_recovery(blueprint, gait, crouch_space, walk, run, crouch)
    assert report.startswith('SUCCESS'), report
    assert clips == (signature(gait), signature(crouch_space)), 'A clip or playback rate changed'
    for path, speed in [(gait, run), (crouch_space, crouch)]:
        blend = u.load_asset(path)
        for sample in blend.get_editor_property('sample_data'):
            position = sample.get_editor_property('sample_value')
            assert max(abs(position.x), abs(position.y)) < speed + .0001, (path, position)
    u.log(f'LANDING_RECOVERY_READY {graph} walk={walk:.2f} run={run:.2f} crouch={crouch:.2f}')

for path, digest in before.items():
    assert hashlib.sha256(path.read_bytes()).digest() == digest, path
