"""Update the private exterior master from its source shader without touching map objects."""
import unreal as u
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
mat=u.load_asset('/Game/Prison/BuildingEnvelope/PanelFinish/Materials/M_Exterior_ConcretePanels');assert mat
shared=(ROOT/'SourceAssets/BuildingEnvelope/ExteriorPanelSampling.ush').read_text();count=0
for n in u.MaterialEditingLibrary.get_material_expressions(mat):
 if not isinstance(n,u.MaterialExpressionCustom):continue
 code=n.get_editor_property('code')
 if 'FConcretePanels' not in code:continue
 marker='return float4(panelSample.rgb' if 'return float4(panelSample.rgb' in code else 'float eps='
 index=code.index(marker);n.set_editor_property('code',shared+code[index:]);count+=1
assert count>=2,count
u.MaterialEditingLibrary.recompile_material(mat);assert u.EditorAssetLibrary.save_loaded_asset(mat)
u.log('EXTERIOR_PANEL_VARIANTS_UPDATED')
