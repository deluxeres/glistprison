"""Install four atlas-compatible window projectors without changing the existing light settings."""
import unreal as u,json,datetime,shutil,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Scripts'))
from window_fill_common import snapshot,light_settings,normalized
E=u.get_editor_subsystem(u.EditorActorSubsystem);A=u.EditorAssetLibrary;M=u.MaterialEditingLibrary
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower(),'Save and close the editor; use a commandlet.'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
actors=list(E.get_all_level_actors());by_name={a.get_name():a for a in actors if a.get_path_name().startswith('/Game/Maps/PrisonLayout.')}
rows=json.loads((R/'SourceAssets/WindowFill/bake_report.json').read_text());lights=[by_name[row['light']] for row in rows];assert len(lights)==4
assert all(isinstance(a,u.SpotLight) and a.get_actor_location().y<-2400 for a in lights)
before={a.get_path_name():snapshot(a) for a in actors};settings=[light_settings(a.get_component_by_class(u.SpotLightComponent)) for a in lights]
backup=R/'Saved/Backups'/('WindowApertures_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
for name in ['PrisonLayout','PrisonExterior']:shutil.copy2(R/('Content/Maps/'+name+'.umap'),backup/(name+'.umap'))
(backup/'actors.json').write_text(json.dumps(before,indent=2));(backup/'lights.json').write_text(json.dumps(settings,indent=2))
base='/Game/Prison/Lighting/WindowFill';textures={}
for row in rows:
 name='T_Aperture_'+row['light'];task=u.AssetImportTask();task.filename=str(R/'SourceAssets/WindowFill'/(name+'.png'));task.destination_path=base+'/Masks';task.destination_name=name;task.automated=True;task.save=False;task.replace_existing=True;task.factory=u.TextureFactory();u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
 t=u.load_asset(base+'/Masks/'+name);assert t;t.set_editor_property('srgb',False);t.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_MASKS);t.set_editor_property('address_x',u.TextureAddress.TA_CLAMP);t.set_editor_property('address_y',u.TextureAddress.TA_CLAMP);assert A.save_loaded_asset(t);textures[row['light']]=t
name='M_WindowFill_Aperture';path=base+'/'+name
mat=u.load_asset(path) if A.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,base,u.Material,u.MaterialFactoryNew());assert mat
M.delete_all_material_expressions(mat);mat.set_editor_property('material_domain',u.MaterialDomain.MD_LIGHT_FUNCTION);mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT);mat.set_editor_property('force_compatible_with_light_function_atlas',True)
tex=M.create_material_expression(mat,u.MaterialExpressionTextureSampleParameter2D,-400,0);tex.set_editor_property('parameter_name','ApertureMask');tex.set_editor_property('texture',textures[rows[0]['light']]);tex.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_MASKS)
assert M.connect_material_property(tex,'R',u.MaterialProperty.MP_EMISSIVE_COLOR);M.recompile_material(mat);assert A.save_loaded_asset(mat)
instances={}
for row,a in zip(rows,lights):
 name='MI_WindowFill_Aperture_'+row['light'];path=base+'/'+name
 mi=u.load_asset(path) if A.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,base,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());assert mi;M.set_material_instance_parent(mi,mat);M.set_material_instance_texture_parameter_value(mi,'ApertureMask',textures[row['light']]);assert A.save_loaded_asset(mi)
 c=a.get_component_by_class(u.SpotLightComponent);c.modify();c.set_light_function_material(mi);c.set_light_function_disabled_brightness(0.);instances[a.get_path_name()]=mi.get_path_name()
for a in actors:assert normalized(snapshot(a))==normalized(before[a.get_path_name()]),a.get_path_name()
for a,old in zip(lights,settings):assert light_settings(a.get_component_by_class(u.SpotLightComponent))==old
assert u.EditorLoadingAndSavingUtils.save_map(u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(),'/Game/Maps/PrisonLayout')
report=dict(backup=str(backup),actors=[a.get_path_name() for a in lights],aperture_instances=instances,preserved_actor_count=len(actors),original_light_settings_preserved=True,method='atlas-compatible projected masks from actual frame geometry')
(R/'Saved/WindowFillRepair').mkdir(parents=True,exist_ok=True);(R/'Saved/WindowFillRepair/applied.json').write_text(json.dumps(report,indent=2));u.log('APERTURE_MASKS_INSTALLED')
