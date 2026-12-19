"""Import only four animations; never load or save a level."""
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
dest = '/Game/Prison/Characters/Mischief/OwnMotions/Source'
assert not u.EditorAssetLibrary.does_directory_exist(dest), 'Already imported; preserve edits'
mesh = u.load_asset('/Game/Prison/Characters/Mischief/Source/Mischief_Walks/SkeletalMeshes/Mischief_Walks')
pipeline = u.new_object(u.InterchangeGenericAssetsPipeline)
common = pipeline.get_editor_property('common_skeletal_meshes_and_animations_properties')
common.set_editor_property('import_only_animations', True)
common.set_editor_property('skeleton', mesh.skeleton)
pipeline.get_editor_property('material_pipeline').set_editor_property('import_materials', False)
pipeline.get_editor_property('mesh_pipeline').set_editor_property('import_static_meshes', False)
manager = u.InterchangeManager.get_interchange_manager_scripted()
params = u.ImportAssetParameters()
params.set_editor_property('is_automated', True)
params.set_editor_property('override_pipelines', [u.SoftObjectPath(pipeline.get_path_name())])
assert manager.import_asset(dest, manager.create_source_data(str(root / 'SourceAssets/Characters/Mischief/OwnMotions/Mischief_OwnMotions.glb')), params)
report = []
for path in u.EditorAssetLibrary.list_assets(dest):
    anim = u.load_asset(path)
    assert isinstance(anim, u.AnimSequence) and anim.get_editor_property('skeleton') == mesh.skeleton
    anim.set_editor_property('enable_root_motion', False)
    anim.set_editor_property('force_root_lock', False)
    assert u.EditorAssetLibrary.save_loaded_asset(anim)
    report.append(dict(path=path, length=anim.sequence_length))
assert len(report) == 4
(root / 'Saved/MischiefOwnMotions/imported.json').write_text(json.dumps(report, indent=2))
u.log('MISCHIEF_OWN_MOTIONS_IMPORTED ' + json.dumps(report))
