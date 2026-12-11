"""Fit view-dependent mirror surfaces inside the two existing owner mirror frames."""
import unreal as u,json,shutil,datetime,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
sys.path.insert(0,str(root/'Scripts'));import import_layout as m
backup=root/'Saved/Backups'/('live_mirrors_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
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
path='/Game/Prison/Materials/M_LiveMirror_Surface'
assert not u.EditorAssetLibrary.does_asset_exist(path)
mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_LiveMirror_Surface','/Game/Prison/Materials',u.Material,u.MaterialFactoryNew());assert mat
mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property('two_sided',True)
placeholder=u.AssetToolsHelpers.get_asset_tools().create_asset('RT_MirrorPlaceholder','/Game/Prison/Materials',u.TextureRenderTarget2D,u.TextureRenderTargetFactoryNew())
assert placeholder
placeholder.set_editor_property('render_target_format',u.TextureRenderTargetFormat.RTF_RGBA16F)
placeholder.set_editor_property('size_x',64);placeholder.set_editor_property('size_y',64)
assert u.EditorAssetLibrary.save_loaded_asset(placeholder)
tex=m.expr(mat,u.MaterialExpressionTextureSampleParameter2D,parameter_name='ReflectionTexture',texture=placeholder)
tex.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
pos=m.expr(mat,u.MaterialExpressionWorldPosition)
params=[]
for name,value in [('MirrorOrigin',(0,0,0,0)),('MirrorRight',(0,1,0,0)),('MirrorUp',(0,0,1,0)),('MirrorSize',(94.4,118.5,0,0))]:
    params.append(m.expr(mat,u.MaterialExpressionVectorParameter,parameter_name=name,default_value=u.LinearColor(*value)))
uv=m.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT2)
inputs=[]
for name in ['P','Origin','Right','Up','Size']:
    i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
uv.set_editor_property('inputs',inputs)
uv.set_editor_property('code','return saturate(float2(dot(P-Origin.xyz,Right.xyz)/Size.x+.5,.5-dot(P-Origin.xyz,Up.xyz)/Size.y));')
for obj,name in zip([pos]+params,['P','Origin','Right','Up','Size']):m.link(obj,'',uv,name)
m.link(uv,'',tex,'UVs');m.output(tex,mat,u.MaterialProperty.MP_EMISSIVE_COLOR)
u.MaterialEditingLibrary.recompile_material(mat);assert u.EditorAssetLibrary.save_loaded_asset(mat)
sources=[a for a in ed.get_all_level_actors() if 'Rusty_Locker_Room_Mirror' in a.get_actor_label()]
assert len(sources)==2
rows=[]
for old in sources:
    p=old.get_actor_location();s=old.get_actor_scale3d()
    assert abs(old.get_actor_rotation().yaw)<.01
    # Exported glass rectangle: X +-38.26, height -71.08..88.55, depth -7.77.
    center=u.Vector(p.x,p.y+7.77*s.y+.12,p.z+8.7377*s.z)
    a=ed.spawn_actor_from_class(u.GlistMirror,center,u.Rotator(yaw=90))
    a.set_actor_label('Live Mirror | '+old.get_actor_label());a.set_folder_path('Gameplay/Mirrors')
    a.set_editor_property('surface_size',u.Vector2D(75.52*abs(s.x),158*abs(s.z)))
    a.set_editor_property('mirror_material',mat)
    a.set_editor_property('resolution',1024);a.set_editor_property('refresh_rate',20)
    rows.append(dict(name=a.get_name(),frame=old.get_name(),center=[center.x,center.y,center.z]))
after=snapshot();assert all(after[n]==state for n,state in before.items()),'Existing objects changed'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'Saved/live_mirrors_install_report.json').write_text(json.dumps(dict(backup=str(backup),mirrors=rows,existing_objects_preserved=len(before)),ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_LIVE_MIRRORS_INSTALLED')
