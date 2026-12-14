"""Import the owner's reference and isolate UI lettering in a UI shader, leaving the game background live."""
import unreal as u,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'Scripts'));import import_layout as h
A=u.EditorAssetLibrary;M=u.MaterialEditingLibrary
assert not A.does_asset_exist('/Game/Prison/UI/M_PauseReferenceGraphics'), 'Pause artwork already exists; do not overwrite it.'
task=u.AssetImportTask();task.filename=str(root/'SourceAssets/UI/PauseMenuReference.png');task.destination_path='/Game/Prison/UI';task.destination_name='T_PauseMenuReference';task.automated=True;task.save=True
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
t=u.load_asset('/Game/Prison/UI/T_PauseMenuReference');assert t
t.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_UI);t.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON);t.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS);t.set_editor_property('never_stream',True)
assert A.save_loaded_asset(t)
path='/Game/Prison/UI/M_PauseReferenceGraphics'
assert not A.does_asset_exist(path)
mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_PauseReferenceGraphics','/Game/Prison/UI',u.Material,u.MaterialFactoryNew());assert mat
mat.set_editor_property('material_domain',u.MaterialDomain.MD_UI);mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
tex=h.expr(mat,u.MaterialExpressionTextureObjectParameter,parameter_name='Atlas',texture=t)
uv=h.expr(mat,u.MaterialExpressionTextureCoordinate)
rect=h.expr(mat,u.MaterialExpressionVectorParameter,parameter_name='Rect',default_value=u.LinearColor(0,0,1,1))
tint=h.expr(mat,u.MaterialExpressionVectorParameter,parameter_name='Ink',default_value=u.LinearColor(.48,.46,.41,1))
mode=h.expr(mat,u.MaterialExpressionScalarParameter,parameter_name='Mode',default_value=0.)
custom=h.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT4)
ins=[]
for key in ['Atlas','UV','Rect','Ink','Mode']:
 i=u.CustomInput();i.set_editor_property('input_name',key);ins.append(i)
custom.set_editor_property('inputs',ins)
custom.set_editor_property('code','''float2 q=UV;
if(Mode>1.5 && Mode<2.5)q.x=.30+.70*q.x;
float3 src=Texture2DSample(Atlas,AtlasSampler,Rect.xy+q*Rect.zw).rgb;
float l=dot(src,float3(.299,.587,.114));
if(Mode>1.5 && Mode<2.5)return float4(src,(1-smoothstep(.25,1.0,UV.x))*Ink.a);
float a=Mode>.5&&Mode<1.5?1-smoothstep(.008,.11,l):smoothstep(.03,.24,l);
if(Mode>2.5){a=smoothstep(.025,.20,l);if(UV.y<.065)a=.35;else if(UV.y<.36||UV.x>.65)a=0;}
return float4(Ink.rgb,a*Ink.a);''')
for obj,key in [(tex,'Atlas'),(uv,'UV'),(rect,'Rect'),(tint,'Ink')]:h.link(obj,'RGBA' if key in ['Rect','Ink'] else '',custom,key)
h.link(mode,'',custom,'Mode')
rgb=h.expr(mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True);alpha=h.expr(mat,u.MaterialExpressionComponentMask,r=False,g=False,b=False,a=True)
h.link(custom,'',rgb,'');h.link(custom,'',alpha,'')
h.output(rgb,mat,u.MaterialProperty.MP_EMISSIVE_COLOR);h.output(alpha,mat,u.MaterialProperty.MP_OPACITY)
M.recompile_material(mat);assert A.save_loaded_asset(mat)
