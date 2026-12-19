"""Create new wet-floor/decal materials without altering the map or the owner's existing puddles."""
import unreal as u

A, M = u.EditorAssetLibrary, u.MaterialEditingLibrary
folder = '/Game/Prison/Materials/LaundryWater'
tools = u.AssetToolsHelpers.get_asset_tools()

def material(name):
    path = folder + '/' + name
    assert not A.does_asset_exist(path), 'Keep existing edits: ' + path
    return tools.create_asset(name, folder, u.Material, u.MaterialFactoryNew())

def node(mat, cls, **props):
    n = M.create_material_expression(mat, cls)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n

def custom(mat, code, inputs, kind):
    n = node(mat, u.MaterialExpressionCustom, code=code, output_type=kind)
    pins = []
    for name in inputs:
        p = u.CustomInput(); p.set_editor_property('input_name', name); pins.append(p)
    n.set_editor_property('inputs', pins)
    for name, source in inputs.items():
        assert M.connect_material_expressions(source, '', n, name)
    return n

wet = material('M_Laundry_WetFloor')
wet.set_editor_property('material_domain', u.MaterialDomain.MD_DEFERRED_DECAL)
wet.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)
wet.set_editor_property('tangent_space_normal', False)
inputs = {'P': node(wet, u.MaterialExpressionWorldPosition),
          'T': node(wet, u.MaterialExpressionTime),
          'Center': node(wet, u.MaterialExpressionVectorParameter, parameter_name='WaterCenter', default_value=u.LinearColor(-734,1450,0,0)),
          'Extent': node(wet, u.MaterialExpressionVectorParameter, parameter_name='WaterExtent', default_value=u.LinearColor(650,730,0,0))}
for i in range(8):
    # VectorParameter's default output is RGB; connect RGBA explicitly below for step strength.
    inputs['S'+str(i)] = node(wet, u.MaterialExpressionVectorParameter, parameter_name='Step'+str(i), default_value=u.LinearColor(0,0,-1000,0))
code = '''
float edge=min(Extent.x-abs(P.x-Center.x),Extent.y-abs(P.y-Center.y));
float shore=.5+.16*sin(P.x/90+1.4*sin(P.y/150))+.14*sin(P.y/70+1.3*sin(P.x/120))
    +.10*sin(P.x/28+P.y/32)+.035*sin(P.x/5.3-P.y/8.1);
float wet=smoothstep(5,35,edge)*smoothstep(.50,.54,shore)*(1-smoothstep(.35,.6,abs(P.z-Center.z)));
float2 slope=float2(sin(P.y*.14+T*.6),cos(P.x*.12-T*.5))*.001;
float4 steps[8]={S0,S1,S2,S3,S4,S5,S6,S7};
for(int i=0;i<8;i++)
{
    float age=T-steps[i].z;
    float2 delta=P.xy-steps[i].xy;float r=length(delta);
    float fade=saturate(1-age/1.1);fade*=fade;
    float band=(r-age*95)/20;
    float wave=sin((r-age*95)*.45)*exp(-band*band)*fade*smoothstep(0,.04,age)*steps[i].w;
    slope+=delta/max(r,.1)*wave*.045;
}
return float4(normalize(float3(-slope,1)),wet*.94);
'''
surface = custom(wet, code, inputs, u.CustomMaterialOutputType.CMOT_FLOAT4)
for i in range(8):
    assert M.connect_material_expressions(inputs['S'+str(i)], 'RGBA', surface, 'S'+str(i))
normal = node(wet, u.MaterialExpressionComponentMask, r=True, g=True, b=True)
alpha = node(wet, u.MaterialExpressionComponentMask, r=False, g=False, b=False, a=True)
assert M.connect_material_expressions(surface, '', normal, '')
assert M.connect_material_expressions(surface, '', alpha, '')
assert M.connect_material_property(normal, '', u.MaterialProperty.MP_NORMAL)
assert M.connect_material_property(alpha, '', u.MaterialProperty.MP_OPACITY)
assert M.connect_material_property(node(wet,u.MaterialExpressionConstant,r=.065),'',u.MaterialProperty.MP_ROUGHNESS)
assert M.connect_material_property(node(wet,u.MaterialExpressionConstant,r=.25),'',u.MaterialProperty.MP_SPECULAR)
# No base color: retain the concrete's original texture, joints and wear beneath the water.
M.recompile_material(wet)
assert A.save_loaded_asset(wet)

drop = material('M_Laundry_Droplet')
drop.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)
drop.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
assert M.connect_material_property(node(drop,u.MaterialExpressionConstant3Vector,constant=u.LinearColor(.14,.16,.17,1)),'',u.MaterialProperty.MP_BASE_COLOR)
assert M.connect_material_property(node(drop,u.MaterialExpressionConstant,r=.38),'',u.MaterialProperty.MP_OPACITY)
assert M.connect_material_property(node(drop,u.MaterialExpressionConstant,r=.07),'',u.MaterialProperty.MP_ROUGHNESS)
assert M.connect_material_property(node(drop,u.MaterialExpressionConstant,r=.25),'',u.MaterialProperty.MP_SPECULAR)
M.recompile_material(drop)
assert A.save_loaded_asset(drop)
u.log('LAUNDRY_WATER_MATERIALS_READY')
