"""Large neutral concrete only on vertical exterior faces; weathered bitumen on roof tops."""
import unreal as u,json,datetime,shutil,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];A=u.EditorAssetLibrary;AT=u.AssetToolsHelpers.get_asset_tools();M=u.MaterialEditingLibrary;E=u.get_editor_subsystem(u.EditorActorSubsystem)
PANEL='/Game/Prison/BuildingEnvelope/PanelFinish/Materials/MI_Exterior_ConcretePanels';BASE='/Game/Prison/BuildingEnvelope/RoofBitumen'
assert not A.does_asset_exist(BASE+'/Materials/MI_Roof_WeatheredBitumen'),'Roof correction already applied'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
def snapshot(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),hidden=bool(a.get_editor_property('hidden')),components=[dict(name=c.get_name(),mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
allactors=list(E.get_all_level_actors());before={a.get_path_name():snapshot(a) for a in allactors};actors={a.get_name():a for a in allactors if a.get_path_name().startswith('/Game/Maps/PrisonLayout.PrisonLayout:PersistentLevel.')}
existing=sorted((ROOT/'Saved/Backups').glob('NeutralConcreteBitumen_*'))
backup=existing[0] if existing else ROOT/'Saved/Backups'/('NeutralConcreteBitumen_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
if not backup.exists():
 backup.mkdir(parents=True);shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap');(backup/'actors.json').write_text(json.dumps(before,indent=2))
 for path in ['Content/Prison/BuildingEnvelope/PanelFinish/Materials/M_Exterior_ConcretePanels.uasset','Content/Prison/BuildingEnvelope/PanelFinish/Materials/MI_Exterior_ConcretePanels.uasset']:
  shutil.copy2(ROOT/path,backup/Path(path).name)
runpy.run_path(str(ROOT/'Scripts/refresh_exterior_panel_sampling.py'),run_name='__main__')
concrete=u.load_asset(PANEL);assert concrete
for k,v in {'TextureScale':.5,'ColorVariation':.025,'ReliefCm':.25}.items():
 M.set_material_instance_scalar_parameter_value(concrete,k,v);assert abs(M.get_material_instance_scalar_parameter_value(concrete,k)-v)<.0001
M.set_material_instance_vector_parameter_value(concrete,'ColorTint',u.LinearColor(1.12,1.12,1.12,1));M.update_material_instance(concrete);assert A.save_loaded_asset(concrete)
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
mpath=BASE+'/Materials/M_Roof_WeatheredBitumen';mat=u.load_asset(mpath) if A.does_asset_exist(mpath) else AT.create_asset('M_Roof_WeatheredBitumen',BASE+'/Materials',u.Material,u.MaterialFactoryNew());assert mat;M.delete_all_material_expressions(mat)
diff=u.load_asset('/Game/Prison/Exterior/Textures/T_worn_asphalt_diff');normaltex=u.load_asset('/Game/Prison/Exterior/Textures/T_worn_asphalt_nor_dx');assert diff and normaltex
assert not diff.get_editor_property('virtual_texture_streaming')
pos=expr(mat,u.MaterialExpressionWorldPosition);tex=expr(mat,u.MaterialExpressionTextureObjectParameter,parameter_name='WeatheringSource',texture=diff)
params={'MacroSizeCm':1800.,'GrainSizeCm':150.,'Roughness':.91,'NormalStrength':.1}
inp={'P':pos,'Tex':tex}
for k,v in params.items():inp[k]=expr(mat,u.MaterialExpressionScalarParameter,parameter_name=k,default_value=v)
inp['RoofTint']=expr(mat,u.MaterialExpressionVectorParameter,parameter_name='RoofTint',default_value=u.LinearColor(.15,.153,.157,1))
code='''float2 p=P.xy;
float2 r=float2(p.x*.7986-p.y*.6018,p.x*.6018+p.y*.7986);
float3 w=float3(.2126,.7152,.0722);
float a=dot(Texture2DSampleLevel(Tex,TexSampler,p/max(100.,MacroSizeCm),5.).rgb,w);
float b=dot(Texture2DSampleLevel(Tex,TexSampler,r/(max(100.,MacroSizeCm)*.617)+float2(7.31,13.87),5.).rgb,w);
float g=dot(Texture2DSample(Tex,TexSampler,p/max(25.,GrainSizeCm)).rgb,w);
float wear=saturate(.5+(a*.55+b*.45-.043)*32.);
float m=.62+.72*wear+.06*saturate(g*3.);
return float4(RoofTint*m,clamp(Roughness+.035*(1-wear),.8,.98));'''
col=custom(mat,code,u.CustomMaterialOutputType.CMOT_FLOAT4,inp)
rgb=expr(mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True,a=False);link(col,'',rgb,'');assert M.connect_material_property(rgb,'',u.MaterialProperty.MP_BASE_COLOR)
rough=expr(mat,u.MaterialExpressionComponentMask,r=False,g=False,b=False,a=True);link(col,'',rough,'');assert M.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
uv=custom(mat,'return P.xy/max(25.,GrainSizeCm);',u.CustomMaterialOutputType.CMOT_FLOAT2,{'P':pos,'GrainSizeCm':inp['GrainSizeCm']})
nt=expr(mat,u.MaterialExpressionTextureSampleParameter2D,parameter_name='GrainNormal',texture=normaltex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL);link(uv,'',nt,'UVs')
flat=expr(mat,u.MaterialExpressionConstant3Vector,constant=u.LinearColor(0,0,1,1));mix=expr(mat,u.MaterialExpressionLinearInterpolate);link(flat,'',mix,'A');link(nt,'RGB',mix,'B');link(inp['NormalStrength'],'',mix,'Alpha')
norm=expr(mat,u.MaterialExpressionNormalize);link(mix,'',norm,'');assert M.connect_material_property(norm,'',u.MaterialProperty.MP_NORMAL)
for prop,val in [(u.MaterialProperty.MP_METALLIC,0.),(u.MaterialProperty.MP_SPECULAR,.2)]:assert M.connect_material_property(expr(mat,u.MaterialExpressionConstant,r=val),'',prop)
M.recompile_material(mat);assert A.save_loaded_asset(mat)
mi=AT.create_asset('MI_Roof_WeatheredBitumen',BASE+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());assert mi
M.set_material_instance_parent(mi,mat);M.update_material_instance(mi);assert A.save_loaded_asset(mi)
prior=json.loads((ROOT/'Saved/ExteriorPanelFinish/applied.json').read_text());report=dict(backup=str(backup),roof_instance=mi.get_path_name(),concrete_instance=concrete.get_path_name(),panel_cm=[800,400],walls=prior['walls'],roofs=[],preserved_objects=0)
for oldrow in prior['roofs']:
 name=oldrow['path'].rsplit('.',1)[-1];a=actors[name];c=a.get_component_by_class(u.StaticMeshComponent);source=c.static_mesh;materials=list(c.get_materials());assert len(materials)==2 and materials[1]==concrete
 dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(source,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 top=0
 for tid in range(u.GeometryScript_MeshQueries.get_num_triangle_i_ds(dm)):
  n,valid=u.GeometryScript_MeshQueries.get_triangle_face_normal(dm,tid)
  if valid and n.z>.01:u.GeometryScript_Materials.set_triangle_material_id(dm,tid,2,True);top+=1
 assert top>0
 path=BASE+'/Meshes/SM_BitumenRoof_'+name;assert not A.does_asset_exist(path)
 mesh=A.duplicate_asset(source.get_path_name(),path);opts=u.GeometryScriptCopyMeshToAssetOptions();opts.set_editor_property('replace_materials',True);opts.set_editor_property('new_materials',materials+[mi])
 _,out=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,mesh,opts,u.GeometryScriptMeshWriteLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS;assert A.save_loaded_asset(mesh)
 c.modify();c.set_static_mesh(mesh)
 for i,m in enumerate(materials+[mi]):c.set_material(i,m)
 report['roofs'].append(dict(path=a.get_path_name(),original_mesh=source.get_path_name(),mesh=path,underside_material=materials[0].get_path_name(),top_triangles=top))
changed={r['path'] for r in report['roofs']};after={a.get_path_name():snapshot(a) for a in E.get_all_level_actors()};assert set(before)==set(after)
for path,snap in before.items():
 if path not in changed:assert after[path]==snap,('Unrelated owner object changed',path);report['preserved_objects']+=1
 else:
  for field in ['label','location','rotation','scale','hidden']:assert after[path][field]==snap[field]
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout')
dest=ROOT/'Saved/ConcreteBitumenFinish';dest.mkdir(parents=True,exist_ok=True);(dest/'applied.json').write_text(json.dumps(report,indent=2))
u.log('CONCRETE_BITUMEN_APPLIED '+json.dumps(dict(roofs=len(report['roofs']),panel_cm=[800,400],preserved=report['preserved_objects'])))
