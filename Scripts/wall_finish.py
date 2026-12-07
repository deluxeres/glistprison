"""Pitted scratched concrete and a level painted band in corridors and cells."""
import unreal as u,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
import import_layout as m

def noise(name,coord):
    return f'''float2 {name}c=floor({coord}), {name}f=frac({coord});
{name}f={name}f*{name}f*(3-2*{name}f);
float4 {name}h=frac(sin(float4(dot({name}c,float2(127.1,311.7)),dot({name}c+float2(1,0),float2(127.1,311.7)),dot({name}c+float2(0,1),float2(127.1,311.7)),dot({name}c+1,float2(127.1,311.7))))*43758.5453);
float {name}=lerp(lerp({name}h.x,{name}h.y,{name}f.x),lerp({name}h.z,{name}h.w,{name}f.x),{name}f.y);
'''

def build_wall(mat,src):
    mat.modify();m.matlib.delete_all_material_expressions(mat)
    node=m.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT4)
    inputs=[]
    for name in ['Tex','P','N']:
        i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
    m.prop(node,'inputs',inputs)
    code='''float3 w=pow(abs(N),4);w/=max(dot(w,1),0.001);
float3 p=P/150.0;
float3 tex=Texture2DSample(Tex,TexSampler,p.yz).rgb*w.x+Texture2DSample(Tex,TexSampler,p.xz).rgb*w.y+Texture2DSample(Tex,TexSampler,p.xy).rgb*w.z;
float lum=dot(tex,float3(.299,.587,.114));
float2 uv=abs(N.x)>abs(N.y)?P.yz:P.xz;
'''
    code+=noise('macro','uv/55.0')+noise('chips','uv/2.4')+noise('grain','uv/.45')
    code+='''float2 cell=floor(uv/12), f=frac(uv/12);
float seed=frac(sin(dot(cell,float2(31.7,183.3)))*45731.7);
float scratch=(1-smoothstep(.002,.006,abs(f.x-(.2+.45*f.y+.15*seed))))*step(.91,seed)*step(.15,f.y)*step(f.y,.85);
float worn=scratch*.10+smoothstep(.86,.97,grain)*.04;
float3 concrete=tex*float3(1.0,1.03,.99)*(1-worn);
// Corridor envelopes stop at room thresholds; cells are explicitly included below.
float hall=step(600,P.x)*step(P.x,1560)*step(-2820,P.y)*step(P.y,-420);
hall*=P.x<1050?step(-.1,N.x):step(N.x,.1);
float main=step(-2910,P.x)*step(P.x,1500)*step(270,P.y)*step(P.y,730);
main*=P.y<500?step(-.1,N.y):step(N.y,.1);
float link=step(920,P.x)*step(P.x,1180)*step(-450,P.y)*step(P.y,300);
link*=P.x<1050?step(-.1,N.x):step(N.x,.1);
float cells=step(85,P.x)*step(P.x,2015)*step(-2065,P.y)*step(P.y,-435);
if(P.x<150)cells*=step(-.1,N.x);
if(P.x>1950)cells*=step(N.x,.1);
if(P.y<-2035)cells*=step(-.1,N.y);
if(P.y>-465)cells*=step(N.y,.1);
float corridor=saturate(hall+main+link+cells)*step(abs(N.z),.35);
float band=(1-smoothstep(11.6,12.2,abs(P.z-120)))*corridor;
float paintLoss=saturate(smoothstep(.65,.84,chips)*.85+smoothstep(.86,.95,grain)*.65+scratch*.8);
float paint=band*(1-paintLoss);
float3 yellow=float3(.62,.35,.035)*lerp(.72,1.02,macro)*(1-scratch*.3);
return float4(lerp(concrete,yellow,paint),lerp(.65+grain*.13,.50+grain*.12,paint));'''
    m.prop(node,'code',code)
    obj=m.expr(mat,u.MaterialExpressionTextureObject,texture=m.texture('PittedConcrete_BaseColor_v2.png'))
    m.link(obj,'',node,'Tex');m.link(m.expr(mat,u.MaterialExpressionWorldPosition),'',node,'P');m.link(m.expr(mat,u.MaterialExpressionVertexNormalWS),'',node,'N')
    rgb=m.expr(mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True);m.link(node,'',rgb,'')
    rough=m.expr(mat,u.MaterialExpressionComponentMask,a=True);m.link(node,'',rough,'')
    m.output(rgb,mat,u.MaterialProperty.MP_BASE_COLOR);m.output(rough,mat,u.MaterialProperty.MP_ROUGHNESS)
    m.output(m.scalar(mat,0),mat,u.MaterialProperty.MP_METALLIC)
    # Artistic micro-relief from local height differences in the generated image.
    # This is not a measured scan or a separate baked PBR normal map.
    normal=m.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
    ninputs=[]
    for name in ['Tex','P','N']:
        i=u.CustomInput();i.set_editor_property('input_name',name);ninputs.append(i)
    m.prop(normal,'inputs',ninputs)
    m.prop(normal,'code','''float2 uv=abs(N.x)>abs(N.y)?P.yz/150.0:P.xz/150.0;
float e=1.0/1254.0;float3 weights=float3(.299,.587,.114);
float du=dot(Texture2DSample(Tex,TexSampler,uv+float2(e,0)).rgb-Texture2DSample(Tex,TexSampler,uv-float2(e,0)).rgb,weights);
float dv=dot(Texture2DSample(Tex,TexSampler,uv+float2(0,e)).rgb-Texture2DSample(Tex,TexSampler,uv-float2(0,e)).rgb,weights);
float3 grad=abs(N.x)>abs(N.y)?float3(0,du,dv):float3(du,0,dv);
grad-=N*dot(grad,N);return normalize(N-grad*2.2);''')
    m.link(obj,'',normal,'Tex');m.link(m.expr(mat,u.MaterialExpressionWorldPosition),'',normal,'P');m.link(m.expr(mat,u.MaterialExpressionVertexNormalWS),'',normal,'N')
    m.output(normal,mat,u.MaterialProperty.MP_NORMAL)
    m.prop(mat,'tangent_space_normal',False);m.matlib.recompile_material(mat)
    assert u.EditorAssetLibrary.save_loaded_asset(mat)
    return mat

def apply():
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.'),world.get_path_name()
    import cool_concrete,importlib
    importlib.reload(cool_concrete)
    cool_concrete.apply(lighting_only=True)
    src=next(s for s in m.data['materials'] if s['id']==0)
    build_wall(u.load_asset('/Game/Prison/Materials/M_000_Layout_Wall'),src)
    report={'stripe_center_height_cm':120,'stripe_width_cm':24,'paint':'worn ochre yellow','zones':['corridors','six cells'],'other_rooms_excluded':True,'wall_base_color':'PittedConcrete_BaseColor_v2.png','normal_relief_gain':2.2,'fixture_temperature_kelvin':4500,'geometry_changed':False}
    (ROOT/'SourceAssets/wall_finish_report.json').write_text(json.dumps(report,indent=2))
    u.log('GLIST_WORN_WALL_STRIPE_READY '+json.dumps(report))

if __name__=='__main__':
    if '-run=pythonscript' in u.SystemLibrary.get_command_line().lower():
        assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
    apply()
