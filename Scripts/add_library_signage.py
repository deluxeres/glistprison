"""Place library stencils and A1/B2/C3 shelf labels in the current map."""
import datetime
import shutil
import sys
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Scripts'))
import import_layout as m
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
A=u.EditorAssetLibrary
M=u.MaterialEditingLibrary
commandlet='-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
if commandlet:assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.')
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(),'Stop Play first.'
backup=root/'Saved/Backups'/('library_signs_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
actors=ed.get_all_level_actors()
existing={a.get_actor_label():a for a in actors}

def decal_material(name,filename):
    path='/Game/Prison/Materials/'+name
    mat=u.load_asset(path)
    if mat:M.delete_all_material_expressions(mat)
    else:mat=m.assets.create_asset(name,'/Game/Prison/Materials',u.Material,u.MaterialFactoryNew())
    assert mat
    mat.set_editor_property('material_domain',u.MaterialDomain.MD_DEFERRED_DECAL)
    mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    texture=m.texture(filename)
    texture.set_editor_property('address_x',u.TextureAddress.TA_CLAMP)
    texture.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
    assert A.save_loaded_asset(texture)
    node=m.expr(mat,u.MaterialExpressionTextureSample,texture=texture)
    uv=m.expr(mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT2)
    inp=u.CustomInput();inp.set_editor_property('input_name','P');uv.set_editor_property('inputs',[inp])
    uv.set_editor_property('code', 'return float2(-(P.y+88)/310+.5,.5-(P.z-305)/105);' if 'English' in name else 'return float2((P.y+950)/118+.5,.5-(P.z-285)/132);')
    m.link(m.expr(mat,u.MaterialExpressionWorldPosition),'',uv,'P')
    m.link(uv,'',node,'UVs')
    opacity=m.expr(mat,u.MaterialExpressionMultiply,const_b=.90)
    m.link(node,'A',opacity,'A')
    assert M.connect_material_property(node,'RGB',u.MaterialProperty.MP_BASE_COLOR)
    m.output(opacity,mat,u.MaterialProperty.MP_OPACITY)
    m.output(m.scalar(mat,.84),mat,u.MaterialProperty.MP_ROUGHNESS)
    M.recompile_material(mat)
    assert A.save_loaded_asset(mat)
    return mat

library=decal_material('M_Library_Stencil_English','Library_Stencil_English.png')
emblem=decal_material('M_Library_Book_Laurel','Library_Book_Laurel.png')
# Preserve Unreal's font distance-field mask while adding chipped, lit paint.
number_path='/Game/Prison/Materials/M_Library_WornShelfNumbers'
number_mat=u.load_asset(number_path) if A.does_asset_exist(number_path) else A.duplicate_asset('/Engine/EngineMaterials/DefaultTextMaterialOpaque',number_path)
assert number_mat
if not any(n.get_editor_property('desc')=='Shelf paint wear' for n in M.get_material_expressions(number_mat)):
    glyph=M.get_material_property_input_node(number_mat,u.MaterialProperty.MP_OPACITY_MASK)
    assert glyph
    wear=m.expr(number_mat,u.MaterialExpressionCustom,output_type=u.CustomMaterialOutputType.CMOT_FLOAT4)
    wear.set_editor_property('desc','Shelf paint wear')
    inp=u.CustomInput();inp.set_editor_property('input_name','P');wear.set_editor_property('inputs',[inp])
    wear.set_editor_property('code','''float2 q=P.xz;
float2 grid=floor(q*3.1);
float chip=frac(sin(dot(grid,float2(127.1,311.7)))*43758.5453);
float patch=frac(sin(dot(floor(q*.45),float2(93.7,217.1)))*32768.3);
float scratch=frac(sin(dot(floor(q*float2(11,.7)),float2(17.2,83.8)))*19283.7);
float alpha=step(.12,chip)*step(.065,scratch)*lerp(.78,1,patch);
float3 paint=float3(.19,.157,.111)*lerp(.74,1.08,patch);
return float4(paint,alpha);''')
    m.link(m.expr(number_mat,u.MaterialExpressionWorldPosition),'',wear,'P')
    rgb=m.expr(number_mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True)
    alpha=m.expr(number_mat,u.MaterialExpressionComponentMask,r=False,g=False,b=False,a=True)
    m.link(wear,'',rgb,'');m.link(wear,'',alpha,'')
    mask=m.expr(number_mat,u.MaterialExpressionMultiply)
    m.link(glyph,'',mask,'A');m.link(alpha,'',mask,'B')
    m.output(rgb,number_mat,u.MaterialProperty.MP_BASE_COLOR)
    m.output(mask,number_mat,u.MaterialProperty.MP_OPACITY_MASK)
    m.output(m.scalar(number_mat,.88),number_mat,u.MaterialProperty.MP_ROUGHNESS)
    number_mat.set_editor_property('opacity_mask_clip_value',.45)
    M.recompile_material(number_mat)
    assert A.save_loaded_asset(number_mat)
with u.ScopedEditorTransaction('Library wall stencils and shelf identification'):
    for label,position,rotation,width,height,material in [
        ('Library | English wall stencil',u.Vector(-1484,-88,305),u.Rotator(yaw=180),310.,105.,library),
        ('Library | Book laurel emblem',u.Vector(84,-950,285),u.Rotator(yaw=0),118.,132.,emblem),
    ]:
        actor=existing.get(label)
        if actor is None:actor=ed.spawn_actor_from_class(u.DecalActor,position,rotation)
        actor.modify();actor.set_actor_label(label);actor.set_folder_path('Prison/Library/Signage')
        actor.set_actor_location(position,False,True);actor.set_actor_rotation(rotation,False)
        actor.decal.set_relative_rotation(u.Rotator(),False,True)
        actor.decal.set_decal_material(material)
        actor.decal.set_editor_property('decal_size',u.Vector(5,width/2,height/2))
        actor.decal.set_editor_property('fade_screen_size',0.0)
        actor.decal.set_editor_property('sort_order',4)
    shelves=[]
    for actor in actors:
        center,extent=actor.get_actor_bounds(False)
        if not (-1400<center.x<0 and -2200<center.y<-700):continue
        if any(c.static_mesh and 'Riveted_Iron_Bookshelf' in c.static_mesh.get_path_name() for c in actor.get_components_by_class(u.StaticMeshComponent)):
            shelves.append((center,extent))
    shelves.sort(key=lambda item:item[0].x)
    assert len(shelves)==3,len(shelves)
    for text,(center,extent) in zip(('A1','B2','C3'),shelves):
        label='Library | Shelf number '+text
        position=u.Vector(center.x,center.y+extent.y+.85,220)
        rotation=u.Rotator(yaw=90)
        actor=existing.get(label)
        if actor is None:actor=ed.spawn_actor_from_class(u.TextRenderActor,position,rotation)
        actor.modify();actor.set_actor_label(label);actor.set_folder_path('Prison/Library/Signage')
        actor.set_actor_location(position,False,True);actor.set_actor_rotation(rotation,False)
        component=actor.text_render
        component.set_text(text)
        component.set_text_material(number_mat)
        component.set_world_size(23)
        component.set_horizontal_alignment(u.HorizTextAligment.EHTA_CENTER)
        component.set_text_render_color(u.Color(172,162,136,255))
if not commandlet and not globals().get('LIBRARY_PREVIEW_ONLY',False):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('LIBRARY_SIGNAGE_READY: English stencil, laurel emblem, A1 B2 C3.')
