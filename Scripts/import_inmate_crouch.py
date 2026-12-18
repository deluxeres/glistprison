import unreal as u,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];A=u.EditorAssetLibrary
(R/'Saved/CrouchRepair').mkdir(parents=True,exist_ok=True)
assert not A.does_directory_exist('/Game/Prison/Characters/InmateCrouch/Source'),'V3 source animations already imported'
mesh=u.load_asset('/Game/Prison/Characters/InmateV2/Source/Inmate_AllMotions/SkeletalMeshes/Inmate_AllMotions');assert mesh
pipeline=u.new_object(u.InterchangeGenericAssetsPipeline)
common=pipeline.get_editor_property('common_skeletal_meshes_and_animations_properties');common.set_editor_property('import_only_animations',True);common.set_editor_property('skeleton',mesh.skeleton)
pipeline.get_editor_property('material_pipeline').set_editor_property('import_materials',False)
pipeline.get_editor_property('mesh_pipeline').set_editor_property('import_static_meshes',False)
manager=u.InterchangeManager.get_interchange_manager_scripted();source=manager.create_source_data(str(R/'SourceAssets/Characters/InmateCrouch/Inmate_CrouchMotions.glb'))
params=u.ImportAssetParameters();params.set_editor_property('is_automated',True);params.set_editor_property('override_pipelines',[u.SoftObjectPath(pipeline.get_path_name())])
result=manager.import_asset('/Game/Prison/Characters/InmateCrouch/Source',source,params);u.log('CROUCH_IMPORT '+str(result))
assets=A.list_assets('/Game/Prison/Characters/InmateCrouch/Source');r=[]
for p in assets:
 o=u.load_asset(p)
 if isinstance(o,u.AnimSequence):r.append(dict(path=p,length=o.sequence_length,skeleton=o.get_editor_property('skeleton').get_path_name()));assert A.save_loaded_asset(o)
 else:assert False,('Unexpected non-animation asset',p)
assert len(r)==5,len(r)
(R/'Saved/CrouchRepair/imported.json').write_text(json.dumps(r,indent=2));u.log('CROUCH_IMPORT_PASS '+json.dumps(r))
