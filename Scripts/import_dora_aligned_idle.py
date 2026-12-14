"""Import the aligned idle only; rebuild a separate Dora blend without touching maps."""
import json
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
report=json.loads((root/'Saved/dora_motions_v2.json').read_text())
mesh=u.load_asset(report['mesh'])
pipeline=u.new_object(u.InterchangeGenericAssetsPipeline)
common=pipeline.get_editor_property('common_skeletal_meshes_and_animations_properties')
common.set_editor_property('skeleton',mesh.skeleton)
common.set_editor_property('import_only_animations',True)
pipeline.get_editor_property('material_pipeline').set_editor_property('import_materials',False)
pipeline.get_editor_property('material_pipeline').get_editor_property('texture_pipeline').set_editor_property('import_textures',False)
params=u.ImportAssetParameters();params.is_automated=True;params.override_pipelines=[u.SoftObjectPath(pipeline.get_path_name())]
manager=u.InterchangeManager.get_interchange_manager_scripted()
dest='/Game/Prison/Characters/DoraPlayable/LocomotionAligned'
clip=u.load_asset(dest+'/Dora_Idle_Aligned') if u.EditorAssetLibrary.does_asset_exist(dest+'/Dora_Idle_Aligned') else None
if clip is None:
    objects=manager.import_asset(dest,manager.create_source_data(str(root/'SourceAssets/Characters/Dora/Dora_Idle_Aligned.glb')),params)
    clips=[a for a in objects if isinstance(a,u.AnimSequence)]
    assert len(clips)==1
    clip=clips[0]
clip.set_editor_property('enable_root_motion',False)
# This skeleton's root is the pelvis: forcing REF_POSE restores the original lean.
clip.set_editor_property('force_root_lock',False)
assert u.EditorAssetLibrary.save_loaded_asset(clip)
blend_path=dest+'/BS_Dora_Locomotion'
if not u.EditorAssetLibrary.does_asset_exist(blend_path):
    result=u.GlistLocomotionBuilder.build_dora_locomotion(mesh,clip,u.load_asset(report['walk']),u.load_asset(report['run']),dest)
    assert result.startswith('SUCCESS'),result
u.log('DORA_ALIGNED_IDLE_READY '+clip.get_path_name())
