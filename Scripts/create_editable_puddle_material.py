"""One localized shallow puddle, with transform-aware edges and foot-contact ripples."""
import unreal as u

A, M = u.EditorAssetLibrary, u.MaterialEditingLibrary
folder = '/Game/Prison/Materials/Puddles'
assert not A.does_asset_exist(folder + '/M_EditableShallowPuddle'), 'Preserve edited puddle material'
mat = u.AssetToolsHelpers.get_asset_tools().create_asset('M_EditableShallowPuddle', folder, u.Material, u.MaterialFactoryNew())
mat.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED)
mat.set_editor_property('shading_model', u.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)
mat.set_editor_property('opacity_mask_clip_value', .5)

def node(cls, **values):
    n = M.create_material_expression(mat, cls)
    for k, v in values.items():
        n.set_editor_property(k, v)
    return n

def link(a, out, b, pin):
    assert M.connect_material_expressions(a, out, b, pin), pin

inputs = {'P': node(u.MaterialExpressionWorldPosition), 'T': node(u.MaterialExpressionTime)}
vectors = {'Center': (0,0,0,0), 'BasisX': (.01,0,0,0), 'BasisY': (0,.0125,0,0), 'Extent': (100,80,0,0)}
for i in range(8):
    vectors['Step' + str(i)] = (0,0,-1000,0)
for name, value in vectors.items():
    inputs[name] = node(u.MaterialExpressionVectorParameter, parameter_name=name, default_value=u.LinearColor(*value))
for name, value in {'Variation': .14, 'Seed': 1., 'Roughness': .085, 'Depth': .6}.items():
    inputs[name] = node(u.MaterialExpressionScalarParameter, parameter_name=name, default_value=value)
custom = node(u.MaterialExpressionCustom, output_type=u.CustomMaterialOutputType.CMOT_FLOAT4)
pins = []
for name in inputs:
    pin = u.CustomInput(); pin.set_editor_property('input_name', name); pins.append(pin)
custom.set_editor_property('inputs', pins)
outputs = []
for name in ['SurfaceRoughness', 'DepthScale']:
    out = u.CustomOutput(); out.set_editor_property('output_name', name)
    out.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT1); outputs.append(out)
custom.set_editor_property('additional_outputs', outputs)
custom.set_editor_property('code', '''
struct PuddleNoise
{
    float Hash(int2 c)
    {
        uint h=(uint)c.x*0x8da6b343u^(uint)c.y*0xd8163841u;
        h^=h>>13;h*=0x85ebca6bu;h^=h>>16;return (h&65535u)/65535.0;
    }
    float Noise(float2 p)
    {
        int2 c=(int2)floor(p);float2 f=frac(p),v=f*f*(3-2*f);
        return lerp(lerp(Hash(c),Hash(c+int2(1,0)),v.x),lerp(Hash(c+int2(0,1)),Hash(c+int2(1,1)),v.x),v.y)*2-1;
    }
};
PuddleNoise noise;
float2 q=float2(dot(P-Center.xyz,BasisX.xyz),dot(P-Center.xyz,BasisY.xyz));
float size=max(1,min(Extent.x,Extent.y));
float distance=(1-length(q))*size;
int variant=((int)Seed)%3;
if(variant!=0)
{
    float2 lobe=(q-float2(variant==1?.52:-.46,variant==1?-.22:.27))*float2(1.7,1.5);
    float other=(1-length(lobe))*size/1.7;
    float k=size*.12,h=max(k-abs(distance-other),0)/k;
    distance=max(distance,other)+h*h*k*.25;
}
distance+=Variation*size*(.72*noise.Noise(q*3.1+float2(Seed*1.17,Seed*.73))+.28*noise.Noise(q*8.6+float2(Seed*.31,Seed*2.13)));
float wet=smoothstep(-1.5,2.5,distance);
SurfaceRoughness=lerp(.30,Roughness,smoothstep(0,12,distance));
DepthScale=Depth*lerp(.15,1,smoothstep(0,25,distance));
float2 slope=0;
float4 steps[8]={Step0,Step1,Step2,Step3,Step4,Step5,Step6,Step7};
for(int i=0;i<8;i++)
{
    float age=T-steps[i].z;
    if(age<0 || age>1.1 || steps[i].w<=0)continue;
    float3 delta=P-steps[i].xyz;
    // Step Z stores time. Only XY position is used for these horizontal water contacts.
    delta.z=0;
    float2 local=float2(dot(delta,normalize(BasisX.xyz)),dot(delta,normalize(BasisY.xyz)));
    float r=length(local),fade=saturate(1-age/1.1);fade*=fade;
    float band=(r-age*95)/20;
    float wave=sin((r-age*95)*.45)*exp(-band*band)*fade*smoothstep(0,.04,age)*steps[i].w;
    slope+=local/max(r,.1)*wave*.04;
}
return float4(normalize(float3(-slope,1)),wet);
''')
for name, source in inputs.items():
    link(source, 'RGBA' if name in vectors else '', custom, name)
