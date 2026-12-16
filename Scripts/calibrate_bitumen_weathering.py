"""Blur aggregate into broad weathering and normalize the dark source into a soft wear mask."""
import unreal as u
base='/Game/Prison/BuildingEnvelope/RoofBitumen/Materials/'
mat=u.load_asset(base+'M_Roof_WeatheredBitumen');mi=u.load_asset(base+'MI_Roof_WeatheredBitumen');assert mat and mi
count=0
for n in u.MaterialEditingLibrary.get_material_expressions(mat):
 if isinstance(n,u.MaterialExpressionCustom):
  code=n.get_editor_property('code')
  if 'float wear=' not in code:continue
  code=code.replace('Texture2DSample(Tex,TexSampler,p/max(100.,MacroSizeCm))','Texture2DSampleLevel(Tex,TexSampler,p/max(100.,MacroSizeCm),5.)')
  code=code.replace('Texture2DSample(Tex,TexSampler,r/(max(100.,MacroSizeCm)*.617)+float2(7.31,13.87))','Texture2DSampleLevel(Tex,TexSampler,r/(max(100.,MacroSizeCm)*.617)+float2(7.31,13.87),5.)')
  code=code.replace('float wear=saturate((a*.55+b*.45)*3.2);','float wear=saturate(.5+(a*.55+b*.45-.043)*32.);')
  n.set_editor_property('code',code);count+=1
 if isinstance(n,u.MaterialExpressionScalarParameter) and str(n.get_editor_property('parameter_name'))=='NormalStrength':n.set_editor_property('default_value',.1)
assert count>=1
u.MaterialEditingLibrary.recompile_material(mat);assert u.EditorAssetLibrary.save_loaded_asset(mat)
u.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi,'NormalStrength',.1);u.MaterialEditingLibrary.update_material_instance(mi);assert u.EditorAssetLibrary.save_loaded_asset(mi)
u.log('BITUMEN_BROAD_WEATHERING_CALIBRATED')
