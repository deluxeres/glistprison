"""Apply the owner's photograph directly, without generated paint masks."""
import unreal as u,sys,shutil,datetime,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
import import_layout as m
M=u.MaterialEditingLibrary
mat=u.load_asset('/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded')
assert mat
backup=ROOT/'Saved/Backups'/('owner_wall_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
for f in ['Content/Maps/PrisonLayout.umap','Content/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded.uasset']:
    shutil.copy2(ROOT/f,backup/Path(f).name)
old=next(n.get_editor_property('code') for n in M.get_material_expressions(mat) if isinstance(n,u.MaterialExpressionCustom) and 'float hall=' in n.get_editor_property('code'))
mask=old[old.index('float hall='):old.index('float band=')]
mat.modify();M.delete_all_material_expressions(mat)
texture=m.texture('PrisonWall_OwnerReference_v4.png')
texture.set_editor_property('address_x',u.TextureAddress.TA_MIRROR)
texture.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
assert u.EditorAssetLibrary.save_loaded_asset(texture)
tex=m.expr(mat,u.MaterialExpressionTextureObject,texture=texture)
p=m.expr(mat,u.MaterialExpressionWorldPosition)
n=m.expr(mat,u.MaterialExpressionVertexNormalWS)
uvcode=mask+'''
float office=step(1500,P.x)*step(P.x,2215)*step(-2815,P.y)*step(P.y,-2035);
float painted=corridor*(1-office);
float horizontal=abs(N.x)>abs(N.y)?P.y:P.x;
float v=1.0-P.z/283.2;
// Extend only the upper concrete above the photograph's physical height.
if(P.z>150) v=.47034-(P.z-150)*(.45/306.0);
float2 uv=float2(horizontal/424.8,v);
float2 plainUV=float2(horizontal/424.8,.06+frac((456-P.z)/400.0)*.40);
uv=lerp(plainUV,uv,painted);
if(abs(N.z)>.5)uv=float2(P.x/424.8,.04+frac(P.y/400.0)*.42);
'''
def custom(code,kind):
    node=m.expr(mat,u.MaterialExpressionCustom,output_type=kind)
    inputs=[]
    for name in ['Tex','P','N']:
        i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
    m.prop(node,'inputs',inputs);m.prop(node,'code',code)
    for obj,name in [(tex,'Tex'),(p,'P'),(n,'N')]:m.link(obj,'',node,name)
    return node
color=custom(uvcode+'''
float3 color=Texture2DSample(Tex,TexSampler,uv).rgb;
float l=dot(color,float3(.299,.587,.114));
float lower=(1-smoothstep(106,109,P.z))*painted;
float rough=saturate(lerp(.76,.60,lower)+(l-.18)*.16);
return float4(color,rough);
''',u.CustomMaterialOutputType.CMOT_FLOAT4)
rgb=m.expr(mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True);m.link(color,'',rgb,'')
rough=m.expr(mat,u.MaterialExpressionComponentMask,a=True);m.link(color,'',rough,'')
m.output(rgb,mat,u.MaterialProperty.MP_BASE_COLOR);m.output(rough,mat,u.MaterialProperty.MP_ROUGHNESS)
m.output(m.scalar(mat,0),mat,u.MaterialProperty.MP_METALLIC)
normal=custom(uvcode+'''
float2 e=float2(1.0/1536.0,1.0/1024.0);
float3 lum=float3(.299,.587,.114);
float du=dot(Texture2DSample(Tex,TexSampler,uv+float2(e.x,0)).rgb-Texture2DSample(Tex,TexSampler,uv-float2(e.x,0)).rgb,lum);
float dv=dot(Texture2DSample(Tex,TexSampler,uv+float2(0,e.y)).rgb-Texture2DSample(Tex,TexSampler,uv-float2(0,e.y)).rgb,lum);
float3 tangent=abs(N.z)>.5?float3(1,0,0):(abs(N.x)>abs(N.y)?float3(0,1,0):float3(1,0,0));
tangent=normalize(tangent-N*dot(tangent,N));
float3 vertical=abs(N.z)>.5?float3(0,1,0):float3(0,0,-1);
return normalize(N-(tangent*du+vertical*dv)*1.6);
''',u.CustomMaterialOutputType.CMOT_FLOAT3)
m.output(normal,mat,u.MaterialProperty.MP_NORMAL);m.prop(mat,'tangent_space_normal',False)
M.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat)
(ROOT/'Saved/owner_wall_texture_report.json').write_text(json.dumps(dict(backup=str(backup),source='PrisonWall_OwnerReference_v4.png',map_changed=False,generated_paint=False,stripe_center_cm=120,horizontal_span_cm=424.8),indent=2))
u.log('GLIST_OWNER_WALL_TEXTURE_APPLIED')
