"""Install automatic lighting for the owner-placed perimeter fixtures without modifying them."""
import unreal as u,json,datetime,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];E=u.get_editor_subsystem(u.EditorActorSubsystem);A=u.EditorAssetLibrary;M=u.MaterialEditingLibrary
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world();actors=list(E.get_all_level_actors())
assert not any(isinstance(a,u.PerimeterNightLighting) for a in actors),'Already installed'
fixtures=[a for a in actors if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh and 'Meshy_AI_A_realistic_high__graph_of_a_20260904_texture' in a.static_mesh_component.static_mesh.get_path_name()]
assert len(fixtures)==26,len(fixtures)
cycle=next(a for a in actors if isinstance(a,u.DayNightCycleManager))
def snap(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=a.get_actor_rotation().export_text(),scale=list(a.get_actor_scale3d().to_tuple()),hidden=a.get_editor_property('hidden'),meshes=[dict(mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
before={a.get_path_name():snap(a) for a in actors}
backup=R/'Saved/Backups'/('PerimeterNightLights_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
for name in ['PrisonLayout','PrisonExterior']:shutil.copy2(R/('Content/Maps/'+name+'.umap'),backup/(name+'.umap'))
(backup/'actors.json').write_text(json.dumps(before,indent=2))
base='/Game/Prison/Lighting/Perimeter';A.make_directory(base)
mat=u.load_asset(base+'/M_PerimeterLamp')
if not mat:mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_PerimeterLamp',base,u.Material,u.MaterialFactoryNew())
else:M.delete_all_material_expressions(mat)
mat.set_editor_property('two_sided',True)
def node(cls,**props):
 n=M.create_material_expression(mat,cls)
 for k,v in props.items():n.set_editor_property(k,v)
 return n
def con(a,o,b,i):assert M.connect_material_expressions(a,o,b,i)
def out(a,o,p):assert M.connect_material_property(a,o,p)
texbase='/Game/Prison/Props/outside/Meshy_AI_A_realistic_high_quality_photograph_of_a_20260904_texture/Textures/'
color=node(u.MaterialExpressionTextureSample,texture=u.load_asset(texbase+'base_color'));out(color,'RGB',u.MaterialProperty.MP_BASE_COLOR)
packed=node(u.MaterialExpressionTextureSample,texture=u.load_asset(texbase+'metallic_roughness'),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR);out(packed,'G',u.MaterialProperty.MP_ROUGHNESS);out(packed,'B',u.MaterialProperty.MP_METALLIC)
normal=node(u.MaterialExpressionTextureSample,texture=u.load_asset(texbase+'normal'),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL);out(normal,'RGB',u.MaterialProperty.MP_NORMAL)
world=node(u.MaterialExpressionWorldPosition);local=node(u.MaterialExpressionTransformPosition,transform_source_type=u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD,transform_type=u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL);con(world,'',local,str(M.get_material_expression_input_names(local)[0]))
u.log('PERIMETER_LOCAL_TRANSFORM '+str(local.get_editor_property('transform_source_type'))+' -> '+str(local.get_editor_property('transform_type')))
mask=node(u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT1,code='return step(3.3,P.x)*step(P.x,14.8)*step(abs(P.y),3.9)*step(87.2,P.z)*step(P.z,88.3);')
inp=u.CustomInput();inp.set_editor_property('input_name','P');mask.set_editor_property('inputs',[inp]);con(local,'',mask,'P')
strength=node(u.MaterialExpressionScalarParameter,parameter_name='NightEmission',default_value=0.)
mul=node(u.MaterialExpressionMultiply);con(mask,'',mul,'A');con(strength,'',mul,'B')
tint=node(u.MaterialExpressionConstant3Vector,constant=u.LinearColor(1.,.82,.60,1.));em=node(u.MaterialExpressionMultiply);con(mul,'',em,'A');con(tint,'',em,'B');out(em,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
M.layout_material_expressions(mat);M.recompile_material(mat);assert A.save_loaded_asset(mat)
mi=u.load_asset(base+'/MI_PerimeterLamp')
if not mi:mi=u.AssetToolsHelpers.get_asset_tools().create_asset('MI_PerimeterLamp',base,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
M.set_material_instance_parent(mi,mat);M.set_material_instance_scalar_parameter_value(mi,'NightEmission',0.);assert A.save_loaded_asset(mi)
control=E.spawn_actor_from_class(u.PerimeterNightLighting,u.Vector(0,0,800));control.set_actor_label('Perimeter Lamps | Automatic Night');control.set_folder_path('Gameplay/Lighting')
control.set_editor_property('cycle_manager',cycle);control.set_editor_property('fixtures',fixtures);control.set_editor_property('lens_material',mi)
for a in actors:assert snap(a)==before[a.get_path_name()],a.get_path_name()
assert u.EditorLoadingAndSavingUtils.save_map(w,'/Game/Maps/PrisonLayout')
assert (R/'Content/Maps/PrisonExterior.umap').read_bytes()==(backup/'PrisonExterior.umap').read_bytes()
report=dict(backup=str(backup),controller=control.get_path_name(),fixtures=[a.get_path_name() for a in fixtures],unchanged_owner_actors=len(actors))
(R/'Saved/PerimeterLights/installed.json').write_text(json.dumps(report,indent=2));u.log('PERIMETER_INSTALLED '+json.dumps(report))
# A distinct playable copy exercises the original clock + all lamp on/off transitions.
E.spawn_actor_from_class(u.DayNightCycleTestProbe,u.Vector(0,0,20))
assert u.EditorLoadingAndSavingUtils.save_map(w,'/Game/Tests/PerimeterNightLightingValidation')

