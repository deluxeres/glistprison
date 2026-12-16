"""Import only new exterior assets. Never edits PrisonLayout or existing materials."""
import unreal as u,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'));import import_layout as h
A=u.EditorAssetLibrary;AT=u.AssetToolsHelpers.get_asset_tools();SM=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);M=u.MaterialEditingLibrary
BASE='/Game/Prison/Exterior';SOURCE=ROOT/'SourceAssets/Exterior'
def log(t):u.log('EXTERIOR_ASSETS '+t)
def texture(path,name,normal=False,linear=False):
 dest=BASE+'/Textures/'+name
 if A.does_asset_exist(dest):return u.load_asset(dest)
 t=u.AssetImportTask();t.filename=str(path);t.destination_path=BASE+'/Textures';t.destination_name=name;t.automated=True;t.save=True;AT.import_asset_tasks([t]);o=u.load_asset(dest);assert o,dest
 if normal:o.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_NORMALMAP)
 if normal or linear:o.set_editor_property('srgb',False)
 A.save_loaded_asset(o);return o
assets={}
for path in sorted((SOURCE/'Prepared').glob('*.glb')):
 dest=BASE+'/Foliage/'+path.stem
 paths=A.list_assets(dest,recursive=True,include_folder=False) if A.does_directory_exist(dest) else []
 meshes=[u.load_asset(p) for p in paths if A.find_asset_data(p).asset_class_path.asset_name=='StaticMesh']
 if not meshes:
  t=u.AssetImportTask();t.filename=str(path);t.destination_path=dest;t.destination_name=path.stem;t.automated=True;t.save=True;AT.import_asset_tasks([t]);paths=A.list_assets(dest,recursive=True,include_folder=False)
  meshes=[u.load_asset(p) for p in paths if A.find_asset_data(p).asset_class_path.asset_name=='StaticMesh']
 assert len(meshes)==1,(path,meshes)
 mesh=meshes[0]
 assert u.GlistExteriorBuilder.configure_forest_mesh(mesh),path
 for slot in mesh.get_editor_property('static_materials'):
  mat=slot.material_interface
  if isinstance(mat,u.MaterialInstanceConstant) and 'MI_Default_Blend_DS' in mat.get_editor_property('parent').get_path_name():
   M.set_material_instance_parent(mat,u.load_asset('/InterchangeAssets/gltf/MaterialInstances/MI_Default_Mask_DS'))
   M.update_material_instance(mat);A.save_loaded_asset(mat)
  if isinstance(mat,u.Material):
   if 'Grass' in path.stem or 'fern' in path.stem or mat.get_editor_property('blend_mode')==u.BlendMode.BLEND_MASKED:mat.set_editor_property('two_sided',True)
   M.recompile_material(mat);A.save_loaded_asset(mat)
 A.save_loaded_asset(mesh);assets[path.stem]=mesh.get_path_name();log('LOD mesh '+path.stem)
# Real PBR ground sources, with world-space UVs shared between all new surfaces.
tex={}
for asset in ['forest_ground_04','gravel_ground_01','worn_asphalt']:
 folder=SOURCE/'PolyHaven'/asset
 for key in ['diff','nor_dx']:
  p=next(folder.glob('*_'+key+'.*'));tex[asset+'_'+key]=texture(p,'T_'+asset+'_'+key,normal=key=='nor_dx')