alpha = node(u.MaterialExpressionComponentMask, r=False, g=False, b=False, a=True)
normal = node(u.MaterialExpressionComponentMask, r=True, g=True, b=True, a=False)
link(custom, '', alpha, ''); link(custom, '', normal, '')
assert M.connect_material_property(alpha, '', u.MaterialProperty.MP_OPACITY_MASK)
assert M.connect_material_property(custom, 'SurfaceRoughness', u.MaterialProperty.MP_ROUGHNESS)

# A very weak ready-made wind normal; there are no falling-rain effects or rain ripples.
wind = node(u.MaterialExpressionTextureSampleParameter2D, parameter_name='WindNormal',
            texture=u.load_asset('/Game/EasyRain/System/SystemTextures/Puddles/T_PuddleWind_01_N'),
            sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
panner = node(u.MaterialExpressionPanner, speed_x=.004, speed_y=-.006)
link(panner, '', wind, 'UVs')
flatten = node(u.MaterialExpressionMaterialFunctionCall)
flatten.set_material_function(u.load_asset('/Engine/Functions/Engine_MaterialFunctions01/Texturing/FlattenNormal'))
link(wind, 'RGB', flatten, 'Normal'); link(node(u.MaterialExpressionConstant, r=.985), '', flatten, 'Flatness')
combine = node(u.MaterialExpressionMaterialFunctionCall)
combine.set_material_function(u.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals'))
link(normal, '', combine, 'BaseNormal'); link(flatten, '', combine, 'AdditionalNormal')
assert M.connect_material_property(combine, '', u.MaterialProperty.MP_NORMAL)
for prop, source in [(u.MaterialProperty.MP_BASE_COLOR, node(u.MaterialExpressionConstant3Vector, constant=u.LinearColor(.002,.003,.003,1))),
                     (u.MaterialProperty.MP_METALLIC,node(u.MaterialExpressionConstant,r=0.)),
                     (u.MaterialProperty.MP_SPECULAR,node(u.MaterialExpressionConstant,r=.5)),
                     (u.MaterialProperty.MP_OPACITY,node(u.MaterialExpressionConstant,r=.24))]:
    assert M.connect_material_property(source, '', prop)
water = node(u.MaterialExpressionSingleLayerWaterMaterialOutput)
absorption = node(u.MaterialExpressionMultiply)
link(custom, 'DepthScale', absorption, 'A')
link(node(u.MaterialExpressionConstant3Vector, constant=u.LinearColor(.22,.25,.27,1)), '', absorption, 'B')
link(absorption, '', water, 'AbsorptionCoefficients')
link(node(u.MaterialExpressionConstant3Vector, constant=u.LinearColor(.001,.001,.001,1)), '', water, 'ScatteringCoefficients')
link(node(u.MaterialExpressionConstant, r=.2), '', water, 'PhaseG')
link(node(u.MaterialExpressionConstant3Vector, constant=u.LinearColor(.74,.78,.80,1)), '', water, 'ColorScaleBehindWater')
M.layout_material_expressions(mat); M.recompile_material(mat)
assert A.save_loaded_asset(mat)
u.log('EDITABLE_PUDDLE_MATERIAL_READY')
