"""Repair foliage alpha test after glTF import without changing source textures."""
import unreal as u,runpy
from pathlib import Path
for p in u.EditorAssetLibrary.list_assets('/Game/Prison/Exterior/Foliage',True,False):
 if u.EditorAssetLibrary.find_asset_data(p).asset_class_path.asset_name!='MaterialInstanceConstant':continue
 m=u.load_asset(p)
 if 'MI_Default_Blend_DS' in m.get_editor_property('parent').get_path_name():
  u.MaterialEditingLibrary.set_material_instance_parent(m,u.load_asset('/InterchangeAssets/gltf/MaterialInstances/MI_Default_Mask_DS'))
  u.MaterialEditingLibrary.update_material_instance(m)
  assert u.EditorAssetLibrary.save_loaded_asset(m)
  u.log('EXTERIOR_MASKED_FOLIAGE '+p)
runpy.run_path(str(Path(__file__).with_name('refine_prison_exterior.py')),run_name='__main__')