def make_surface(name,kind):
 path=BASE+'/Materials/'+name
 if A.does_asset_exist(path):return u.load_asset(path)
 mat=AT.create_asset(name,BASE+'/Materials',u.Material,u.MaterialFactoryNew());assert mat
 pos=h.expr(mat,u.MaterialExpressionWorldPosition)
 custom=h.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT4)
 inputs=[]
 for key in ['P','Soil','Gravel','Asphalt']:
  i=u.CustomInput();i.set_editor_property('input_name',key);inputs.append(i)
 custom.set_editor_property('inputs',inputs)
 h.link(pos,'',custom,'P')
 for key,source in [('Soil','forest_ground_04_diff'),('Gravel','gravel_ground_01_diff'),('Asphalt','worn_asphalt_diff')]:
  obj=h.expr(mat,u.MaterialExpressionTextureObjectParameter,parameter_name=key,texture=tex[source]);h.link(obj,'',custom,key)
 common='''float2 uv=P.xy/450.;
float macro=.88+.08*sin(P.x/2100.)*sin(P.y/1800.)+.04*sin((P.x+P.y)/750.);
float2 q=uv*.731+float2(13.27,5.61);
float blend=.5+.3*sin(P.x/1400.+sin(P.y/1900.));
float3 soil=lerp(Texture2DSample(Soil,SoilSampler,uv).rgb,Texture2DSample(Soil,SoilSampler,q).rgb,blend);
float3 gravel=lerp(Texture2DSample(Gravel,GravelSampler,uv).rgb,Texture2DSample(Gravel,GravelSampler,q).rgb,blend);
'''
 if kind=='ground':code=common+'''float d=max(abs(P.x+346.)-3178.,abs(P.y+293.25)-2536.75);
float woodland=smoothstep(3200.,5800.,d);
float3 c=lerp(gravel*.60,soil*.78,.30+.65*woodland);
return float4(c*macro,.86+.10*blend);'''
 elif kind=='gravel':code=common+'return float4(gravel*.60*macro,.93);'
 else:code=common+'''float3 asphalt=Texture2DSample(Asphalt,AsphaltSampler,P.xy/380.).rgb;
return float4(asphalt*.66*macro,.73+.18*blend);'''
 custom.set_editor_property('code',code)
 rgb=h.expr(mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True,a=False);alpha=h.expr(mat,u.MaterialExpressionComponentMask,r=False,g=False,b=False,a=True)
 h.link(custom,'',rgb,'');h.link(custom,'',alpha,'');h.output(rgb,mat,u.MaterialProperty.MP_BASE_COLOR);h.output(alpha,mat,u.MaterialProperty.MP_ROUGHNESS)
 uv=h.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT2);ci=u.CustomInput();ci.set_editor_property('input_name','P');uv.set_editor_property('inputs',[ci]);uv.set_editor_property('code','return P.xy/450.;');h.link(pos,'',uv,'P')
 nor=h.expr(mat,u.MaterialExpressionTextureSample,texture=tex[('worn_asphalt' if kind=='road' else 'gravel_ground_01' if kind=='gravel' else 'forest_ground_04')+'_nor_dx'],sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
 h.link(uv,'',nor,'UVs');h.output(nor,mat,u.MaterialProperty.MP_NORMAL)
 spec=h.expr(mat,u.MaterialExpressionConstant,r=.25);h.output(spec,mat,u.MaterialProperty.MP_SPECULAR)
 M.recompile_material(mat);assert A.save_loaded_asset(mat);return mat
for name,kind in [('M_ForestGround','ground'),('M_GravelShoulder','gravel'),('M_WornAsphalt','road')]:make_surface(name,kind)
for path in (SOURCE/'Layout').glob('*.obj'):
 name='SM_'+path.stem;dest=BASE+'/Roads/'+name
 mesh=u.load_asset(dest) if A.does_asset_exist(dest) else None
 if not mesh:
  task=u.AssetImportTask();task.filename=str(path);task.destination_path=BASE+'/Roads';task.destination_name=name;task.automated=True;task.save=True
  opt=u.FbxImportUI();opt.import_mesh=True;opt.import_materials=False;opt.import_textures=False;opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
  opt.static_mesh_import_data.import_uniform_scale=100.;opt.static_mesh_import_data.convert_scene=False;opt.static_mesh_import_data.convert_scene_unit=False;task.options=opt
  AT.import_asset_tasks([task]);mesh=u.load_asset(dest)
 assert mesh,dest
 SM.set_generate_lightmap_uv(mesh,False) if hasattr(SM,'set_generate_lightmap_uv') else None
 mesh.set_material(0,u.load_asset(BASE+'/Materials/'+('M_WornAsphalt' if 'Road' in path.stem else 'M_GravelShoulder')))
 A.save_loaded_asset(mesh);assets[name]=mesh.get_path_name();log('Road bounds '+name+' '+str(mesh.get_bounding_box()))
(SOURCE/'Prepared/unreal_assets.json').write_text(json.dumps(assets,indent=2));log('DONE '+str(len(assets)))
