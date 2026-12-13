"""Hang the supplied framed portrait centered over the lounge sofa."""
import datetime,shutil
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
E=u.get_editor_subsystem(u.EditorActorSubsystem);W=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.'),'Open PrisonLayout first.'
assert not W.get_game_world(),'Stop Play first.'
preview=globals().get('PORTRAIT_PREVIEW_ONLY',False)
actors=E.get_all_level_actors()
sofas=[]
for a in actors:
 p=a.get_actor_location()
 if -2920<p.x<-1480 and -2220<p.y<320 and any(c.static_mesh and ('Forgotten_Comfort' in c.static_mesh.get_name() or 'ForgottenComfort' in c.static_mesh.get_name()) for c in a.get_components_by_class(u.StaticMeshComponent)):sofas.append(a)
assert len(sofas)==1,'Expected the lounge sofa, found '+str(len(sofas))
sofa=sofas[0];center,extent=sofa.get_actor_bounds(False)
assert center.x>-1900,'Sofa has moved to a different wall; portrait position needs checking.'
width=110.0;height=165.0;depth=3.0
position=u.Vector(-1516.5,center.y,max(250.0,center.z+extent.z+height/2+40))
assert position.z+height/2<440,'Not enough space above sofa.'
backup=root/'Saved/Backups'/('lounge_portrait_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
A=u.EditorAssetLibrary;M=u.MaterialEditingLibrary;assets=u.AssetToolsHelpers.get_asset_tools()
texture_path='/Game/Prison/Textures/Lounge_KennedyPortrait'
texture=u.load_asset(texture_path) if A.does_asset_exist(texture_path) else None
if not texture:
 task=u.AssetImportTask();task.filename=str(root/'SourceAssets/Lounge_KennedyPortrait.png');task.destination_path='/Game/Prison/Textures';task.destination_name='Lounge_KennedyPortrait';task.automated=True;task.save=not preview
 assets.import_asset_tasks([task]);texture=u.load_asset(texture_path)
assert texture
texture.set_editor_property('srgb',True)
texture.set_editor_property('address_x',u.TextureAddress.TA_CLAMP);texture.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
texture.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_BC7)
path='/Game/Prison/Materials/M_Lounge_FramedPortrait'
mat=u.load_asset(path) if A.does_asset_exist(path) else assets.create_asset('M_Lounge_FramedPortrait','/Game/Prison/Materials',u.Material,u.MaterialFactoryNew())
M.delete_all_material_expressions(mat)
def expr(cls,**properties):
 n=M.create_material_expression(mat,cls)
 for k,v in properties.items():n.set_editor_property(k,v)
 return n
def link(a,out,b,pin):assert M.connect_material_expressions(a,out,b,pin)
node=expr(u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
inputs=[]
for key in ('P','A','N','Tex'):
 inp=u.CustomInput();inp.set_editor_property('input_name',key);inputs.append(inp)
node.set_editor_property('inputs',inputs)
node.set_editor_property('code','''
float2 uv=float2((P.y-A.y)/110.0+.5,.5-(P.z-A.z)/165.0);
float3 picture=Texture2DSample(Tex,TexSampler,uv).rgb;
float front=step(.5,-N.x);
return lerp(float3(.055,.032,.016),picture,front);
''')
link(expr(u.MaterialExpressionWorldPosition),'',node,'P')
link(expr(u.MaterialExpressionActorPositionWS),'',node,'A')
link(expr(u.MaterialExpressionVertexNormalWS),'',node,'N')
link(expr(u.MaterialExpressionTextureObject,texture=texture),'',node,'Tex')
M.connect_material_property(node,'',u.MaterialProperty.MP_BASE_COLOR)
M.connect_material_property(expr(u.MaterialExpressionConstant,r=.85),'',u.MaterialProperty.MP_ROUGHNESS)
M.connect_material_property(expr(u.MaterialExpressionConstant,r=.25),'',u.MaterialProperty.MP_SPECULAR)
M.recompile_material(mat)
if not preview:
 assert A.save_loaded_asset(texture);assert A.save_loaded_asset(mat)
label='Lounge | Framed portrait above sofa'
existing=[a for a in actors if a.get_actor_label()==label]
assert len(existing)<=1
cube=u.load_asset('/Engine/BasicShapes/Cube');assert cube
with u.ScopedEditorTransaction('Hang framed portrait over lounge sofa'):
 a=existing[0] if existing else E.spawn_actor_from_class(u.StaticMeshActor,position)
 a.modify();a.set_actor_label(label);a.set_folder_path('Prison/Lounge/Decor')
 a.set_actor_location(position,False,True);a.set_actor_rotation(u.Rotator(),False)
 a.set_actor_scale3d(u.Vector(depth/100,width/100,height/100))
 c=a.static_mesh_component;c.modify();c.set_static_mesh(cube);c.set_material(0,mat)
 c.set_collision_profile_name('NoCollision');c.set_editor_property('cast_shadow',True)
 a.set_actor_hidden_in_game(False)
if not preview:assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('LOUNGE_PORTRAIT_READY: 110 x 165 cm, framed supplied portrait centered over sofa, non-emissive material.')
