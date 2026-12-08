"""Import the owner's 18-clip GLB into a separate folder. Never load/save a level."""
import json
from pathlib import Path
import unreal as u
ROOT=Path(__file__).resolve().parents[1]
DEST='/Game/Prison/Characters/InmateV2/Source'
tools=u.AssetToolsHelpers.get_asset_tools()
if not u.EditorAssetLibrary.does_directory_exist(DEST):
    task=u.AssetImportTask()
    task.filename=str(ROOT/'SourceAssets/Characters/InmateV2/Inmate_AllMotions.glb')
    task.destination_path=DEST
    task.automated=True
    task.save=True
    tools.import_asset_tasks([task])
    u.EditorLoadingAndSavingUtils.save_dirty_packages(False,True)
report={'meshes':[],'animations':[],'assets':list(u.EditorAssetLibrary.list_assets(DEST))}
for path in report['assets']:
    obj=u.load_asset(path)
    if isinstance(obj,u.SkeletalMesh):
        comp=u.new_object(u.SkeletalMeshComponent)
        comp.set_skeletal_mesh_asset(obj)
        report['meshes'].append({'path':path,'bounds':str(obj.get_bounds()),'skeleton':obj.skeleton.get_path_name(),'bones':[str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]})
    elif isinstance(obj,u.AnimSequence):
        report['animations'].append({'path':path,'length':obj.sequence_length})
(ROOT/'Saved/inmate_v2_import.json').write_text(json.dumps(report,indent=2))
u.log('INMATE_V2_IMPORT_SUCCESS '+str(len(report['animations'])))
