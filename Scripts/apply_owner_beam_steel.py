"""Owner steel photograph on ceiling beam parts only, preserving all geometry."""
import unreal as u,sys,shutil,datetime,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
import import_layout as m
M=u.MaterialEditingLibrary
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.')
assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages(),'Save the current scene first'
backup=ROOT/'Saved/Backups'/('beam_steel_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
path='/Game/Prison/Materials/M_CeilingBeams_OwnerSteel'
mat=u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset('M_CeilingBeams_OwnerSteel','/Game/Prison/Materials',u.Material,u.MaterialFactoryNew())
mat.modify();M.delete_all_material_expressions(mat)
texture=m.texture('BeamSteel_OwnerReference_v1.png')
texture.set_editor_property('address_x',u.TextureAddress.TA_MIRROR)
texture.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
assert u.EditorAssetLibrary.save_loaded_asset(texture)
tex=m.expr(mat,u.MaterialExpressionTextureObject,texture=texture)
pos=m.expr(mat,u.MaterialExpressionWorldPosition)
normal=m.expr(mat,u.MaterialExpressionVertexNormalWS)
center=m.expr(mat,u.MaterialExpressionObjectPositionWS)
bounds=m.expr(mat,u.MaterialExpressionObjectBounds)
projection='''float3 q=P-C; bool alongX=B.x>B.y;
float longitudinal=alongX?q.x:q.y;
float across=abs(N.z)>.5?(alongX?q.y:q.x):q.z;
float extent=abs(N.z)>.5?(alongX?B.y:B.x):B.z;
// Use the central painted steel; do not bake the pictured flange silhouette onto faces.
float2 uv=float2(longitudinal/200.0,.16+.68*saturate(.5+across/max(extent*2,.1)));
'''
def custom(code,kind):
    n=m.expr(mat,u.MaterialExpressionCustom,output_type=kind)
    inputs=[]
    for name in ['Tex','P','N','C','B']:
        i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
    m.prop(n,'inputs',inputs);m.prop(n,'code',code)
    for obj,name in [(tex,'Tex'),(pos,'P'),(normal,'N'),(center,'C'),(bounds,'B')]:m.link(obj,'',n,name)
    return n
base=custom(projection+'''return Texture2DSample(Tex,TexSampler,uv).rgb;''',u.CustomMaterialOutputType.CMOT_FLOAT3)
m.output(base,mat,u.MaterialProperty.MP_BASE_COLOR)
rough=custom(projection+'''float3 c=Texture2DSample(Tex,TexSampler,uv).rgb;float rust=saturate((c.r-c.b)*8);return lerp(.42,.73,rust);''',u.CustomMaterialOutputType.CMOT_FLOAT1)
m.output(rough,mat,u.MaterialProperty.MP_ROUGHNESS)
metal=custom(projection+'''float3 c=Texture2DSample(Tex,TexSampler,uv).rgb;return lerp(.78,.12,saturate((c.r-c.b)*8));''',u.CustomMaterialOutputType.CMOT_FLOAT1)
m.output(metal,mat,u.MaterialProperty.MP_METALLIC)
relief=custom(projection+'''float3 lum=float3(.299,.587,.114);float2 e=float2(1.0/2172,1.0/724);
float du=dot(Texture2DSample(Tex,TexSampler,uv+float2(e.x,0)).rgb-Texture2DSample(Tex,TexSampler,uv-float2(e.x,0)).rgb,lum);
float dv=dot(Texture2DSample(Tex,TexSampler,uv+float2(0,e.y)).rgb-Texture2DSample(Tex,TexSampler,uv-float2(0,e.y)).rgb,lum);
float3 t=alongX?float3(1,0,0):float3(0,1,0);
if(abs(dot(t,N))>.9)t=abs(N.z)>.5?float3(1,0,0):float3(0,0,1);
t=normalize(t-N*dot(t,N));float3 s=normalize(cross(N,t));
return normalize(N-(t*du+s*dv)*.8);''',u.CustomMaterialOutputType.CMOT_FLOAT3)
m.output(relief,mat,u.MaterialProperty.MP_NORMAL);m.prop(mat,'tangent_space_normal',False)
M.recompile_material(mat);assert u.EditorAssetLibrary.save_loaded_asset(mat)
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
def snapshot():
    result={}
    for a in ed.get_all_level_actors():
        p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
        result[a.get_name()]=([round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],[c.static_mesh.get_path_name() if c.static_mesh else None for c in a.get_components_by_class(u.StaticMeshComponent)])
    return result
before=snapshot();changes=[]
with u.ScopedEditorTransaction('Owner steel texture on ceiling beams'):
    for a in ed.get_all_level_actors():
        label=a.get_actor_label()
        if not label.startswith('Beam ') or 'Concrete' in label:continue
        for c in a.get_components_by_class(u.StaticMeshComponent):
            for i in range(c.get_num_materials()):
                old=c.get_material(i)
                c.modify();c.set_material(i,mat)
                changes.append(dict(actor=label,slot=i,old=old.get_path_name() if old else None))
assert changes
assert snapshot()==before,'Geometry changed'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(ROOT/'Saved/beam_steel_report.json').write_text(json.dumps(dict(backup=str(backup),actors_preserved=len(before),changes=changes),ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_OWNER_BEAM_STEEL_READY '+str(len(changes)))
