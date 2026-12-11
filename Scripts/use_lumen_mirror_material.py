"""Switch both mirrors to main-view PBR reflections and the owner's scratch mask."""
import unreal as u,json,sys,shutil,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
sys.path.insert(0,str(root/'Scripts'));import import_layout as m
backup=root/'Saved/Backups'/('lumen_mirrors_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
def snapshot():
    result={}
    for a in ed.get_all_level_actors():
        p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
        result[a.get_name()]=[[round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],[(c.get_name(),c.static_mesh.get_path_name() if c.static_mesh else None) for c in a.get_components_by_class(u.StaticMeshComponent)]]
    return result
before=snapshot()
path='/Game/Prison/Materials/M_Mirror'
assert not u.EditorAssetLibrary.does_asset_exist(path)
mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_Mirror','/Game/Prison/Materials',u.Material,u.MaterialFactoryNew());assert mat
mat.set_editor_property('material_domain',u.MaterialDomain.MD_SURFACE)
mat.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE)
mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
mask=m.texture('Mirror_Scratches_Owner_v1.png',linear=True)
mask.set_editor_property('address_x',u.TextureAddress.TA_CLAMP);mask.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
mask.set_editor_property('max_texture_size',2048);assert u.EditorAssetLibrary.save_loaded_asset(mask)
tex=m.expr(mat,u.MaterialExpressionTextureSampleParameter2D,parameter_name='Scratches',texture=mask)
tex.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_MASKS)
pos=m.expr(mat,u.MaterialExpressionWorldPosition)
local=m.expr(mat,u.MaterialExpressionTransformPosition,transform_source_type=u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD,transform_type=u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
m.link(pos,'',local,'')
uv=m.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT2)
i=u.CustomInput();i.set_editor_property('input_name','P');uv.set_editor_property('inputs',[i])
uv.set_editor_property('code','return saturate(float2(.5-P.y/100.0,.5+P.x/100.0));');m.link(local,'',uv,'P');m.link(uv,'',tex,'UVs')
dirt=m.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT1)
inputs=[]
for name in ['Grey','Alpha']:
    inp=u.CustomInput();inp.set_editor_property('input_name',name);inputs.append(inp)
dirt.set_editor_property('inputs',inputs);dirt.set_editor_property('code','return saturate(max(Grey*2.0,Alpha*1.6));')
m.link(tex,'R',dirt,'Grey');m.link(tex,'A',dirt,'Alpha')
def lerp(a,b):
    n=m.expr(mat,u.MaterialExpressionLinearInterpolate,const_a=a,const_b=b);m.link(dirt,'',n,'Alpha');return n
m.output(lerp(1,.24),mat,u.MaterialProperty.MP_BASE_COLOR)
m.output(lerp(1,.65),mat,u.MaterialProperty.MP_METALLIC)
m.output(lerp(.02,.36),mat,u.MaterialProperty.MP_ROUGHNESS)
m.output(m.scalar(mat,.5),mat,u.MaterialProperty.MP_SPECULAR)
u.MaterialEditingLibrary.recompile_material(mat);assert u.EditorAssetLibrary.save_loaded_asset(mat)
mirrors=[a for a in ed.get_all_level_actors() if isinstance(a,u.GlistMirror)]
assert len(mirrors)==2
for a in mirrors:
    a.modify();a.set_editor_property('mirror_material',mat);a.set_actor_tick_enabled(False)
    surface=a.get_editor_property('surface');surface.set_material(0,mat)
    surface.set_relative_rotation(u.Rotator(pitch=-90),False,False)
    surface.set_editor_property('visible_in_ray_tracing',True)
    cap=a.get_editor_property('capture');cap.set_editor_property('capture_every_frame',False);cap.set_editor_property('capture_on_movement',False)
    cap.set_editor_property('always_persist_rendering_state',False);cap.set_editor_property('texture_target',None)
    cap.deactivate();cap.set_component_tick_enabled(False)
    assert cap.get_editor_property('texture_target') is None
assert snapshot()==before,'Actor transforms or meshes changed'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'Saved/lumen_mirrors_report.json').write_text(json.dumps(dict(backup=str(backup),mirrors=[a.get_name() for a in mirrors],actors_preserved=len(before),capture_every_frame=False,capture_on_movement=False,render_targets=0,roughness_clean=.02,roughness_dirt=.36,metallic_clean=1,extra_scene_renders=0),ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_LUMEN_MIRRORS_READY')
