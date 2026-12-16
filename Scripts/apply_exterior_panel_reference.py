"""Apply the owner's concrete photo to existing exterior slots and roof upper/side faces.
Geometry, existing UVs, transforms, openings, yard assets and interior references survive.
"""
import unreal as u,json,datetime,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];SOURCE=ROOT/'SourceAssets/BuildingEnvelope';BASE='/Game/Prison/BuildingEnvelope/PanelFinish'
A=u.EditorAssetLibrary;AT=u.AssetToolsHelpers.get_asset_tools();M=u.MaterialEditingLibrary;E=u.get_editor_subsystem(u.EditorActorSubsystem)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
def snapshot(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),hidden=bool(a.get_editor_property('hidden')),components=[dict(name=c.get_name(),mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
allactors=list(E.get_all_level_actors());before={a.get_path_name():snapshot(a) for a in allactors}
actors={a.get_name():a for a in allactors if a.get_path_name().startswith('/Game/Maps/PrisonLayout.PrisonLayout:PersistentLevel.')}
backup=ROOT/'Saved/Backups'/('ExteriorPanelPhoto_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap');(backup/'actors.json').write_text(json.dumps(before,indent=2))
def expr(mat,cls,**kwargs):
 n=M.create_material_expression(mat,cls)
 for k,v in kwargs.items():n.set_editor_property(k,v)
 return n
def link(a,out,b,inp):assert M.connect_material_expressions(a,out,b,inp)
def custom(mat,code,kind,inputs):
 n=expr(mat,u.MaterialExpressionCustom,code=code,output_type=kind);ii=[]
 for key in inputs:
  i=u.CustomInput();i.set_editor_property('input_name',key);ii.append(i)
 n.set_editor_property('inputs',ii)
 for key,obj in inputs.items():link(obj,'',n,key)
 return n
texpath=BASE+'/Textures/T_ExteriorPanelReference'
assert not A.does_asset_exist(BASE+'/Materials/MI_Exterior_ConcretePanels'),'Panel finish already exists; preserve authoring'
if not A.does_asset_exist(texpath):
 t=u.AssetImportTask();t.filename=str(SOURCE/'ExteriorPanelReference.png');t.destination_path=BASE+'/Textures';t.destination_name='T_ExteriorPanelReference';t.automated=True;t.save=True;AT.import_asset_tasks([t])
tex=u.load_asset(texpath);assert tex
tex.set_editor_property('virtual_texture_streaming',False);tex.set_editor_property('srgb',True)
tex.set_editor_property('address_x',u.TextureAddress.TA_CLAMP);tex.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
tex.set_editor_property('power_of_two_mode',u.TexturePowerOfTwoSetting.STRETCH_TO_POWER_OF_TWO)
tex.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE);tex.set_editor_property('max_texture_size',2048)
assert A.save_loaded_asset(tex)
mpath=BASE+'/Materials/M_Exterior_ConcretePanels'
mat=u.load_asset(mpath) if A.does_asset_exist(mpath) else AT.create_asset('M_Exterior_ConcretePanels',BASE+'/Materials',u.Material,u.MaterialFactoryNew());assert mat
M.delete_all_material_expressions(mat)
mat.set_editor_property('tangent_space_normal',False)
params={'PanelWidthCm':400.,'PanelHeightCm':200.,'TextureScale':1.,'JointWidthCm':.65,'JointDepthCm':.25,'ReliefCm':.4,'ColorVariation':.045,'Roughness':.86}
inputs={'P':expr(mat,u.MaterialExpressionWorldPosition),'N':expr(mat,u.MaterialExpressionVertexNormalWS),'Tex':expr(mat,u.MaterialExpressionTextureObjectParameter,parameter_name='ConcreteReference',texture=tex)}
for key,val in params.items():inputs[key]=expr(mat,u.MaterialExpressionScalarParameter,parameter_name=key,default_value=val)
inputs['ColorTint']=expr(mat,u.MaterialExpressionVectorParameter,parameter_name='ColorTint',default_value=u.LinearColor(1,1,1,1))
shared=(SOURCE/'ExteriorPanelSampling.ush').read_text()
color=custom(mat,shared+'return float4(panelSample.rgb*ColorTint,clamp(Roughness+.025*panels.Hash(floor(q)+7.),.5,.98));',u.CustomMaterialOutputType.CMOT_FLOAT4,inputs)
rgb=expr(mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True,a=False);link(color,'',rgb,'');assert M.connect_material_property(rgb,'',u.MaterialProperty.MP_BASE_COLOR)
rough=expr(mat,u.MaterialExpressionComponentMask,r=False,g=False,b=False,a=True);link(color,'',rough,'');assert M.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
normal=custom(mat,shared+'''
float eps=.35;
float hu=panels.Panel(Tex,TexSampler,q+float2(eps/W,0),dx,dy,W,H,JointWidthCm,JointDepthCm,ReliefCm,ColorVariation).a;
float lu=panels.Panel(Tex,TexSampler,q-float2(eps/W,0),dx,dy,W,H,JointWidthCm,JointDepthCm,ReliefCm,ColorVariation).a;
float hv=panels.Panel(Tex,TexSampler,q+float2(0,eps/H),dx,dy,W,H,JointWidthCm,JointDepthCm,ReliefCm,ColorVariation).a;
float lv=panels.Panel(Tex,TexSampler,q-float2(0,eps/H),dx,dy,W,H,JointWidthCm,JointDepthCm,ReliefCm,ColorVariation).a;
return normalize(N-U*((hu-lu)/(2*eps))-V*((hv-lv)/(2*eps)));
''',u.CustomMaterialOutputType.CMOT_FLOAT3,inputs)
assert M.connect_material_property(normal,'',u.MaterialProperty.MP_NORMAL)
for prop,val in [(u.MaterialProperty.MP_METALLIC,0.),(u.MaterialProperty.MP_SPECULAR,.25)]:assert M.connect_material_property(expr(mat,u.MaterialExpressionConstant,r=val),'',prop)
M.recompile_material(mat);assert A.save_loaded_asset(mat)
mi=AT.create_asset('MI_Exterior_ConcretePanels',BASE+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());assert mi
M.set_material_instance_parent(mi,mat)
M.update_material_instance(mi)
for key,val in params.items():
 M.set_material_instance_scalar_parameter_value(mi,key,val)
 assert abs(M.get_material_instance_scalar_parameter_value(mi,key)-val)<.0001,(key,'Parameter unavailable')
M.set_material_instance_vector_parameter_value(mi,'ColorTint',u.LinearColor(1,1,1,1));M.update_material_instance(mi);assert A.save_loaded_asset(mi)
report=dict(backup=str(backup),instance=mi.get_path_name(),master=mat.get_path_name(),texture=tex.get_path_name(),parameters=params,walls=[],roofs=[],preserved_objects=0)
old='/Game/Prison/BuildingEnvelope/Materials/M_Exterior_MatteConcrete.M_Exterior_MatteConcrete'
for a in actors.values():
 for c in a.get_components_by_class(u.StaticMeshComponent):
  for i,m in enumerate(c.get_materials()):
   if m and m.get_path_name()==old:
    c.modify();c.set_material(i,mi);report['walls'].append(dict(path=a.get_path_name(),component=c.get_name(),slot=i))
plan=json.loads((SOURCE/'RoofAlignmentPlan.json').read_text())
for name in plan['roofs']:
 a=actors[name];c=a.get_component_by_class(u.StaticMeshComponent);source=c.static_mesh;materials=list(c.get_materials());assert len(materials)==1
 dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(source,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 u.GeometryScript_Materials.enable_material_i_ds(dm);outer=0;underside=0
 for tid in range(u.GeometryScript_MeshQueries.get_num_triangle_i_ds(dm)):
  n,valid=u.GeometryScript_MeshQueries.get_triangle_face_normal(dm,tid)
  if not valid:continue
  if n.z<-.01:underside+=1;continue
  _,valid=u.GeometryScript_Materials.set_triangle_material_id(dm,tid,1,True);assert valid;outer+=1
 assert underside>0 and outer>0,(name,underside,outer)
 path=BASE+'/Meshes/SM_PaneledRoof_'+name;assert not A.does_asset_exist(path)
 mesh=A.duplicate_asset(source.get_path_name(),path);opts=u.GeometryScriptCopyMeshToAssetOptions();opts.set_editor_property('replace_materials',True);opts.set_editor_property('new_materials',materials+[mi])
 _,out=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,mesh,opts,u.GeometryScriptMeshWriteLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS;assert A.save_loaded_asset(mesh)
 c.modify();c.set_static_mesh(mesh);c.set_material(0,materials[0]);c.set_material(1,mi)
 report['roofs'].append(dict(path=a.get_path_name(),component=c.get_name(),original_mesh=source.get_path_name(),mesh=path,underside_material=materials[0].get_path_name(),underside_triangles=underside,exterior_triangles=outer))
assert len(report['walls'])==54 and len(report['roofs'])==7,(len(report['walls']),len(report['roofs']))
changed={r['path'] for r in report['walls']+report['roofs']};after={a.get_path_name():snapshot(a) for a in E.get_all_level_actors()}
assert set(before)==set(after)
for path,snap in before.items():
 if path not in changed:assert after[path]==snap,('Unrelated owner object changed',path);report['preserved_objects']+=1
 else:
  for field in ['label','location','rotation','scale','hidden']:assert after[path][field]==snap[field],(path,field)
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout')
dest=ROOT/'Saved/ExteriorPanelFinish';dest.mkdir(parents=True,exist_ok=True);(dest/'applied.json').write_text(json.dumps(report,indent=2))
u.log('EXTERIOR_PANELS_APPLIED '+json.dumps(dict(walls=len(report['walls']),roofs=7,panel_cm=[400,200],preserved=report['preserved_objects'])))
