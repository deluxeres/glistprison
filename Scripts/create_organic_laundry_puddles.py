"""Add varied pools, irregular run-off and damp stains without overwriting existing materials."""
import re
import unreal as u
A,M=u.EditorAssetLibrary,u.MaterialEditingLibrary
folder='/Game/Prison/Materials/LaundryWater/'
shape='''
struct FluidNoise
{
    float Hash(int2 c)
    {
        uint h=(uint)c.x*0x8da6b343u^(uint)c.y*0xd8163841u;
        h^=h>>13;h*=0x85ebca6bu;h^=h>>16;
        return (h&65535u)/65535.0;
    }
    float Noise(float2 p)
    {
        int2 c=(int2)floor(p);float2 f=frac(p);float2 v=f*f*(3-2*f);
        return lerp(lerp(Hash(c),Hash(c+int2(1,0)),v.x),lerp(Hash(c+int2(0,1)),Hash(c+int2(1,1)),v.x),v.y)*2-1;
    }
};
FluidNoise fluid;
float shore=0,depthSum=0,weightSum=0;
float2 local=P.xy-Center.xy;
float4 pools[9]={Pool0,Pool1,Pool2,Pool3,Pool4,Pool5,Pool6,Pool7,Pool8};
float4 styles[9]={PoolStyle0,PoolStyle1,PoolStyle2,PoolStyle3,PoolStyle4,PoolStyle5,PoolStyle6,PoolStyle7,PoolStyle8};
for(int i=0;i<9;i++)
{
    float2 r=local-pools[i].xy;float angle=radians(styles[i].x);
    float2 q=float2(cos(angle)*r.x+sin(angle)*r.y,-sin(angle)*r.x+cos(angle)*r.y)/max(pools[i].zw,1);
    if(length(q)>1.8)continue;
    float distance=(1-length(q))*min(pools[i].z,pools[i].w);
    if(i==1||i==4||i==7)
    {
        float2 lobe=(q-float2(.58,-.24))*float2(1.6,1.45);
        float other=(1-length(lobe))*min(pools[i].z,pools[i].w)/1.6;
        float h=max(12-abs(distance-other),0)/12;
        distance=max(distance,other)+h*h*3;
    }
    distance+=styles[i].y*min(pools[i].z,pools[i].w)*(.75*fluid.Noise(local/70+float2(i*2.3,0))+.25*fluid.Noise(local/19+float2(0,i)));
    float candidate=smoothstep(EDGE_MIN,EDGE_MAX,distance)*AMOUNT;
    shore=max(shore,candidate);
    weightSum+=candidate;
    depthSum+=candidate*styles[i].z*lerp(.35,1,saturate(distance/30));
}
DepthScale=weightSum>.0001?depthSum/weightSum:0;
SurfaceRoughness=ROUGHNESS;
'''
for name in ('M_Laundry_WetFloor','M_Laundry_ShallowWater'):
    wet=name.endswith('WetFloor')
    assert not A.does_asset_exist(folder+name+'_Organic'),'Preserve edited material: '+name
    mat=A.duplicate_asset(folder+name+'_Round',folder+name+'_Organic')
    custom=next(n for n in M.get_material_expressions(mat) if isinstance(n,u.MaterialExpressionCustom) and 'float shore=' in n.get_editor_property('code'))
    inputs=list(custom.get_editor_property('inputs'))
    for i in range(9):
        pin=u.CustomInput();pin.set_editor_property('input_name','PoolStyle'+str(i));inputs.append(pin)
    custom.set_editor_property('inputs',inputs)
    for i in range(9):
        param=M.create_material_expression(mat,u.MaterialExpressionVectorParameter)
        param.set_editor_property('parameter_name','PoolStyle'+str(i))
        param.set_editor_property('default_value',u.LinearColor(0,0,1,1))
        assert M.connect_material_expressions(param,'RGBA',custom,'PoolStyle'+str(i))
    outputs=[]
    for key in ('DepthScale','SurfaceRoughness'):
        output=u.CustomOutput();output.set_editor_property('output_name',key)
        output.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT1);outputs.append(output)
    custom.set_editor_property('additional_outputs',outputs)
    code=custom.get_editor_property('code')
    block=shape.replace('EDGE_MIN','-16' if wet else '-3').replace('EDGE_MAX','16' if wet else '4')
    block=block.replace('AMOUNT','saturate(styles[i].w+.35)' if wet else 'styles[i].w')
    block=block.replace('ROUGHNESS','clamp(.24-.08*saturate(DepthScale)+.035*fluid.Noise(local/27),.15,.35)' if wet else 'clamp(lerp(.20,.055,saturate(DepthScale))+.02*fluid.Noise(local/40),.045,.22)')
    start=code.index('float shore=');end=code.index('float wet=',start)
    code=code[:start]+block+'\n'+code[end:]
    code=code.replace('float2 slope=float2(sin(P.y*.14+T*.6),cos(P.x*.12-T*.5))*.001;','float2 slope=float2(fluid.Noise(local/30+float2(T*.05,0)),fluid.Noise(local/27+float2(7.1,T*.04)))*.0015;')
    custom.set_editor_property('code',code)
    assert M.connect_material_property(custom,'SurfaceRoughness',u.MaterialProperty.MP_ROUGHNESS)
    if not wet:
        water=next(n for n in M.get_material_expressions(mat) if isinstance(n,u.MaterialExpressionSingleLayerWaterMaterialOutput))
        color=M.create_material_expression(mat,u.MaterialExpressionConstant3Vector)
        color.set_editor_property('constant',u.LinearColor(.05,.065,.08,1))
        multiply=M.create_material_expression(mat,u.MaterialExpressionMultiply)
        assert M.connect_material_expressions(custom,'DepthScale',multiply,'A')
        assert M.connect_material_expressions(color,'',multiply,'B')
        assert M.connect_material_expressions(multiply,'',water,'AbsorptionCoefficients')
    M.recompile_material(mat)
    assert A.save_loaded_asset(mat)
u.log('ORGANIC_LAUNDRY_PUDDLES_READY')
