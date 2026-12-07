"""Cool grey-green concrete and daylight fixture grading. Keeps geometry unchanged."""
import unreal as u,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
import import_layout as m

def build_surface(mid,ceiling=False,floor=False):
    src=next(s for s in m.data['materials'] if s['id']==mid)
    mat=u.load_asset('/Game/Prison/Materials/M_%03d_%s'%(mid,m.safe(src['name'])))
    if not ceiling and not floor:
        from wall_finish import build_wall
        return build_wall(mat,src)
    mat.modify();m.matlib.delete_all_material_expressions(mat)
    tex=m.texture(src['albedo']);sample,pin=m.triplanar(mat,tex,200 if floor else 240)
    rgb=m.expr(mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True);m.link(sample,pin,rgb,'')
    grey=m.expr(mat,u.MaterialExpressionDesaturation);m.link(rgb,'',grey,'')
    tint=[.33,.39,.36] if floor else ([.44,.50,.455] if ceiling else [.57,.64,.59])
    color=m.expr(mat,u.MaterialExpressionConstant3Vector,constant=u.LinearColor(*tint,1))
    mul=m.expr(mat,u.MaterialExpressionMultiply);m.link(grey,'',mul,'A');m.link(color,'',mul,'B');base=mul
    # Low-frequency staining and floor construction cuts, independent of UV stretching.
    detail=m.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT1)
    inp=u.CustomInput();inp.set_editor_property('input_name','P');m.prop(detail,'inputs',[inp])
    code='float v=0.94+0.045*sin(P.x*0.006+sin(P.y*0.004))*sin(P.z*0.009+P.y*0.005);'
    if floor:code+='float2 f=abs(frac(P.xy/200.0+0.5)-0.5)*200;v*=lerp(0.45,1.0,smoothstep(0.2,0.65,min(f.x,f.y)));'
    if ceiling:code+='float2 f=abs(frac(P.xy/300.0+0.5)-0.5)*300;v*=lerp(0.80,1.0,smoothstep(0.2,1.0,min(f.x,f.y)));'
    m.prop(detail,'code',code+'return v;');m.link(m.expr(mat,u.MaterialExpressionWorldPosition),'',detail,'P')
    mul=m.expr(mat,u.MaterialExpressionMultiply);m.link(base,'',mul,'A');m.link(detail,'',mul,'B');m.output(mul,mat,u.MaterialProperty.MP_BASE_COLOR)
    m.output(m.scalar(mat,0),mat,u.MaterialProperty.MP_METALLIC)
    rough=m.scalar(mat,.56 if ceiling else .66)
    if floor:
        rough_sample,rpin=m.triplanar(mat,m.texture(src['roughness'],linear=True),200)
        mask=m.expr(mat,u.MaterialExpressionComponentMask,r=True);m.link(rough_sample,rpin,mask,'')
        mult=m.expr(mat,u.MaterialExpressionMultiply,const_b=.24);m.link(mask,'',mult,'A')
        rough=m.expr(mat,u.MaterialExpressionAdd,const_b=.13);m.link(mult,'',rough,'A')
    m.output(rough,mat,u.MaterialProperty.MP_ROUGHNESS)
    # World-space normals softened toward the actual mesh normal: no oversized gravel.
    normal,npin=m.triplanar(mat,m.texture(src['normal'],normal=True),200 if floor else 240,normal=True)
    blend=m.expr(mat,u.MaterialExpressionLinearInterpolate,const_alpha=.28 if floor else (.12 if ceiling else .22))
    m.link(m.expr(mat,u.MaterialExpressionVertexNormalWS),'',blend,'A');m.link(normal,npin,blend,'B')
    norm=m.expr(mat,u.MaterialExpressionNormalize);m.link(blend,'',norm,'')
    m.output(norm,mat,u.MaterialProperty.MP_NORMAL);m.prop(mat,'tangent_space_normal',False)
    m.matlib.recompile_material(mat);u.EditorAssetLibrary.save_loaded_asset(mat)

def apply(lighting_only=False):
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.'),world.get_path_name()
    clean=not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    if not lighting_only:
        for mid,ceiling,floor in [(0,False,False),(10,False,True),(15,True,False)]:build_surface(mid,ceiling,floor)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    changed=0
    with u.ScopedEditorTransaction('Cool daylight concrete lighting'):
        for a in actors:
            if isinstance(a,(u.PointLight,u.SpotLight,u.RectLight,u.DirectionalLight)):
                c=a.light_component;c.modify()
                c.set_use_temperature(True)
                c.set_temperature(5500 if isinstance(a,u.DirectionalLight) else 4500)
                c.set_light_color(u.LinearColor(1,1,1,1))
                c.set_cast_shadows(True);changed+=1
            if isinstance(a,u.PostProcessVolume):
                a.modify();s=a.get_editor_property('settings')
                for key,val in [('auto_exposure_bias',-.25),('white_temp',6500.0),('bloom_intensity',.16),('lumen_scene_lighting_quality',3.0),('lumen_final_gather_quality',3.0)]:
                    s.set_editor_property('override_'+key,True);s.set_editor_property(key,val)
                a.set_editor_property('settings',s)
            if isinstance(a,u.ExponentialHeightFog):
                a.component.modify();a.component.set_editor_property('fog_density',.003)
    # Recolor fixture emission as well; screen materials are intentionally untouched.
    for mid in [3,8,9]:
        src=next(s for s in m.data['materials'] if s['id']==mid)
        mat=u.load_asset('/Game/Prison/Materials/M_%03d_%s'%(mid,m.safe(src['name'])))
        mat.modify()
        value=u.LinearColor(.085,.078,.068,1) if mid==8 else u.LinearColor(3.2,2.85,2.45,1)
        glow=m.expr(mat,u.MaterialExpressionConstant3Vector,constant=value)
        m.output(glow,mat,u.MaterialProperty.MP_EMISSIVE_COLOR)
        m.matlib.recompile_material(mat);u.EditorAssetLibrary.save_loaded_asset(mat)
    if clean:assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
    report={'surfaces':['dark damp concrete floor','worn grey green concrete walls with yellow corridor stripe','fine satin concrete ceiling'],'fixture_temperature_kelvin':4500,'sun_temperature_kelvin':5500,'exposure_compensation':-.25,'floor_roughness':[.13,.37],'wall_roughness':[.68,.85],'ceiling_roughness':.56,'lights_updated':changed,'saved':clean}
    (ROOT/'SourceAssets/cool_concrete_report.json').write_text(json.dumps(report,indent=2))
    u.log('GLIST_COOL_CONCRETE_READY '+json.dumps(report))

if __name__=='__main__':
    if '-run=pythonscript' in u.SystemLibrary.get_command_line().lower():
        assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
    apply()
