"""Import Dora in a separate folder; does not load or save any level."""
import json
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
dest='/Game/Prison/Characters/DoraPlayable/Source'
if not u.EditorAssetLibrary.does_directory_exist(dest):
    task=u.AssetImportTask()
    task.filename=str(root/'SourceAssets/Characters/Dora/Dora_Idle_Run.glb')
    task.destination_path=dest
    task.automated=True
    task.save=True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
report={'meshes':[],'animations':[]}
for path in u.EditorAssetLibrary.list_assets(dest):
    obj=u.load_asset(path)
    if isinstance(obj,u.SkeletalMesh):
        report['meshes'].append({'path':path,'bounds':str(obj.get_bounds()),'skeleton':obj.skeleton.get_path_name()})
    elif isinstance(obj,u.AnimSequence):
        obj.set_editor_property('enable_root_motion',False)
        obj.set_editor_property('force_root_lock',True)
        assert u.EditorAssetLibrary.save_loaded_asset(obj)
        report['animations'].append({'path':path,'length':obj.sequence_length})
assert len(report['animations'])==2,report
(root/'Saved/dora_import.json').write_text(json.dumps(report,indent=2))
u.log('DORA_IMPORTED '+json.dumps(report))
