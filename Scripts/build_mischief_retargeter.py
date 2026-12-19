"""Author separate IK rigs and a main-character-to-Mischief retargeter."""
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
A = u.EditorAssetLibrary
T = u.AssetToolsHelpers.get_asset_tools()
folder = '/Game/Prison/Characters/Mischief/Retarget'
source = u.load_asset('/Game/Prison/Characters/InmateV2/Source/Inmate_AllMotions/SkeletalMeshes/Inmate_AllMotions')
target = u.load_asset('/Game/Prison/Characters/Mischief/Source/Mischief_Walks/SkeletalMeshes/Mischief_Walks')
assert source and target
rigs = []
report = {}
for name, mesh in [('IK_InmateSource', source), ('IK_MischiefTarget', target)]:
    path = folder + '/' + name
    rig = u.load_asset(path) if A.does_asset_exist(path) else T.create_asset(name, folder, u.IKRigDefinition, u.IKRigDefinitionFactory())
    controller = u.IKRigController.get_controller(rig)
    assert controller.set_skeletal_mesh(mesh)
    if not controller.get_retarget_chains():
        chains = [('Spine', 'Spine', 'Spine2'), ('Neck', 'Neck', 'Neck'), ('Head', 'Head', 'Head')]
        for side in ('Left', 'Right'):
            chains += [(side + 'Shoulder', side + 'Shoulder', side + 'Shoulder'),
                       (side + 'Arm', side + 'Arm', side + 'Hand'),
                       (side + 'Leg', side + 'UpLeg', side + 'Foot'),
                       (side + 'Toe', side + 'ToeBase', side + 'ToeBase')]
            fingers = ('Thumb', 'Middle') if mesh == source else ('Thumb', 'Middle', 'Index', 'Ring', 'Pinky')
            chains += [(side + finger, side + 'Hand' + finger + '1', side + 'Hand' + finger + '3') for finger in fingers]
        for chain, start, end in chains:
            controller.add_retarget_chain(chain, 'mixamorig_' + start, 'mixamorig_' + end, 'None')
    assert controller.set_retarget_root('mixamorig_Hips')
    report[name] = [{'name': str(c.chain_name), 'start': str(controller.get_retarget_chain_start_bone(c.chain_name)),
                     'end': str(controller.get_retarget_chain_end_bone(c.chain_name))} for c in controller.get_retarget_chains()]
    assert A.save_loaded_asset(rig)
    rigs.append(rig)
path = folder + '/RTG_InmateToMischief'
retargeter = u.load_asset(path) if A.does_asset_exist(path) else T.create_asset('RTG_InmateToMischief', folder, u.IKRetargeter, u.IKRetargetFactory())
controller = u.IKRetargeterController.get_controller(retargeter)
controller.set_ik_rig(u.RetargetSourceOrTarget.SOURCE, rigs[0])
controller.set_ik_rig(u.RetargetSourceOrTarget.TARGET, rigs[1])
controller.set_preview_mesh(u.RetargetSourceOrTarget.SOURCE, source)
controller.set_preview_mesh(u.RetargetSourceOrTarget.TARGET, target)
controller.add_default_ops()
controller.assign_ik_rig_to_all_ops(u.RetargetSourceOrTarget.SOURCE, rigs[0])
controller.assign_ik_rig_to_all_ops(u.RetargetSourceOrTarget.TARGET, rigs[1])
controller.auto_map_chains(u.AutoMapChainType.EXACT, True)
for side in ('Left', 'Right'):
    for finger in ('Index', 'Ring', 'Pinky'):
        assert controller.set_source_chain(side + 'Middle', side + finger)
controller.auto_align_all_bones(u.RetargetSourceOrTarget.TARGET)
assert A.save_loaded_asset(retargeter)
(root / 'Saved/mischief_retarget_chains.json').write_text(json.dumps(report, indent=2))
u.log('MISCHIEF_RETARGETER_READY ' + json.dumps(report))
