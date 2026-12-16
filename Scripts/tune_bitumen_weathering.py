"""Tune the private roof material after reviewing the real renderer; no scene edits."""
import unreal as u
base='/Game/Prison/BuildingEnvelope/RoofBitumen/Materials/'
mat=u.load_asset(base+'M_Roof_WeatheredBitumen');mi=u.load_asset(base+'MI_Roof_WeatheredBitumen');assert mat and mi
count=0
for n in u.MaterialEditingLibrary.get_material_expressions(mat):
 if isinstance(n,u.MaterialExpressionCustom):
  code=n.get_editor_property('code')
  if 'float m=.73+.42*wear' in code:n.set_editor_property('code',code.replace('float m=.73+.42*wear+.06','float m=.62+.72*wear+.06'));count+=1
 if isinstance(n,u.MaterialExpressionVectorParameter) and str(n.get_editor_property('parameter_name'))=='RoofTint':n.set_editor_property('default_value',u.LinearColor(.15,.153,.157,1))
assert count>=1,count
u.MaterialEditingLibrary.recompile_material(mat);assert u.EditorAssetLibrary.save_loaded_asset(mat)
u.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi,'RoofTint',u.LinearColor(.15,.153,.157,1));u.MaterialEditingLibrary.update_material_instance(mi);assert u.EditorAssetLibrary.save_loaded_asset(mi)
u.log('BITUMEN_WEATHERING_TUNED')
