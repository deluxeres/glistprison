"""Assign owner tiles to shower-facing concrete; keep shared-wall exteriors intact."""
import unreal as u,json,shutil,datetime,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
sys.path.insert(0,str(root/'Scripts'))
import import_layout as m
from shower_wall_material_code import COLOR
A=u.EditorAssetLibrary;M=u.MaterialEditingLibrary
backup=root/'Saved/Backups'/('shower_tiles_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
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
path='/Game/Prison/Materials/M_ShowerWalls_OwnerTiles'
assert not A.does_asset_exist(path),'Material already exists; review before rerunning'
mat=A.duplicate_asset('/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded',path);assert mat
tex=m.texture('ShowerWalls_OwnerTiles_v1.png')
tex.set_editor_property('address_x',u.TextureAddress.TA_MIRROR)
tex.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
tex.set_editor_property('max_texture_size',2048)
assert A.save_loaded_asset(tex)
obj=m.expr(mat,u.MaterialExpressionTextureObject,texture=tex)
projection='''
// Shower interior: x 1600..2400, y 300..1100. Opposite wall faces stay concrete.
float shower=step(1599,P.x)*step(P.x,2415)*step(285,P.y)*step(P.y,1115);
if(P.x<1620) shower*=step(-.1,N.x);
if(P.x>2380) shower*=step(N.x,.1);
if(P.y<320) shower*=step(-.1,N.y);
if(P.y>1080) shower*=step(N.y,.1);
// One complete image over the room's 456 cm wall height, preserving square tiles.
float2 tileUV=float2((abs(N.x)>abs(N.y)?P.y:P.x)/912.0,1.0-P.z/456.0);
if(abs(N.z)>.5) tileUV=float2(P.x/912.0,frac(P.y/456.0));
'''
count=0
for node in M.get_material_expressions(mat):
    if not isinstance(node,u.MaterialExpressionCustom):continue
    code=node.get_editor_property('code')
    if 'uv=lerp(plainUV,uv,painted);' not in code:continue
    inputs=list(node.get_editor_property('inputs'))
    item=u.CustomInput();item.set_editor_property('input_name','ShowerTex');inputs.append(item)
    node.set_editor_property('inputs',inputs);m.link(obj,'',node,'ShowerTex')
    if 'return float4(color,rough);' in code:
        code=code.replace('return float4(color,rough);',projection+COLOR)
    else:
        final='return normalize(N-(tangent*du+vertical*dv)*1.6);'
        assert final in code
        code=code.replace(final,projection+'''
float2 tileStep=float2(1.0/1774.0,1.0/887.0);
float tileDu=dot(Texture2DSample(ShowerTex,ShowerTexSampler,tileUV+float2(tileStep.x,0)).rgb-Texture2DSample(ShowerTex,ShowerTexSampler,tileUV-float2(tileStep.x,0)).rgb,lum);
float tileDv=dot(Texture2DSample(ShowerTex,ShowerTexSampler,tileUV+float2(0,tileStep.y)).rgb-Texture2DSample(ShowerTex,ShowerTexSampler,tileUV-float2(0,tileStep.y)).rgb,lum);
float3 tileNormal=normalize(N-(tangent*tileDu+vertical*tileDv)*1.15);
return normalize(lerp(normalize(N-(tangent*du+vertical*dv)*1.6),tileNormal,shower));
''')
    node.set_editor_property('code',code);count+=1
assert count==2,count
M.recompile_material(mat);assert A.save_loaded_asset(mat)
changed=[]
# Room wall panels plus all concrete window reveals. Keep fittings/doors/stalls untouched.
ids={177,290,358,749,911,1183,1190,1528,1602}
for a in ed.get_all_level_actors():
    p,e=a.get_actor_bounds(False)
    selected=a.get_name() in {'StaticMeshActor_'+str(i) for i in ids}
    window=a.get_actor_label().startswith('Window') and 'concrete' in a.get_actor_label().lower() and p.x>2300 and 280<p.y<1120
    if not (selected or window):continue
    for c in a.get_components_by_class(u.StaticMeshComponent):
        for i in range(c.get_num_materials()):
            old=c.get_material(i)
            assert old and old.get_path_name().startswith('/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded'),str(old)
            c.modify();c.set_material(i,mat);changed.append([a.get_name(),a.get_actor_label(),i])
assert len(changed)>=13,len(changed)
assert snapshot()==before,'Transforms or meshes changed'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'Saved/shower_wall_texture_report.json').write_text(json.dumps(dict(backup=str(backup),changed=changed,actors_preserved=len(before),texture=tex.get_path_name(),material=path,stripe_center_cm=120,stripe_width_cm=24),ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_SHOWER_WALLS_READY '+str(len(changed)))
