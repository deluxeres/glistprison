"""Reference wall finish: fine concrete, worn dark lower paint, muted yellow band.

Rebuilds only the existing wall material. No map, actor, light or prop is edited.
"""
import unreal as u,sys,re,json,shutil,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
import import_layout as m
from wall_finish import noise
M=u.MaterialEditingLibrary
path='/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded'
mat=u.load_asset(path)
assert mat
backup=ROOT/'Saved/Backups'/('reference_walls_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
for f in ['Content/Maps/PrisonLayout.umap','Content/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded.uasset']:
    shutil.copy2(ROOT/f,backup/Path(f).name)
base=next(n.get_editor_property('code') for n in M.get_material_expressions(mat) if isinstance(n,u.MaterialExpressionCustom) and 'float hall=' in n.get_editor_property('code'))
mask=base[base.index('float hall='):base.index('float paintLoss=')]
mat.modify();M.delete_all_material_expressions(mat)
def custom(code,kind):
    n=m.expr(mat,u.MaterialExpressionCustom,output_type=kind)
    inputs=[]
    for name in ['Tex','P','N']:
        i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
    m.prop(n,'inputs',inputs);m.prop(n,'code',code)
    m.link(tex,'',n,'Tex');m.link(pos,'',n,'P');m.link(normal,'',n,'N')
    return n
texture=m.texture('Reference_PrisonConcrete_v3.png')
texture.set_editor_property('address_x',u.TextureAddress.TA_WRAP)
texture.set_editor_property('address_y',u.TextureAddress.TA_WRAP)
assert u.EditorAssetLibrary.save_loaded_asset(texture)
tex=m.expr(mat,u.MaterialExpressionTextureObject,texture=texture)
pos=m.expr(mat,u.MaterialExpressionWorldPosition)
normal=m.expr(mat,u.MaterialExpressionVertexNormalWS)
code='''float3 w=pow(abs(N),8);w/=max(dot(w,1),.001);
float3 p=P/200.0;
float3 tex=Texture2DSample(Tex,TexSampler,p.yz).rgb*w.x+Texture2DSample(Tex,TexSampler,p.xz).rgb*w.y+Texture2DSample(Tex,TexSampler,p.xy).rgb*w.z;
float2 uv=abs(N.z)>.5?P.xy:(abs(N.x)>abs(N.y)?P.yz:P.xz);
'''
code+=noise('macro','uv/70.0')+noise('chips','uv/5.5')+noise('grain','uv/.25')+noise('paintchip','uv/1.0')
code+=mask
code+='''
float office=step(1500,P.x)*step(P.x,2215)*step(-2815,P.y)*step(P.y,-2035);
float zone=corridor*(1-office);
float paintLoss=saturate(smoothstep(.65,.71,paintchip+grain*.10)*.92);
float lower=(1-smoothstep(107.2,108.2,P.z))*zone;
float3 concrete=tex*float3(.97,1.0,1.015);
float3 charcoal=float3(.065,.071,.074)*lerp(.88,1.12,macro);
float scuff=smoothstep(.64,.67,chips+grain*.12)*smoothstep(.48,.65,macro)*.85;
float3 lowerColor=lerp(charcoal,concrete,scuff);
float3 col=lerp(concrete,lowerColor,lower);
float paint=band*zone*(1-paintLoss);
float3 ochre=float3(.34,.205,.032)*lerp(.85,1.04,macro);
float rough=lerp(.64+grain*.14,.38+grain*.16,lower);
return float4(lerp(col,ochre,paint),lerp(rough,.54+grain*.13,paint));
'''
out=custom(code,u.CustomMaterialOutputType.CMOT_FLOAT4)
rgb=m.expr(mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True);m.link(out,'',rgb,'')
rough=m.expr(mat,u.MaterialExpressionComponentMask,a=True);m.link(out,'',rough,'')
m.output(rgb,mat,u.MaterialProperty.MP_BASE_COLOR);m.output(rough,mat,u.MaterialProperty.MP_ROUGHNESS)
m.output(m.scalar(mat,0),mat,u.MaterialProperty.MP_METALLIC)
# World-projected fine relief from the source image, no old streaked normal map.
code='''float3 a=abs(N);
float2 uv=a.z>.5?P.xy/200.0:(a.x>a.y?P.yz/200.0:P.xz/200.0);
float2 e=float2(1.0/2048.0,0);
float3 lum=float3(.299,.587,.114);
float du=dot(Texture2DSample(Tex,TexSampler,uv+e).rgb-Texture2DSample(Tex,TexSampler,uv-e).rgb,lum);
float dv=dot(Texture2DSample(Tex,TexSampler,uv+e.yx).rgb-Texture2DSample(Tex,TexSampler,uv-e.yx).rgb,lum);
float3 grad=a.z>.5?float3(du,dv,0):(a.x>a.y?float3(0,du,dv):float3(du,0,dv));
grad-=N*dot(grad,N);
return normalize(N-grad*3.2);'''
n=custom(code,u.CustomMaterialOutputType.CMOT_FLOAT3)
m.output(n,mat,u.MaterialProperty.MP_NORMAL);m.prop(mat,'tangent_space_normal',False)
M.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat)
(ROOT/'Saved/reference_wall_finish_report.json').write_text(json.dumps(dict(backup=str(backup),map_changed=False,texture='Reference_PrisonConcrete_v3.png',lower_paint_top_cm=108,stripe_center_cm=120),indent=2))
u.log('GLIST_REFERENCE_WALL_FINISH_READY')
