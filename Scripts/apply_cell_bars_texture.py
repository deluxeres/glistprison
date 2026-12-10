"""Owner bar metal on existing cell gate geometry, plus subtle glass darkening."""
import unreal as u,sys,shutil,datetime,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
import import_layout as m
M=u.MaterialEditingLibrary
assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages(),'Save current scene first'
backup=ROOT/'Saved/Backups'/('cell_bar_finish_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
shutil.copy2(ROOT/'Content/Prison/Materials/M_GuardObservationGlass_Dirty.uasset',backup/'M_GuardObservationGlass_Dirty.uasset')
tex=m.texture('CellBars_OwnerReference_v1.png')
tex.set_editor_property('address_x',u.TextureAddress.TA_MIRROR);tex.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
assert u.EditorAssetLibrary.save_loaded_asset(tex)
path='/Game/Prison/Materials/M_CellBars_OwnerWornSteel'
mat=u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset('M_CellBars_OwnerWornSteel','/Game/Prison/Materials',u.Material,u.MaterialFactoryNew())
mat.modify();M.delete_all_material_expressions(mat)
projection='''float3 q=P-C;
bool vertical=B.z>max(B.x,B.y);
bool alongX=B.x>B.y;
float longitudinal=alongX?q.x:q.y;
float across=abs(N.z)>.5?(alongX?q.y:q.x):q.z;
float extent=abs(N.z)>.5?(alongX?B.y:B.x):B.z;
float2 uv;
// Sample actual metal strips from the supplied image, never its black openings.
if(vertical){
float cross=abs(N.x)>abs(N.y)?q.y:q.x;
float halfWidth=abs(N.x)>abs(N.y)?B.y:B.x;
uv=float2(.003+.020*saturate(.5+cross/max(2*halfWidth,.1)),.065+.39*saturate(.5+q.z/max(2*B.z,.1)));
}else{
uv=float2(longitudinal/200,.007+.027*saturate(.5+across/max(extent*2,.1)));
}
float3 color=Texture2DSample(Tex,TexSampler,uv).rgb;
'''
def custom(code,kind):
    n=m.expr(mat,u.MaterialExpressionCustom,output_type=kind)
    ins=[]
    for name in ['Tex','P','N','C','B']:
        i=u.CustomInput();i.set_editor_property('input_name',name);ins.append(i)
    m.prop(n,'inputs',ins);m.prop(n,'code',code)
    for cls,name in [(u.MaterialExpressionWorldPosition,'P'),(u.MaterialExpressionVertexNormalWS,'N'),(u.MaterialExpressionObjectPositionWS,'C'),(u.MaterialExpressionObjectBounds,'B')]:m.link(m.expr(mat,cls),'',n,name)
    m.link(m.expr(mat,u.MaterialExpressionTextureObject,texture=tex),'',n,'Tex')
    return n
base=custom(projection+'return color;',u.CustomMaterialOutputType.CMOT_FLOAT3);m.output(base,mat,u.MaterialProperty.MP_BASE_COLOR)
rough=custom(projection+'return lerp(.38,.72,saturate((color.r-color.b)*8));',u.CustomMaterialOutputType.CMOT_FLOAT1);m.output(rough,mat,u.MaterialProperty.MP_ROUGHNESS)
metal=custom(projection+'return lerp(.75,.10,saturate((color.r-color.b)*8));',u.CustomMaterialOutputType.CMOT_FLOAT1);m.output(metal,mat,u.MaterialProperty.MP_METALLIC)
M.recompile_material(mat);assert u.EditorAssetLibrary.save_loaded_asset(mat)
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
def snapshot():
    result={}
    for a in ed.get_all_level_actors():
        p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
        result[a.get_name()]=([round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],[c.static_mesh.get_path_name() if c.static_mesh else None for c in a.get_components_by_class(u.StaticMeshComponent)])
    return result
before=snapshot();changes=[]
prefixes=('Cell Entry Steel Post','Cell Fixed Rail','Cell Fixed Vertical Bar','Cell Gate Handle','Cell Gate Moving Bar','Cell Gate Rail','Upper Grille ')
with u.ScopedEditorTransaction('Worn cell bars and subtle guard glass tint'):
    for a in ed.get_all_level_actors():
        tags=[str(t) for t in a.tags]
        if not (a.get_actor_label().startswith(prefixes) or 'CellRelease.Moving' in tags):continue
        for c in a.get_components_by_class(u.StaticMeshComponent):
            for i in range(c.get_num_materials()):
                c.modify();c.set_material(i,mat);changes.append(a.get_actor_label())
assert changes
assert snapshot()==before
g=u.load_asset('/Game/Prison/Materials/M_GuardObservationGlass_Dirty')
for n in M.get_material_expressions(g):
    if isinstance(n,u.MaterialExpressionLinearInterpolate) and abs(n.get_editor_property('const_a')-.18)<.001:
        n.set_editor_property('const_a',.20);n.set_editor_property('const_b',.55)
base=M.get_material_property_input_node(g,u.MaterialProperty.MP_BASE_COLOR)
base.set_editor_property('constant',u.LinearColor(.29,.325,.315,1))
M.recompile_material(g);assert u.EditorAssetLibrary.save_loaded_asset(g)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(ROOT/'Saved/cell_bar_finish_report.json').write_text(json.dumps(dict(backup=str(backup),parts=len(changes),actors_preserved=len(before),labels=changes),ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_CELL_BARS_FINISH_READY '+str(len(changes)))
