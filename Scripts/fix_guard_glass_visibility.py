"""Make the dirty guard glass visible while retaining transparency."""
import unreal as u
from pathlib import Path
root=Path(__file__).resolve().parents[1]
mat=u.load_asset('/Game/Prison/Materials/M_GuardObservationGlass_Dirty')
assert mat
M=u.MaterialEditingLibrary
opacity=M.get_material_property_input_node(mat,u.MaterialProperty.MP_OPACITY)
assert isinstance(opacity,u.MaterialExpressionLinearInterpolate)
opacity.set_editor_property('const_a',.18)
opacity.set_editor_property('const_b',.52)
fresnel=M.create_material_expression(mat,u.MaterialExpressionFresnel)
fresnel.set_editor_property('exponent',3.0)
fresnel.set_editor_property('base_reflect_fraction',.02)
mul=M.create_material_expression(mat,u.MaterialExpressionMultiply)
mul.set_editor_property('const_b',.22)
M.connect_material_expressions(fresnel,'',mul,'A')
add=M.create_material_expression(mat,u.MaterialExpressionAdd)
M.connect_material_expressions(opacity,'',add,'A');M.connect_material_expressions(mul,'',add,'B')
M.connect_material_property(add,'',u.MaterialProperty.MP_OPACITY)
rough=M.get_material_property_input_node(mat,u.MaterialProperty.MP_ROUGHNESS)
rough.set_editor_property('const_a',.08);rough.set_editor_property('const_b',.38)
base=M.get_material_property_input_node(mat,u.MaterialProperty.MP_BASE_COLOR)
base.set_editor_property('constant',u.LinearColor(.32,.36,.35,1))
M.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat)
u.log('GLIST_GUARD_GLASS_VISIBLE')
