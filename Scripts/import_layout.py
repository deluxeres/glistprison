"""Run with UE 5.8 PythonScript commandlet. Assets remain separately editable."""
import unreal as u
import json, math, re, traceback
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'SourceAssets'
data=json.loads((SRC/'layout.json').read_text(encoding='utf-8-sig'))
# Older Unity exports contain all LOD renderers; keep the highest detail only.
data['actors']=[a for a in data['actors'] if not re.search(r'/LOD[1-9]/',a['path'])]
used_meshes={a['mesh'] for a in data['actors']}
data['meshes']=[g for g in data['meshes'] if g['id'] in used_meshes]
assets=u.AssetToolsHelpers.get_asset_tools()
editor=u.get_editor_subsystem(u.EditorActorSubsystem)
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
meshed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
matlib=u.MaterialEditingLibrary

def prop(obj,name,value):
    obj.set_editor_property(name,value)
def vector(v): return u.Vector(*v)
def safe(s): return re.sub(r'[^A-Za-z0-9_]', '_', s)[:70]
def log(s): u.log('GLIST_MIGRATION: '+s)

def import_obj(g):
    name='SM_%03d_%s'%(g['id'],safe(g['name']))
    dest='/Game/Prison/Meshes/'+name
    if u.EditorAssetLibrary.does_asset_exist(dest): return u.load_asset(dest)
    path=SRC/(name+'.obj')
    lines=['o '+name]
    for v in g['vertices']: lines.append('v %.9g %.9g %.9g'%(v['z']*100,-v['x']*100,v['y']*100))
    normals=g.get('normals',[])
    for n in normals: lines.append('vn %.9g %.9g %.9g'%(n['z'],-n['x'],n['y']))
    uv=g.get('uv',[])
    for i in range(len(g['vertices'])):
        t=uv[i] if i<len(uv) else {'x':0,'y':0}
        lines.append('vt %.9g %.9g'%(t['x'],t['y']))
    for si,section in enumerate(g['sections']):
        lines.append('g section_'+str(si))
        lines.append('usemtl slot_'+str(si))
        a=section['triangles']
        for i in range(0,len(a),3):
            indices=[a[i]+1,a[i+2]+1,a[i+1]+1]
            lines.append('f '+' '.join(('%d/%d/%d'%(j,j,j)) if normals else ('%d/%d'%(j,j)) for j in indices))
    path.write_text('\n'.join(lines))
    task=u.AssetImportTask()
    task.filename=str(path)
    task.destination_path='/Game/Prison/Meshes'
    task.destination_name=name
    task.automated=True
    task.save=True
    opts=u.FbxImportUI()
    opts.import_mesh=True
    opts.import_materials=False
    opts.import_textures=False
    opts.automated_import_should_detect_type=False
    opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    opts.static_mesh_import_data.set_editor_property('convert_scene',False)
    opts.static_mesh_import_data.set_editor_property('convert_scene_unit',False)
    opts.static_mesh_import_data.set_editor_property('combine_meshes',True)
    opts.static_mesh_import_data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task.options=opts
    task.factory=u.FbxFactory()
    assets.import_asset_tasks([task])
    mesh=u.load_asset(dest)
    if not mesh: raise RuntimeError('Mesh import failed: '+dest)
    body=mesh.get_editor_property('body_setup')
    body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    u.EditorAssetLibrary.save_loaded_asset(mesh)
    return mesh

textures={}
def texture(name,normal=False,linear=False):
    if not name:return None
    if name in textures:return textures[name]
    dest='/Game/Prison/Textures/'+Path(name).stem
    tex=u.load_asset(dest) if u.EditorAssetLibrary.does_asset_exist(dest) else None
    if tex is None:
        task=u.AssetImportTask();task.filename=str(SRC/name);task.destination_path='/Game/Prison/Textures';task.automated=True;task.save=True
        assets.import_asset_tasks([task]);tex=u.load_asset(dest)
    if not tex:raise RuntimeError('Texture missing '+name)
    prop(tex,'srgb',not (normal or linear))
    if normal:prop(tex,'compression_settings',u.TextureCompressionSettings.TC_NORMALMAP)
    if linear:prop(tex,'compression_settings',u.TextureCompressionSettings.TC_MASKS)
    textures[name]=tex
    return tex

