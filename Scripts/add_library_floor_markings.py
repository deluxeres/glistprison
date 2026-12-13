"""Add worn yellow floor outlines around library shelving in the open map."""
import datetime
import json
import shutil
from pathlib import Path
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
M=u.MaterialEditingLibrary
A=u.EditorAssetLibrary
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
preview=globals().get('LIBRARY_PREVIEW_ONLY',False)
commandlet='-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
if commandlet:
    assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.')
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), 'Stop Play first.'
folder='/Game/Prison/Materials'
path=folder+'/M_Library_FloorSafetyPaint'
material=u.load_asset(path) if A.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset('M_Library_FloorSafetyPaint',folder,u.Material,u.MaterialFactoryNew())
assert material
M.delete_all_material_expressions(material)
if material:
    material.set_editor_property('material_domain',u.MaterialDomain.MD_DEFERRED_DECAL)
    material.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    def expr(cls,**properties):
        node=M.create_material_expression(material,cls)
        for key,value in properties.items():node.set_editor_property(key,value)
        return node
    def connect(a,pin,b,input_name):
        assert M.connect_material_expressions(a,pin,b,input_name)
    node=expr(u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT4)
    inputs=[]
    for key in ('P','Center','Extent','Tex'):
        item=u.CustomInput();item.set_editor_property('input_name',key);inputs.append(item)
    node.set_editor_property('inputs',inputs)
    node.set_editor_property('code','''
float2 q=abs(P.xy-Center.xy);
float2 edges=Extent.xy-q;
float aa=max(max(fwidth(P.x),fwidth(P.y)),.08);
float inside=smoothstep(-aa,aa,min(edges.x,edges.y));
float border=inside*(1-smoothstep(5-aa,5+aa,min(edges.x,edges.y)));
float2 uv=float2((P.x+P.y*.73)/424.8,.5763+(frac(P.x*.007+P.y*.011)-.5)*.045);
float3 paint=Texture2DSample(Tex,TexSampler,uv).rgb;
float hue=saturate((paint.r-paint.b)*5);
float chip=frac(sin(dot(floor(P.xy*1.6),float2(127.1,311.7)))*43758.5453);
float wear=lerp(.83,1,smoothstep(.04,.18,chip));
return float4(paint,border*lerp(.33,.90,hue)*wear);
''')
    connect(expr(u.MaterialExpressionWorldPosition),'',node,'P')
    connect(expr(u.MaterialExpressionVectorParameter,parameter_name='OutlineCenter',default_value=u.LinearColor(0,0,0,0)),'',node,'Center')
    connect(expr(u.MaterialExpressionVectorParameter,parameter_name='OutlineExtent',default_value=u.LinearColor(50,200,0,0)),'',node,'Extent')
    texture=u.load_asset('/Game/Prison/Textures/PrisonWall_OwnerReference_v4')
    assert texture
    connect(expr(u.MaterialExpressionTextureObject,texture=texture),'',node,'Tex')
    color=expr(u.MaterialExpressionComponentMask,r=True,g=True,b=True)
    alpha=expr(u.MaterialExpressionComponentMask,r=False,g=False,b=False,a=True)
    connect(node,'',color,'');connect(node,'',alpha,'')
    assert M.connect_material_property(color,'',u.MaterialProperty.MP_BASE_COLOR)
    assert M.connect_material_property(alpha,'',u.MaterialProperty.MP_OPACITY)
    assert M.connect_material_property(expr(u.MaterialExpressionConstant,r=.73),'',u.MaterialProperty.MP_ROUGHNESS)
    M.recompile_material(material)
    if not preview:assert A.save_loaded_asset(material)

shelves=[]
existing={a.get_actor_label():a for a in ed.get_all_level_actors()}
for actor in list(existing.values()):
    p,e=actor.get_actor_bounds(False)
    if not (-1515<p.x<115 and -2215<p.y<315):continue
    if any(c.static_mesh and 'Riveted_Iron_Bookshelf' in c.static_mesh.get_path_name() for c in actor.get_components_by_class(u.StaticMeshComponent)):
        shelves.append((actor,p,e))
