"""Match mess hall signage to the dark wall paint and fix shared-wall outside faces."""
import unreal as u,json,re,shutil,datetime,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'Scripts'))
import import_layout as h
M=u.MaterialEditingLibrary;A=u.EditorAssetLibrary;ed=u.get_editor_subsystem(u.EditorActorSubsystem)
# Preserve all live owner edits first, then back up the exact saved scene.
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
backup=root/'Saved/Backups'/('mess_hall_finishes_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
asset_files=['Content/Prison/Materials/M_ShowerWalls_OwnerTiles.uasset','Content/Prison/Materials/M_Lounge_SharedShowerConcrete.uasset','Content/Prison/Props/main_cameras/text/vilka_mat.uasset','Content/Prison/Props/main_cameras/text/mess_mat.uasset']
for f in asset_files:
 if (root/f).exists():shutil.copy2(root/f,backup/Path(f).name)
def snapshot():
 result={}
 for a in ed.get_all_level_actors():
  p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
  result[a.get_name()]=[[round(float(v),5) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],[(c.get_name(),c.static_mesh.get_path_name() if c.static_mesh else None) for c in a.get_components_by_class(u.StaticMeshComponent)]]
 return result
before=snapshot();walls=[]
for name in ['M_ShowerWalls_OwnerTiles','M_Lounge_SharedShowerConcrete']:
 mat=u.load_asset('/Game/Prison/Materials/'+name);assert mat
 count=0
 for n in M.get_material_expressions(mat):
  if not isinstance(n,u.MaterialExpressionCustom):continue
  code=n.get_editor_property('code')
  if 'uv=lerp(plainUV,uv,painted);' not in code:continue
  assert 'dot(N,ShowerFacing.xyz)' in code
  code=code.replace('float shower=step(-.1,dot(N,ShowerFacing.xyz));','float shower=step(.5,dot(N,ShowerFacing.xyz));')
  code,num=re.subn(r'float painted=[^;]+;', 'float painted=step(abs(N.z),.5);',code);assert num==1
  n.set_editor_property('code',code);count+=1
 assert count==2,count
 M.recompile_material(mat);assert A.save_loaded_asset(mat);walls.append(name)
# A dedicated decal parent only for the two mess-hall markings. Number decals keep their parent.
path='/Game/Prison/Materials/M_MessHall_WornDarkPaint'
mat=u.load_asset(path) if A.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset('M_MessHall_WornDarkPaint','/Game/Prison/Materials',u.Material,u.MaterialFactoryNew());assert mat
M.delete_all_material_expressions(mat)
mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
mat.set_editor_property('material_domain',u.MaterialDomain.MD_DEFERRED_DECAL)
shape=h.expr(mat,u.MaterialExpressionTextureSampleParameter2D,parameter_name='CellTexture',texture=u.load_asset('/Game/Prison/Props/main_cameras/text/вилка'))
paint=h.expr(mat,u.MaterialExpressionTextureObject,texture=u.load_asset('/Game/Prison/Textures/PrisonWall_OwnerReference_v4'))
pos=h.expr(mat,u.MaterialExpressionWorldPosition)
color=h.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT4)
inputs=[]
for name in ['P','Paint']:
 i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
color.set_editor_property('inputs',inputs)
color.set_editor_property('code','''
// Sample just the charcoal coating from the existing wall photograph, never the yellow band.
float2 uv=float2(P.y/424.8,.66+frac(P.z/150.0)*.32);
float3 c=Texture2DSample(Paint,PaintSampler,uv).rgb;
float l=dot(c,float3(.299,.587,.114));
return float4(c,clamp(.60+(l-.18)*.16,.58,.76));
''')
h.link(pos,'',color,'P');h.link(paint,'',color,'Paint')
rgb=h.expr(mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True,a=False);h.link(color,'',rgb,'');h.output(rgb,mat,u.MaterialProperty.MP_BASE_COLOR)
rough=h.expr(mat,u.MaterialExpressionComponentMask,r=False,g=False,b=False,a=True);h.link(color,'',rough,'');h.output(rough,mat,u.MaterialProperty.MP_ROUGHNESS)
opacity=h.expr(mat,u.MaterialExpressionScalarParameter,parameter_name='DecalOpacity',default_value=1.)
mul=h.expr(mat,u.MaterialExpressionMultiply);h.link(shape,'A',mul,'A');h.link(opacity,'',mul,'B');h.output(mul,mat,u.MaterialProperty.MP_OPACITY)
M.recompile_material(mat);assert A.save_loaded_asset(mat)
updated=[]
for name in ['vilka_mat','mess_mat']:
 mi=u.load_asset('/Game/Prison/Props/main_cameras/text/'+name);assert isinstance(mi,u.MaterialInstanceConstant)
 tex=M.get_material_instance_texture_parameter_value(mi,'CellTexture');assert tex
 M.set_material_instance_parent(mi,mat);M.set_material_instance_texture_parameter_value(mi,'CellTexture',tex)
 M.update_material_instance(mi);assert A.save_loaded_asset(mi);updated.append(dict(instance=name,texture=tex.get_path_name()))
assert snapshot()==before,'Geometry or transforms changed'
u.EditorLevelLibrary.editor_invalidate_viewports()
(root/'Saved/mess_hall_finishes_report.json').write_text(json.dumps(dict(backup=str(backup),walls=walls,signs=updated,actors_preserved=len(before),geometry_unchanged=True,source_texture='/Game/Prison/Textures/PrisonWall_OwnerReference_v4'),indent=2))
u.log('GLIST_MESS_HALL_FINISHES_READY')

