"""Import the owner's settings lettering atlas without editing the level."""
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
path='/Game/Prison/UI/T_SettingsMenuReference'
assert not u.EditorAssetLibrary.does_asset_exist(path), 'Keep existing settings artwork intact.'
task=u.AssetImportTask();task.filename=str(root/'SourceAssets/UI/SettingsMenuReference.png');task.destination_path='/Game/Prison/UI';task.destination_name='T_SettingsMenuReference';task.automated=True;task.save=True
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
t=u.load_asset(path);assert t
t.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_UI)
t.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON)
t.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
t.set_editor_property('never_stream',True)
assert u.EditorAssetLibrary.save_loaded_asset(t)