assert len(shelves)==6,len(shelves)
islands=sorted((s for s in shelves if s[1].x>-1400),key=lambda s:s[1].x)
wall=[s for s in shelves if s[1].x<=-1400]
assert len(islands)==3 and len(wall)==3
# The floor may have been replaced or raised since the decals were first placed.
for actor in list(existing.values()):
    p,e=actor.get_actor_bounds(False)
    if p.x+e.x<-1515 or p.x-e.x>115 or p.y+e.y<-2215 or p.y-e.y>315:continue
    if e.z>35 or abs(p.z)>40:continue
    for c in actor.get_components_by_class(u.StaticMeshComponent):
        c.modify();c.set_editor_property('receives_decals',True)
clearance=40.0
rectangles=[]
for _,p,e in islands:
    rectangles.append((p.x-e.x-clearance,p.y-e.y-clearance,p.x+e.x+clearance,p.y+e.y+clearance))
rectangles.append((max(-1481,min(p.x-e.x for _,p,e in wall)-clearance),min(p.y-e.y for _,p,e in wall)-clearance,max(p.x+e.x for _,p,e in wall)+clearance,max(p.y+e.y for _,p,e in wall)+clearance))
backup=ROOT/'Saved/Backups'/('library_markings_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
with u.ScopedEditorTransaction('Library shelving floor outlines'):
    for index,(xmin,ymin,xmax,ymax) in enumerate(rectangles,1):
        cx,cy=(xmin+xmax)/2,(ymin+ymax)/2
        hx,hy=(xmax-xmin)/2,(ymax-ymin)/2
        name=f'MI_Library_FloorSafetyPaint_{index:02d}'
        mi=u.load_asset(folder+'/'+name) if A.does_asset_exist(folder+'/'+name) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        M.set_material_instance_parent(mi,material)
        M.set_material_instance_vector_parameter_value(mi,'OutlineCenter',u.LinearColor(cx,cy,0,0))
        M.set_material_instance_vector_parameter_value(mi,'OutlineExtent',u.LinearColor(hx,hy,0,0))
        if not preview:assert A.save_loaded_asset(mi)
        label=f'Library | Shelf floor outline {index:02d}'
        decal=existing.get(label)
        if not decal:
            decal=ed.spawn_actor_from_class(u.DecalActor,u.Vector(cx,cy,.5),u.Rotator(pitch=-90))
        decal.modify();decal.set_actor_label(label);decal.set_folder_path('Prison/Library/Floor markings')
        hit=u.SystemLibrary.line_trace_single(world,u.Vector(xmax-2.5,cy,45),u.Vector(xmax-2.5,cy,-45),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[s[0] for s in shelves],u.DrawDebugTrace.NONE,True)
        result=hit.to_tuple()
        floor_z=result[5].z if result[0] else 0.0
        decal.set_actor_location(u.Vector(cx,cy,floor_z+1.0),False,True)
        decal.set_actor_scale3d(u.Vector(1,1,1))
        decal.set_actor_hidden_in_game(False)
        decal.set_is_temporarily_hidden_in_editor(False)
        decal.set_actor_rotation(u.Rotator(pitch=-90),False)
        component=decal.decal
        component.set_decal_material(mi)
        component.set_visibility(True)
        component.set_hidden_in_game(False)
        component.set_editor_property('decal_size',u.Vector(12,max(hx,hy)+5,max(hx,hy)+5))
        component.set_editor_property('fade_screen_size',0.0)
        component.set_editor_property('sort_order',3)
if not commandlet and not globals().get("LIBRARY_PREVIEW_ONLY",False):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(ROOT/'Saved/library_floor_markings_report.json').write_text(json.dumps({'rectangles':rectangles,'line_width_cm':5,'clearance_cm':clearance,'saved_map':not commandlet},indent=2))
u.log('LIBRARY_FLOOR_MARKINGS_READY: 3 island outlines and one wall-bank outline; width 5cm.')
