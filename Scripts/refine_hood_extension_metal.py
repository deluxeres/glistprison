"""Remove the enlarged diagonal scoring by sampling the hood's weathered plain panel."""
import unreal as u,json,datetime,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1]
A=u.EditorAssetLibrary;M=u.MaterialEditingLibrary
mat=u.load_asset('/Game/Prison/Materials/M_KitchenHood_ExtensionMetal');assert mat
backup=root/'Saved/Backups'/('hood_plain_metal_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(root/'Content/Prison/Materials/M_KitchenHood_ExtensionMetal.uasset',backup/'M_KitchenHood_ExtensionMetal.uasset')
changed=0
for n in M.get_material_expressions(mat):
 if not isinstance(n,u.MaterialExpressionCustom):continue
 code=n.get_editor_property('code')
 if 'float horizontal=' not in code:continue
 code=code.replace('return float2(.58,.218)+q*float2(.12,.12);','return float2(.36,.455)+q*float2(.07,.07);').replace('return float2(.32,.455)+q*float2(.25,.07);','return float2(.36,.455)+q*float2(.07,.07);')
 assert 'return float2(.36,.455)' in code
 n.set_editor_property('code',code);changed+=1
assert changed==1,changed
M.recompile_material(mat);assert A.save_loaded_asset(mat)
u.EditorLevelLibrary.editor_invalidate_viewports()
(root/'Saved/hood_plain_metal_report.json').write_text(json.dumps(dict(backup=str(backup),plain_panel_uv=[.36,.455,.07,.07],original_pbr_textures_preserved=True,geometry_unchanged=True,material_saved=True),indent=2))

