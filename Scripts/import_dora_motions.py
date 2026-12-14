"""Import the owner's Dora motion set on its matching updated rig; no map edits."""
import json,shutil,struct,sys
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Scripts'))
from prepare_dora_glb import read
source=root/'SourceAssets/Characters/Dora'
shutil.copy2(Path.home()/'Downloads/idle.glb',source/'Dora_idle.glb')
doc,binary=read(Path.home()/'Downloads/walk.glb')
doc['animations']=[a for a in doc['animations'] if a['name'] in ('Idle_9','Walking','Run_02')]
assert len(doc['animations'])==3
payload=json.dumps(doc,separators=(',',':')).encode();payload+=b' '*((-len(payload))%4)
filename=source/'Dora_Motions.glb'
filename.write_bytes(struct.pack('<III',0x46546c67,2,28+len(payload)+len(binary))+struct.pack('<II',len(payload),0x4e4f534a)+payload+struct.pack('<II',len(binary),0x004e4942)+binary)
dest='/Game/Prison/Characters/DoraPlayable/LocomotionV2/Source'
if not u.EditorAssetLibrary.does_directory_exist(dest):
 pipeline=u.new_object(u.InterchangeGenericAssetsPipeline)
 pipeline.get_editor_property('material_pipeline').set_editor_property('import_materials',False)
 pipeline.get_editor_property('material_pipeline').get_editor_property('texture_pipeline').set_editor_property('import_textures',False)
 params=u.ImportAssetParameters();params.is_automated=True;params.override_pipelines=[u.SoftObjectPath(pipeline.get_path_name())]
 manager=u.InterchangeManager.get_interchange_manager_scripted()
 imported=manager.import_asset(dest,manager.create_source_data(str(filename)),params)
else:imported=[u.load_asset(p) for p in u.EditorAssetLibrary.list_assets(dest)]
old_mesh=u.load_asset('/Game/Prison/Characters/DoraPlayable/Source/Dora_Idle_Run/SkeletalMeshes/Dora_Idle_Run')
report={}
for obj in imported:
 if isinstance(obj,u.SkeletalMesh):
  obj.set_editor_property('materials',old_mesh.get_editor_property('materials'));report['mesh']=obj.get_path_name()
 elif isinstance(obj,u.AnimSequence):
  obj.set_editor_property('enable_root_motion',False);obj.set_editor_property('force_root_lock',True)
  for name,key in [('Idle_9','idle'),('Walking','walk'),('Run_02','run')]:
   if obj.get_name().endswith(name):report[key]=obj.get_path_name()
 assert u.EditorAssetLibrary.save_loaded_asset(obj)
assert all(k in report for k in ('mesh','idle','walk','run')),report
(root/'Saved/dora_motions_v2.json').write_text(json.dumps(report,indent=2))
u.log('DORA_NEW_MOTIONS_READY '+json.dumps(report))
