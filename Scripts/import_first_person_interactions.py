"""Import the supplied loop and the extracted forearms using Unreal Interchange."""
import json
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = '/Game/Prison/Characters/FirstPersonInteractions'
SOURCE = ROOT/'SourceAssets/Characters/FirstPersonInteractions'
A = u.EditorAssetLibrary
manager = u.InterchangeManager.get_interchange_manager_scripted()
inmate = u.load_asset('/Game/Prison/Characters/InmateV2/Source/Inmate_AllMotions/SkeletalMeshes/Inmate_AllMotions')
mischief = u.load_asset('/Game/Prison/Characters/Mischief/Source/Mischief_Walks/SkeletalMeshes/Mischief_Walks')


def import_file(filename, folder, animations=False):
    pipeline = u.new_object(u.InterchangeGenericAssetsPipeline)
    material = pipeline.get_editor_property('material_pipeline')
    material.set_editor_property('import_materials', False)
    mesh = pipeline.get_editor_property('mesh_pipeline')
    mesh.set_editor_property('import_static_meshes', not animations)
    if animations:
        common = pipeline.get_editor_property('common_skeletal_meshes_and_animations_properties')
        common.set_editor_property('import_only_animations', True)
        common.set_editor_property('skeleton', inmate.skeleton)
    params = u.ImportAssetParameters()
    params.set_editor_property('is_automated', True)
    params.set_editor_property('override_pipelines', [u.SoftObjectPath(pipeline.get_path_name())])
    source = manager.create_source_data(str(SOURCE/filename))
    assert manager.import_asset(folder, source, params), filename


assert not A.does_directory_exist(ASSET_DIR), f'{ASSET_DIR} already exists'
import_file('InmateSleep.glb', ASSET_DIR+'/Inmate', True)
clips = [A.find_asset_data(path) for path in A.list_assets(ASSET_DIR+'/Inmate')]
assert len(clips) == 1
retargeter = u.load_asset('/Game/Prison/Characters/Mischief/Retarget/RTG_InmateToMischief')
result = u.IKRetargetBatchOperation.duplicate_and_retarget(
    clips, inmate, mischief, retargeter, target_path=ASSET_DIR+'/Mischief',
    use_source_path=False, include_referenced_assets=False, overwrite_existing_files=False,
)
assert len(result) == 1
for asset_data, rig in ((clips[0], inmate), (result[0], mischief)):
    clip = asset_data.get_asset()
    assert isinstance(clip, u.AnimSequence) and clip.get_editor_property('skeleton') == rig.skeleton
    assert 1.65 < clip.sequence_length < 1.75, clip.sequence_length
    clip.set_editor_property('enable_root_motion', False)
    assert A.save_loaded_asset(clip)
for filename in sorted(SOURCE.glob('*Forearm.glb')):
    import_file(filename.name, ASSET_DIR+'/Forearms')
report = []
for path in A.list_assets(ASSET_DIR, recursive=True):
    asset = u.load_asset(path)
    if isinstance(asset, u.StaticMesh):
        assert A.save_loaded_asset(asset, False)
        report.append(dict(path=path, bounds=str(asset.get_bounding_box())))
    elif isinstance(asset, u.AnimSequence):
        report.append(dict(path=path, length=asset.sequence_length))
assert len(report) == 4, report
out = ROOT/'Saved/BedInteraction/assets.json'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2))
u.log('GLIST_FIRST_PERSON_ASSETS_READY')
