"""Import the owner's replacement second character into its own folder, without opening a map."""
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
dest = '/Game/Prison/Characters/Mischief/Source'
A = u.EditorAssetLibrary
if not A.does_directory_exist(dest):
    task = u.AssetImportTask()
    task.filename = str(root / 'SourceAssets/Characters/Mischief/Mischief_Walks.glb')
    task.destination_path = dest
    task.automated = True
    task.save = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
report = {'meshes': [], 'animations': []}
for path in A.list_assets(dest):
    obj = u.load_asset(path)
    if isinstance(obj, u.SkeletalMesh):
        report['meshes'].append({'path': path, 'skeleton': obj.skeleton.get_path_name(), 'bounds': str(obj.get_bounds())})
    elif isinstance(obj, u.AnimSequence):
        obj.set_editor_property('enable_root_motion', False)
        obj.set_editor_property('force_root_lock', False)
        assert A.save_loaded_asset(obj)
        report['animations'].append({'path': path, 'length': obj.sequence_length})
assert len(report['meshes']) == 1 and len(report['animations']) == 3, report
(root / 'Saved/mischief_import.json').write_text(json.dumps(report, indent=2))
u.log('MISCHIEF_IMPORTED ' + json.dumps(report))