def expr(mat,cls,**kwargs):
    e=matlib.create_material_expression(mat,cls)
    for k,v in kwargs.items():prop(e,k,v)
    return e
def link(a,out,b,pin):
    if not matlib.connect_material_expressions(a,out,b,pin):
        raise RuntimeError('Invalid material connection: '+a.get_class().get_name()+'.'+out+' -> '+b.get_class().get_name()+'.'+pin+'; inputs='+str(matlib.get_material_expression_input_names(b)))
def scalar(mat,value):return expr(mat,u.MaterialExpressionConstant,r=value)
def output(e,mat,p):matlib.connect_material_property(e,'',p)

def triplanar(mat,tex,repeat,normal=False):
    obj=expr(mat,u.MaterialExpressionTextureObject,texture=tex)
    if normal:
        fn=expr(mat,u.MaterialExpressionMaterialFunctionCall)
        fn.set_material_function(u.load_asset('/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedNormal.WorldAlignedNormal'))
        size=expr(mat,u.MaterialExpressionConstant3Vector,constant=u.LinearColor(repeat,repeat,repeat,1))
        link(obj,'',fn,'TextureObject');link(size,'',fn,'TextureSize')
        return fn,'XYZ Texture'
    custom=expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT4)
    inputs=[]
    for name in ['Tex','P','N']:
        i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
    prop(custom,'inputs',inputs)
    prop(custom,'code',f'''float3 w=pow(abs(N),4);w/=max(dot(w,1),0.001);
float3 p=P/{repeat:.6f};
return Texture2DSample(Tex,TexSampler,p.yz)*w.x+Texture2DSample(Tex,TexSampler,p.xz)*w.y+Texture2DSample(Tex,TexSampler,p.xy)*w.z;''')
    link(obj,'',custom,'Tex');link(expr(mat,u.MaterialExpressionWorldPosition),'',custom,'P');link(expr(mat,u.MaterialExpressionVertexNormalWS),'',custom,'N')
    return custom,''

