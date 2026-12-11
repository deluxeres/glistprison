"""Install the darker tile finish and open the internal shower partitions only."""
import unreal as u,json,sys,shutil,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
sys.path.insert(0,str(root/'Scripts'));import import_layout as m
backup=root/'Saved/Backups'/('open_shower_stalls_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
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
stalls=sorted([a for a in ed.get_all_level_actors() if 'Meshy_AI_Abandoned_Shower_Stall' in a.get_actor_label()],key=lambda a:a.get_actor_location().x)
assert len(stalls)==5,len(stalls)
M=u.MaterialEditingLibrary;A=u.EditorAssetLibrary
path='/Game/Prison/Materials/M_ShowerStall_OwnerTile'
assert not A.does_asset_exist(path)
mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_ShowerStall_OwnerTile','/Game/Prison/Materials',u.Material,u.MaterialFactoryNew());assert mat
tex=m.texture('ShowerStalls_OwnerTiles_v1.png');tex.set_editor_property('address_x',u.TextureAddress.TA_MIRROR);tex.set_editor_property('address_y',u.TextureAddress.TA_CLAMP);tex.set_editor_property('max_texture_size',2048);assert A.save_loaded_asset(tex)
obj=m.expr(mat,u.MaterialExpressionTextureObject,texture=tex);pos=m.expr(mat,u.MaterialExpressionWorldPosition);normal=m.expr(mat,u.MaterialExpressionVertexNormalWS)
def custom(code,kind):
    n=m.expr(mat,u.MaterialExpressionCustom,output_type=kind)
    inputs=[]
    for name in ['Tex','P','N']:
        i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
    n.set_editor_property('inputs',inputs);n.set_editor_property('code',code)
    for e,name in [(obj,'Tex'),(pos,'P'),(normal,'N')]:m.link(e,'',n,name)
    return n
uv='float2 uv=float2((abs(N.x)>abs(N.y)?P.y:P.x)/450.0,1.0-P.z/300.0);\n'
color=custom(uv+'return Texture2DSample(Tex,TexSampler,uv).rgb*.90;',u.CustomMaterialOutputType.CMOT_FLOAT3)
m.output(color,mat,u.MaterialProperty.MP_BASE_COLOR)
m.output(m.scalar(mat,.58),mat,u.MaterialProperty.MP_ROUGHNESS);m.output(m.scalar(mat,0),mat,u.MaterialProperty.MP_METALLIC)
relief=custom(uv+'''float2 e=float2(1.0/1536,1.0/1024);float3 lum=float3(.299,.587,.114);
float du=dot(Texture2DSample(Tex,TexSampler,uv+float2(e.x,0)).rgb-Texture2DSample(Tex,TexSampler,uv-float2(e.x,0)).rgb,lum);
float dv=dot(Texture2DSample(Tex,TexSampler,uv+float2(0,e.y)).rgb-Texture2DSample(Tex,TexSampler,uv-float2(0,e.y)).rgb,lum);
float3 tangent=abs(N.x)>abs(N.y)?float3(0,1,0):float3(1,0,0);
tangent=normalize(tangent-N*dot(tangent,N));return normalize(N-(tangent*du+float3(0,0,-1)*dv)*.8);''',u.CustomMaterialOutputType.CMOT_FLOAT3)
m.output(relief,mat,u.MaterialProperty.MP_NORMAL);mat.set_editor_property('tangent_space_normal',False)
M.recompile_material(mat);assert A.save_loaded_asset(mat)
rows=[]
for index,a in enumerate(stalls):
    c=a.get_component_by_class(u.StaticMeshComponent);oldmesh=c.static_mesh;original=c.get_material(0)
    variant='NoPartitions'
    if index in [0,len(stalls)-1]:
        # Determine which local X side faces the outside of the entire row.
        local_x_world=a.get_actor_transform().transform_location(u.Vector(1,0,0)).x-a.get_actor_location().x
        desired_world=-1 if index==0 else 1
        keep_positive=desired_world*local_x_world>0
        variant='KeepPositiveEnd' if keep_positive else 'KeepNegativeEnd'
    mesh=u.load_asset('/Game/Prison/Props/ShowerOpen/SM_Shower_'+variant);assert mesh
    c.modify();c.set_static_mesh(mesh)
    for i,slot in enumerate(mesh.static_materials):
        name=str(slot.material_slot_name)
        assert name in ['OriginalFittingsFloorMat','OwnerTileConcreteMat'],name
        c.set_material(i,mat if name=='OwnerTileConcreteMat' else original)
    rows.append(dict(name=a.get_name(),variant=variant,original_mesh=oldmesh.get_path_name(),new_mesh=mesh.get_path_name()))
after=snapshot();changed={a.get_name() for a in stalls}
assert set(before)==set(after)
assert all(after[n]==state for n,state in before.items() if n not in changed),'Other objects changed'
assert all(after[n][0]==before[n][0] for n in changed),'Stall transforms changed'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'Saved/open_shower_stalls_report.json').write_text(json.dumps(dict(backup=str(backup),stalls=rows,actors_preserved=len(before),floors='original geometry and original material',outer_ends=2,internal_partitions_removed=8),ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_OPEN_SHOWER_STALLS_INSTALLED')
