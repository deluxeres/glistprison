"""Use a plain brushed-metal region of the existing hood's PBR atlas on its extension."""
import unreal as u,json,shutil,datetime,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'Scripts'));import import_layout as h
A=u.EditorAssetLibrary;M=u.MaterialEditingLibrary;ed=u.get_editor_subsystem(u.EditorActorSubsystem)
assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.')
backup=root/'Saved/Backups'/('hood_extension_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout_before_save.umap')
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
actors={a.get_name():a for a in ed.get_all_level_actors()}
targets=[actors[n] for n in ['StaticMeshActor_2576','StaticMeshActor_2578']]
assert [a.get_actor_label() for a in targets]==['Box10','Box11']
before={a.get_name():str(a.get_actor_transform()) for a in actors.values()}
path='/Game/Prison/Materials/M_KitchenHood_ExtensionMetal'
assert not A.does_asset_exist(path),'Already created; inspect before rerunning'
mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_KitchenHood_ExtensionMetal','/Game/Prison/Materials',u.Material,u.MaterialFactoryNew());assert mat
p=h.expr(mat,u.MaterialExpressionWorldPosition);n=h.expr(mat,u.MaterialExpressionVertexNormalWS)
uv=h.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT2)
inputs=[]
for key in ['P','N']:
 i=u.CustomInput();i.set_editor_property('input_name',key);inputs.append(i)
uv.set_editor_property('inputs',inputs)
uv.set_editor_property('code','''float horizontal=abs(N.x)>abs(N.y)?P.y:P.x;
float2 q=float2(frac((horizontal-1400)/140.0),saturate((458-P.z)/140.0));
if(abs(N.z)>.5)q=float2(frac((P.y-1400)/140.0),frac((P.x-2100)/140.0));
return float2(.58,.218)+q*float2(.12,.12);''')
h.link(p,'',uv,'P');h.link(n,'',uv,'N')
prefix='/Game/Prison/Props/kitchen/Meshy_AI_Industrial_Kitchen_Hood_20261212_texture/Textures/Meshy_AI_Industrial_Kitchen_Hood_20261212_texture_texture_'
color=h.expr(mat,u.MaterialExpressionTextureSample,texture=u.load_asset(prefix+'0'))
orm=h.expr(mat,u.MaterialExpressionTextureSample,texture=u.load_asset(prefix+'1'),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
normal=h.expr(mat,u.MaterialExpressionTextureSample,texture=u.load_asset(prefix+'2'),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
for sample in [color,orm,normal]:h.link(uv,'',sample,'UVs')
M.connect_material_property(color,'RGB',u.MaterialProperty.MP_BASE_COLOR)
M.connect_material_property(orm,'G',u.MaterialProperty.MP_ROUGHNESS)
M.connect_material_property(orm,'B',u.MaterialProperty.MP_METALLIC)
# Construct the same world-space frame used by the projection, independent of box UVs.
normal_ws=h.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
ni=[]
for key in ['N','Bump']:
 i=u.CustomInput();i.set_editor_property('input_name',key);ni.append(i)
normal_ws.set_editor_property('inputs',ni)
normal_ws.set_editor_property('code','''float3 T=abs(N.z)>.5?float3(0,1,0):(abs(N.x)>abs(N.y)?float3(0,1,0):float3(1,0,0));
float3 V=abs(N.z)>.5?float3(1,0,0):float3(0,0,-1);
return normalize(N*Bump.z+T*Bump.x+V*Bump.y);''')
h.link(n,'',normal_ws,'N');h.link(normal,'RGB',normal_ws,'Bump');h.output(normal_ws,mat,u.MaterialProperty.MP_NORMAL)
mat.set_editor_property('tangent_space_normal',False)
M.recompile_material(mat);assert A.save_loaded_asset(mat)
changed=[]
with u.ScopedEditorTransaction('Metal finish on kitchen hood extension'):
 for a in targets:
  a.modify()
  for c in a.get_components_by_class(u.StaticMeshComponent):
   c.modify()
   for i in range(c.get_num_materials()):
    changed.append(dict(actor=a.get_name(),slot=i,old=str(c.get_material(i))));c.set_material(i,mat)
assert before=={a.get_name():str(a.get_actor_transform()) for a in ed.get_all_level_actors()}
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.EditorLevelLibrary.editor_invalidate_viewports()
(root/'Saved/hood_extension_applied.json').write_text(json.dumps(dict(backup=str(backup),changed=changed,material=path,original_textures_reused=True,transforms_preserved=True,level_saved=True),indent=2))
