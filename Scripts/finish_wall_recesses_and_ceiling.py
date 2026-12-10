"""Complete painted recesses and apply the owner's ceiling image. No map edits."""
import unreal as u,sys,shutil,datetime,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
import import_layout as m
M=u.MaterialEditingLibrary
paths=['/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded','/Game/Prison/Materials/M_015_Ceiling_SatinConcrete','/Game/Prison/Materials/M_CellHall_Ceiling_Darker']
backup=ROOT/'Saved/Backups'/('recesses_ceiling_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
for path in paths:
    shutil.copy2(ROOT/('Content/'+path.removeprefix('/Game/')+'.uasset'),backup/(path.split('/')[-1]+'.uasset'))
wall=u.load_asset(paths[0]);fixed=0
for node in M.get_material_expressions(wall):
    if not isinstance(node,u.MaterialExpressionCustom):continue
    code=node.get_editor_property('code')
    if 'float painted=corridor*(1-office);' not in code:continue
    code=code.replace('float painted=corridor*(1-office);','''// Include the full cell-block recesses and the main corridor end-door alcove.
float cellBlock=step(70,P.x)*step(P.x,2215)*step(-2820,P.y)*step(P.y,300);
float mainRecess=step(-3600,P.x)*step(P.x,1550)*step(270,P.y)*step(P.y,730);
mainRecess*=P.y<500?step(-.1,N.y):step(N.y,.1);
float painted=saturate(corridor+cellBlock+mainRecess)*(1-office)*step(abs(N.z),.5);''')
    code=code.replace('.06+frac((456-P.z)/400.0)*.40','.04+saturate((456-P.z)/456.0)*.43')
    node.set_editor_property('code',code);fixed+=1
assert fixed==2,fixed
M.recompile_material(wall);assert u.EditorAssetLibrary.save_loaded_asset(wall)
texture=m.texture('PrisonCeiling_OwnerReference_v1.png')
texture.set_editor_property('address_x',u.TextureAddress.TA_MIRROR)
texture.set_editor_property('address_y',u.TextureAddress.TA_MIRROR)
assert u.EditorAssetLibrary.save_loaded_asset(texture)
for path in paths[1:]:
    mat=u.load_asset(path);assert mat
    mat.modify();M.delete_all_material_expressions(mat)
    tex=m.expr(mat,u.MaterialExpressionTextureObject,texture=texture)
    pos=m.expr(mat,u.MaterialExpressionWorldPosition)
    normal=m.expr(mat,u.MaterialExpressionVertexNormalWS)
    def custom(code,kind):
        node=m.expr(mat,u.MaterialExpressionCustom,output_type=kind)
        inputs=[]
        for name in ['Tex','P','N']:
            i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
        m.prop(node,'inputs',inputs);m.prop(node,'code',code)
        for obj,name in [(tex,'Tex'),(pos,'P'),(normal,'N')]:m.link(obj,'',node,name)
        return node
    projection='''float3 w=pow(abs(N),8);w/=max(dot(w,1),.001);
float3 p=P/float3(600,400,400);
'''
    base=custom(projection+'''return Texture2DSample(Tex,TexSampler,p.yz).rgb*w.x+Texture2DSample(Tex,TexSampler,p.xz).rgb*w.y+Texture2DSample(Tex,TexSampler,p.xy).rgb*w.z;''',u.CustomMaterialOutputType.CMOT_FLOAT3)
    m.output(base,mat,u.MaterialProperty.MP_BASE_COLOR)
    m.output(m.scalar(mat,.73),mat,u.MaterialProperty.MP_ROUGHNESS)
    m.output(m.scalar(mat,0),mat,u.MaterialProperty.MP_METALLIC)
    relief=custom('''float3 a=abs(N);
float2 uv=a.z>.5?P.xy/float2(600,400):(a.x>a.y?P.yz/400:P.xz/float2(600,400));
float2 e=float2(1.0/1536,1.0/1024);float3 lum=float3(.299,.587,.114);
float du=dot(Texture2DSample(Tex,TexSampler,uv+float2(e.x,0)).rgb-Texture2DSample(Tex,TexSampler,uv-float2(e.x,0)).rgb,lum);
float dv=dot(Texture2DSample(Tex,TexSampler,uv+float2(0,e.y)).rgb-Texture2DSample(Tex,TexSampler,uv-float2(0,e.y)).rgb,lum);
float3 grad=a.z>.5?float3(du,dv,0):(a.x>a.y?float3(0,du,dv):float3(du,0,dv));
grad-=N*dot(grad,N);return normalize(N-grad*1.6);''',u.CustomMaterialOutputType.CMOT_FLOAT3)
    m.output(relief,mat,u.MaterialProperty.MP_NORMAL);m.prop(mat,'tangent_space_normal',False)
    M.recompile_material(mat);assert u.EditorAssetLibrary.save_loaded_asset(mat)
(ROOT/'Saved/recesses_ceiling_report.json').write_text(json.dumps(dict(backup=str(backup),wall_nodes_fixed=fixed,ceiling_materials=paths[1:],map_changed=False),indent=2))
u.log('GLIST_RECESSES_CEILING_READY')
