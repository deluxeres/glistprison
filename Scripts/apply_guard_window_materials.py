"""Owner glass mask and frame photograph on guard observation window only."""
import unreal as u,sys,shutil,datetime,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
import import_layout as m
M=u.MaterialEditingLibrary
assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages(),'Save scene first'
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
glass=[];frames=[]
for a in ed.get_all_level_actors():
    label=a.get_actor_label();p,e=a.get_actor_bounds(False)
    if not (1400<p.x<2250 and -2900<p.y<-2000):continue
    if label.startswith('Observation Glass'):glass.append(a)
    if label.startswith(('Window Frame','Window Mullion','Window frame stile','Window crossbar')):frames.append(a)
assert glass and frames,([a.get_actor_label() for a in glass],[a.get_actor_label() for a in frames])
backup=ROOT/'Saved/Backups'/('guard_window_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
def material(name):
    path='/Game/Prison/Materials/'+name
    obj=u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,'/Game/Prison/Materials',u.Material,u.MaterialFactoryNew())
    obj.modify();M.delete_all_material_expressions(obj);return obj
def custom(mat,texture,code,kind):
    node=m.expr(mat,u.MaterialExpressionCustom,output_type=kind)
    inputs=[]
    for name in ['Tex','P','N','C','B']:
        i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
    m.prop(node,'inputs',inputs);m.prop(node,'code',code)
    for cls,name in [(u.MaterialExpressionWorldPosition,'P'),(u.MaterialExpressionVertexNormalWS,'N'),(u.MaterialExpressionObjectPositionWS,'C'),(u.MaterialExpressionObjectBounds,'B')]:m.link(m.expr(mat,cls),'',node,name)
    m.link(m.expr(mat,u.MaterialExpressionTextureObject,texture=texture),'',node,'Tex')
    return node
mask=m.texture('GuardGlass_DirtMask_v1.png',linear=True)
for key in ['address_x','address_y']:mask.set_editor_property(key,u.TextureAddress.TA_CLAMP)
assert u.EditorAssetLibrary.save_loaded_asset(mask)
g=material('M_GuardObservationGlass_Dirty')
m.prop(g,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT);m.prop(g,'two_sided',True)
m.prop(g,'translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
dirt=custom(g,mask,'''float3 q=P-C;
float2 uv=abs(N.x)>abs(N.y)?float2(.5+q.y/max(B.y*2,.1),.5-q.z/max(B.z*2,.1)):float2(.5+q.x/max(B.x*2,.1),.5-q.z/max(B.z*2,.1));
float v=Texture2DSample(Tex,TexSampler,uv).r;
return saturate((v-.26)/.55);''',u.CustomMaterialOutputType.CMOT_FLOAT1)
opacity=m.expr(g,u.MaterialExpressionLinearInterpolate,const_a=.045,const_b=.24);m.link(dirt,'',opacity,'Alpha');m.output(opacity,g,u.MaterialProperty.MP_OPACITY)
rough=m.expr(g,u.MaterialExpressionLinearInterpolate,const_a=.045,const_b=.34);m.link(dirt,'',rough,'Alpha');m.output(rough,g,u.MaterialProperty.MP_ROUGHNESS)
tint=m.expr(g,u.MaterialExpressionConstant3Vector,constant=u.LinearColor(.16,.18,.17,1));m.output(tint,g,u.MaterialProperty.MP_BASE_COLOR)
m.output(m.scalar(g,0),g,u.MaterialProperty.MP_METALLIC);m.output(m.scalar(g,.5),g,u.MaterialProperty.MP_SPECULAR)
M.recompile_material(g);assert u.EditorAssetLibrary.save_loaded_asset(g)
tex=m.texture('GuardWindow_FrameSteel_v1.png')
for key in ['address_x','address_y']:tex.set_editor_property(key,u.TextureAddress.TA_MIRROR)
assert u.EditorAssetLibrary.save_loaded_asset(tex)
f=material('M_GuardObservationFrame_WornSteel')
projection='''float3 q=P-C;float3 w=pow(abs(N),8);w/=max(dot(w,1),.001);float3 p=P/80;
float3 color=Texture2DSample(Tex,TexSampler,p.yz).rgb*w.x+Texture2DSample(Tex,TexSampler,p.xz).rgb*w.y+Texture2DSample(Tex,TexSampler,p.xy).rgb*w.z;
'''
base=custom(f,tex,projection+'return color;',u.CustomMaterialOutputType.CMOT_FLOAT3);m.output(base,f,u.MaterialProperty.MP_BASE_COLOR)
rough=custom(f,tex,projection+'return lerp(.38,.72,saturate((color.r-color.b)*8));',u.CustomMaterialOutputType.CMOT_FLOAT1);m.output(rough,f,u.MaterialProperty.MP_ROUGHNESS)
metal=custom(f,tex,projection+'return lerp(.72,.12,saturate((color.r-color.b)*8));',u.CustomMaterialOutputType.CMOT_FLOAT1);m.output(metal,f,u.MaterialProperty.MP_METALLIC)
M.recompile_material(f);assert u.EditorAssetLibrary.save_loaded_asset(f)
def transforms():
    result={}
    for a in ed.get_all_level_actors():
        p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
        result[a.get_name()]=[round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]]
    return result
before=transforms();changes=[]
with u.ScopedEditorTransaction('Guard window dirt mask and worn steel'):
    for actors,mat in [(glass,g),(frames,f)]:
        for a in actors:
            for c in a.get_components_by_class(u.StaticMeshComponent):
                for i in range(c.get_num_materials()):
                    changes.append([a.get_actor_label(),i,c.get_material(i).get_path_name() if c.get_material(i) else None]);c.modify();c.set_material(i,mat)
assert transforms()==before
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(ROOT/'Saved/guard_window_materials_report.json').write_text(json.dumps(dict(backup=str(backup),glass=[a.get_actor_label() for a in glass],frames=[a.get_actor_label() for a in frames],changes=changes,actors_preserved=len(before)),ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_GUARD_WINDOW_MATERIALS_READY')