def make_material(m):
    name='M_%03d_%s'%(m['id'],safe(m['name']))
    path='/Game/Prison/Materials/'+name
    if u.EditorAssetLibrary.does_asset_exist(path):
        mat=u.load_asset(path)
        if not globals().get('REBUILD_MATERIALS',False):return mat
        matlib.delete_all_material_expressions(mat)
    else:mat=assets.create_asset(name,'/Game/Prison/Materials',u.Material,u.MaterialFactoryNew())
    n=m['name'].lower();shader=m['shader'].lower()
    floor='polished concrete' in shader
    wall='wall concrete' in shader or 'worn' in n or 'ceiling' in n
    pipe='pipe' in n
    glass='glass' in n and 'bulb' not in n
    color=m['color'];rgb=[min(color[c],1) for c in ['r','g','b']]
    if wall:rgb=[.68,.7,.71] if 'ceiling' not in n else [.74,.75,.76]
    if pipe:rgb=[.95,.98,1]
    base=expr(mat,u.MaterialExpressionConstant3Vector,constant=u.LinearColor(*rgb,1))
    repeat=max(m.get('meters',2),.2)*100
    if m.get('albedo'):
        tex=texture(m['albedo']);sample,pin=triplanar(mat,tex,repeat)
        rgbmask=expr(mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True)
        link(sample,pin,rgbmask,'')
        mult=expr(mat,u.MaterialExpressionMultiply);link(base,'',mult,'A');link(rgbmask,'',mult,'B');base=mult
    if floor:
        joints=expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT1)
        i=u.CustomInput();i.set_editor_property('input_name','P');prop(joints,'inputs',[i])
        prop(joints,'code','float2 f=abs(frac(P.xy/200.0+0.5)-0.5)*200;return lerp(0.23,1.0,smoothstep(0.2,0.65,min(f.x,f.y)));')
        link(expr(mat,u.MaterialExpressionWorldPosition),'',joints,'P')
        mult=expr(mat,u.MaterialExpressionMultiply);link(base,'',mult,'A');link(joints,'',mult,'B');base=mult
    output(base,mat,u.MaterialProperty.MP_BASE_COLOR)
    rough=max(.16,min(.85,1-m.get('smoothness',.3)))
    if floor:rough=.3
    if wall:rough=.64 if 'ceiling' not in n else .43
    if pipe:rough=.33
    output(scalar(mat,rough),mat,u.MaterialProperty.MP_ROUGHNESS)
    metal=.85 if pipe else m.get('metallic',0)
    output(scalar(mat,metal),mat,u.MaterialProperty.MP_METALLIC)
    if m.get('roughness'):
        sample,pin=triplanar(mat,texture(m['roughness'],linear=True),repeat)
        mask=expr(mat,u.MaterialExpressionComponentMask,r=True);link(sample,pin,mask,'')
        mult=expr(mat,u.MaterialExpressionMultiply,const_b=.52);link(mask,'',mult,'A')
        add=expr(mat,u.MaterialExpressionAdd,const_b=.18);link(mult,'',add,'A');output(add,mat,u.MaterialProperty.MP_ROUGHNESS)
    if m.get('packed'):
        sample,pin=triplanar(mat,texture(m['packed'],linear=True),repeat)
        mask=expr(mat,u.MaterialExpressionComponentMask,a=True);link(sample,pin,mask,'')
        inv=expr(mat,u.MaterialExpressionOneMinus);link(mask,'',inv,'');output(inv,mat,u.MaterialProperty.MP_ROUGHNESS)
    if m.get('normal'):
        sample,pin=triplanar(mat,texture(m['normal'],normal=True),repeat,normal=True)
        matlib.connect_material_property(sample,pin,u.MaterialProperty.MP_NORMAL)
        prop(mat,'tangent_space_normal',False)
    em=m.get('emission',{})
    if 'bulb' in n or 'emissive' in n or max([em.get(c,0) for c in ['r','g','b']])>.2:
        vals=[em.get(c,0) for c in ['r','g','b']]
        if max(vals)<.2:vals=[4,2.4,1.1]
        glow=expr(mat,u.MaterialExpressionConstant3Vector,constant=u.LinearColor(*vals,1));output(glow,mat,u.MaterialProperty.MP_EMISSIVE_COLOR)
    if glass:
        prop(mat,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
        prop(mat,'two_sided',True)
        output(scalar(mat,.2),mat,u.MaterialProperty.MP_OPACITY)
    matlib.recompile_material(mat)
    u.EditorAssetLibrary.save_loaded_asset(mat)
    return mat

def build():
    world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
    if not world:raise RuntimeError('Could not create an isolated blank Unreal world')
    meshes={g['id']:import_obj(g) for g in data['meshes']}
    mats={m['id']:make_material(m) for m in data['materials']}
    log('meshes and materials imported')
    count=0
    for a in data['actors']:
        actor=editor.spawn_actor_from_class(u.StaticMeshActor,vector(a['position']),u.Quat(*a['rotation']).rotator())
        actor.set_actor_label(a['name']+' [%04d]'%count)
        parts=a['path'].split('/')
        actor.set_folder_path('Prison/'+safe(parts[1] if len(parts)>2 else parts[0]))
        actor.set_actor_scale3d(vector(a['scale']))
        comp=actor.static_mesh_component;comp.set_static_mesh(meshes[a['mesh']])
        comp.set_mobility(u.ComponentMobility.STATIC)
        for i,mid in enumerate(a['materials']):
            if mid in mats:comp.set_material(i,mats[mid])
        comp.set_collision_profile_name('BlockAll' if a['collision'] else 'NoCollision')
        count+=1
    log('placed %d mesh actors'%count)
    light_count=0
    for l in data['lights']:
        if l['intensity']<.1:continue
        spot=l['type']=='Spot'
        cls=u.SpotLight if spot else u.PointLight
        d=l['direction']
        rot=u.Rotator(pitch=math.degrees(math.atan2(d[2],math.hypot(d[0],d[1]))),yaw=math.degrees(math.atan2(d[1],d[0])),roll=0) if spot else u.Rotator()
        actor=editor.spawn_actor_from_class(cls,vector(l['position']),rot)
        actor.set_actor_label(l['name']);actor.set_folder_path('Lighting/Fixtures')
        c=actor.light_component;c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units',u.LightUnits.LUMENS)
        c.set_intensity(min(l['intensity']*150,2400))
        c.set_attenuation_radius(l['range'])
        c.set_cast_shadows(True)
        c.set_source_radius(8)
        c.set_use_temperature(l['useTemperature'])
        c.set_temperature(l['temperature'])
        c.set_light_color(u.LinearColor(l['color']['r'],l['color']['g'],l['color']['b'],1))
        c.set_indirect_lighting_intensity(1.2)
        if spot:
            c.set_outer_cone_angle(min(l['angle']/2,80));c.set_inner_cone_angle(min(l['inner']/2,60))
        c.set_volumetric_scattering_intensity(.5)
        light_count+=1
    sun=editor.spawn_actor_from_class(u.DirectionalLight,u.Vector(0,0,1000),u.Rotator(pitch=-35,yaw=-30,roll=0))
    sun.set_actor_label('Exterior Evening Sun');sun.set_folder_path('Lighting/Environment')
    sun.light_component.set_mobility(u.ComponentMobility.MOVABLE);sun.light_component.set_intensity(1.5)
    sun.light_component.set_editor_property('atmosphere_sun_light',True)
    sky=editor.spawn_actor_from_class(u.SkyAtmosphere,u.Vector());sky.set_folder_path('Lighting/Environment')
    skylight=editor.spawn_actor_from_class(u.SkyLight,u.Vector(0,0,500));skylight.set_folder_path('Lighting/Environment')
    skylight.light_component.set_mobility(u.ComponentMobility.MOVABLE)
    skylight.light_component.set_editor_property('real_time_capture',True)
    skylight.light_component.set_intensity(.6)
    fog=editor.spawn_actor_from_class(u.ExponentialHeightFog,u.Vector(0,0,-200));fog.set_folder_path('Lighting/Environment')
    fc=fog.component;prop(fc,'fog_density',.007);prop(fc,'enable_volumetric_fog',True)
    prop(fc,'volumetric_fog_scattering_distribution',.2)
    volume=editor.spawn_actor_from_class(u.PostProcessVolume,u.Vector())
    volume.set_actor_label('Lumen - Dynamic Interior');volume.set_folder_path('Lighting/Environment');prop(volume,'unbound',True)
    settings=volume.get_editor_property('settings')
    for key,value in [('dynamic_global_illumination_method',u.DynamicGlobalIlluminationMethod.LUMEN),('reflection_method',u.ReflectionMethod.LUMEN),('auto_exposure_method',u.AutoExposureMethod.AEM_MANUAL),('auto_exposure_bias',1.0),('bloom_intensity',.35),('lumen_scene_lighting_quality',2.0),('lumen_final_gather_quality',2.0)]:
        prop(settings,'override_'+key,True);prop(settings,key,value)
    prop(settings,'auto_exposure_apply_physical_camera_exposure',False)
    prop(settings,'override_auto_exposure_apply_physical_camera_exposure',True)
    prop(volume,'settings',settings)
    start=editor.spawn_actor_from_class(u.PlayerStart,vector(data['spawn']),u.Rotator(pitch=0,yaw=180,roll=0))
    start.set_actor_label('Cell 1 - First Person Inspection Spawn');start.set_folder_path('Gameplay')
    if not u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout'):
        raise RuntimeError('Failed to save PrisonLayout map')
    import sys
    sys.path.insert(0,str(ROOT/'Scripts'))
    from render_setup import apply_rect_lights
    apply_rect_lights()
    from cool_concrete import apply as apply_cool_concrete
    apply_cool_concrete()
    from niche_fill import apply as apply_niche_fill
    apply_niche_fill()
    u.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    report={'source':'Unity PrisonLayout runtime export','mesh_actors':count,'unique_meshes':len(meshes),'materials':len(mats),'lights':light_count,'spawn_cm':data['spawn'],'scale':'1 Unity meter = 100 Unreal centimeters','lumen':True,'mechanics_ported':False}
    (ROOT/'SourceAssets/migration_report.json').write_text(json.dumps(report,indent=2))
    log('SUCCESS '+json.dumps(report))

if __name__=='__main__':
    try:build()
    except Exception:
        (ROOT/'SourceAssets/migration_error.txt').write_text(traceback.format_exc())
        raise
