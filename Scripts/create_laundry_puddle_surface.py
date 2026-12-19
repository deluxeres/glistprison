"""Add a separate, shallow Single Layer Water surface, preserving the previous wet-floor material."""
import unreal as u
A,M=u.EditorAssetLibrary,u.MaterialEditingLibrary
path='/Game/Prison/Materials/LaundryWater/M_Laundry_ShallowWater'
assert not A.does_asset_exist(path),'Preserve existing puddle material edits.'
m=A.duplicate_asset('/Game/Prison/Materials/LaundryWater/M_Laundry_WetFloor',path)
assert m
m.set_editor_property('material_domain',u.MaterialDomain.MD_SURFACE)
m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)
m.set_editor_property('opacity_mask_clip_value',.65)
for n in M.get_material_expressions(m):
 if isinstance(n,u.MaterialExpressionCustom):
  code=n.get_editor_property('code')
  assert 'float shore=' in code
  code=code.replace('*(1-smoothstep(.35,.6,abs(P.z-Center.z)))','').replace('wet*.94','wet')
  n.set_editor_property('code',code)
 if isinstance(n,u.MaterialExpressionComponentMask) and n.get_editor_property('a'):
  assert M.connect_material_property(n,'',u.MaterialProperty.MP_OPACITY_MASK)
def node(cls,**props):
 n=M.create_material_expression(m,cls)
 for k,v in props.items():n.set_editor_property(k,v)
 return n
def constant(v):return node(u.MaterialExpressionConstant,r=v)
def rgb(r,g,b):return node(u.MaterialExpressionConstant3Vector,constant=u.LinearColor(r,g,b,1))
for prop,n in [(u.MaterialProperty.MP_BASE_COLOR,rgb(.002,.002,.002)),(u.MaterialProperty.MP_ROUGHNESS,constant(.035)),(u.MaterialProperty.MP_SPECULAR,constant(.25)),(u.MaterialProperty.MP_METALLIC,constant(0)),(u.MaterialProperty.MP_OPACITY,constant(0))]:
 assert M.connect_material_property(n,'',prop)
water=node(u.MaterialExpressionSingleLayerWaterMaterialOutput)
for name,n in [('ScatteringCoefficients',rgb(.001,.001,.001)),('AbsorptionCoefficients',rgb(.07,.09,.11)),('PhaseG',constant(.2)),('ColorScaleBehindWater',rgb(.9,.9,.9))]:
 assert M.connect_material_expressions(n,'',water,name),name
M.recompile_material(m)
assert A.save_loaded_asset(m)
u.log('SHALLOW_WATER_SURFACE_READY')
