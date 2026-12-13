import unreal as u
from pathlib import Path
root=Path(__file__).resolve().parents[1]
task=u.AssetImportTask();task.filename=str(root/'SourceAssets/UI/KeypadPanelReference.png');task.destination_path='/Game/Prison/UI';task.destination_name='T_KeypadPanelReference';task.automated=True;task.save=True;task.replace_existing=False
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
t=u.load_asset('/Game/Prison/UI/T_KeypadPanelReference');assert t
t.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_UI)
t.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON)
t.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
t.set_editor_property('never_stream',True)
assert u.EditorAssetLibrary.save_loaded_asset(t)
