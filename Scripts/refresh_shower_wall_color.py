"""Refresh only the material's color function in the running editor."""
import unreal as u,sys,shutil,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Scripts'))
import shower_wall_material_code as shader
import importlib
importlib.reload(shader)
backup=root/'Saved/Backups'/('shower_band_color_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(root/'Content/Prison/Materials/M_ShowerWalls_OwnerTiles.uasset',backup/'M_ShowerWalls_OwnerTiles.uasset')
mat=u.load_asset('/Game/Prison/Materials/M_ShowerWalls_OwnerTiles');assert mat
count=0
for node in u.MaterialEditingLibrary.get_material_expressions(mat):
    if not isinstance(node,u.MaterialExpressionCustom):continue
    code=node.get_editor_property('code')
    marker='float3 tileColor=Texture2DSample(ShowerTex,ShowerTexSampler,tileUV).rgb;'
    if marker not in code:continue
    node.set_editor_property('code',code[:code.index(marker)]+shader.COLOR);count+=1
assert count==1,count
u.MaterialEditingLibrary.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat)
u.log('GLIST_SHOWER_BAND_COLOR_REFRESHED')
