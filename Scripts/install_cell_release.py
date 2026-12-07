"""Install the guard control on the current Worn map without replacing the map."""
import sys
import re
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
import import_layout as layout
sys.path.insert(0,str(ROOT/'Content'/'Python'))
import cell_release_preview as behavior

FOLDER='Gameplay/Guard cell release'
MATS='/Game/Prison/Materials/'
ASSETS=u.EditorAssetLibrary
EDITOR=u.get_editor_subsystem(u.EditorActorSubsystem)
CUBE=u.load_asset('/Engine/BasicShapes/Cube.Cube')
CYLINDER=u.load_asset('/Engine/BasicShapes/Cylinder.Cylinder')

def material(name,color,glow=0,metal=0):
    full=MATS+name
    if ASSETS.does_asset_exist(full):
        return u.load_asset(full)
    mat=layout.assets.create_asset(name,MATS.rstrip('/'),u.Material,u.MaterialFactoryNew())
    tint=layout.expr(mat,u.MaterialExpressionConstant3Vector,constant=u.LinearColor(*color,1))
    layout.output(tint,mat,u.MaterialProperty.MP_BASE_COLOR)
    layout.output(layout.scalar(mat,.43),mat,u.MaterialProperty.MP_ROUGHNESS)
    layout.output(layout.scalar(mat,metal),mat,u.MaterialProperty.MP_METALLIC)
    if glow:
        emit=layout.expr(mat,u.MaterialExpressionMultiply,const_b=glow)
        layout.link(tint,'',emit,'A')
        layout.output(emit,mat,u.MaterialProperty.MP_EMISSIVE_COLOR)
    layout.matlib.recompile_material(mat)
    assert ASSETS.save_loaded_asset(mat)
    return mat

def add_tag(actor,tag):
    tags=list(actor.tags)
    if tag not in tags:
        actor.set_editor_property('tags',tags+[tag])

def install(move_start=True):
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().startswith('/Game/Maps/PrisonLayout_WallPreview_Worn.'),world.get_path_name()
    assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), 'Stop Play first.'
    by_label={actor.get_actor_label():actor for actor in EDITOR.get_all_level_actors()}
    steel=u.load_asset(MATS+'M_CellHall_BrushedSteelBeams')
    black=material('M_CellRelease_Housing',(.026,.031,.034),metal=.22)
    red=material('M_CellRelease_Red',(.49,.026,.017),glow=.8)
    green=material('M_CellRelease_Green',(.035,.48,.095),glow=1.2)
    grille=u.load_asset(MATS+'M_CellGate_WornGraphiteSteel')
    assert steel and black and red and green and grille and CUBE and CYLINDER

    def mesh(label,position,scale,mat,mesh_asset=CUBE,tag=None,block=False,invisible=False):
        actor=by_label.get(label)
        if not actor:
            actor=EDITOR.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*position))
            actor.set_actor_label(label)
        actor.modify()
        actor.set_folder_path(FOLDER)
        actor.set_actor_scale3d(u.Vector(*scale))
        actor.set_actor_location(u.Vector(*position),False,True)
        comp=actor.static_mesh_component
        comp.modify()
        comp.set_static_mesh(mesh_asset)
        comp.set_material(0,mat)
        comp.set_mobility(u.ComponentMobility.MOVABLE if tag in ('CellRelease.Moving','CellRelease.Button') else u.ComponentMobility.STATIC)
        comp.set_collision_profile_name('BlockAll' if block else 'NoCollision')
        if invisible:
            comp.set_editor_property('cast_shadow',False)
            actor.set_actor_hidden_in_game(True)
        if tag:
            add_tag(actor,tag)
        return actor

    def text(label,content,position,rotation,size,color,tag=None):
        actor=by_label.get(label)
        if not actor:
            actor=EDITOR.spawn_actor_from_class(u.TextRenderActor,u.Vector(*position),rotation)
            actor.set_actor_label(label)
        actor.modify()
        actor.set_folder_path(FOLDER)
        actor.set_actor_location(u.Vector(*position),False,True)
        actor.set_actor_rotation(rotation,False)
        comp=actor.text_render
        comp.set_horizontal_alignment(u.HorizTextAligment.EHTA_CENTER)
        comp.set_world_size(size)
        comp.set_text(content)
        comp.set_text_render_color(u.Color(*color,255))
        if tag:
            add_tag(actor,tag)

    # Low-profile desktop console beside the central keyboard.
    mesh('Cell Release Console | Housing',(1616,-2457,85.5),(.30,.39,.080),black,tag='CellRelease.Switch')
    mesh('Cell Release Console | Face',(1616,-2457,90.1),(.29,.375,.012),steel)
    mesh('Cell Release Console | Button Bezel',(1614,-2457,92.0),(.13,.13,.028),black,CYLINDER)
    mesh('Cell Release Console | Red Button',(1614,-2457,94),(.105,.105,.032),red,CYLINDER,'CellRelease.Button')
    mesh('Cell Release Console | Status Light',(1607,-2444,91.6),(.035,.062,.015),red,tag='CellRelease.Indicator')
    mesh('Cell Release Console | Help Plate',(1632,-2457,86),(.025,.35,.075),black)
    text('Cell Release Console | Instruction',behavior.caption(False),(1633.5,-2457,88.6),u.Rotator(yaw=0),3,(233,229,199),'CellRelease.Help')
    text('Cell Release Console | Status','LOCKED',(1633.5,-2457,84.8),u.Rotator(yaw=0),2.1,(243,113,91),'CellRelease.Status')

    groups={}
    for index,item in enumerate(layout.data['actors']):
        match=re.search(r'/Cell Facade [1-6]/Cell Gate ([1-6])/',item['path'])
        if match:
            groups.setdefault(int(match[1]),[]).append((index,item))
    assert len(groups)==6 and all(len(group)==13 for group in groups.values())
    for number,group in sorted(groups.items()):
        rail=next(item for _,item in group if item['name']=='Cell Gate Rail')
        face_x,center_y,_=rail['position']
        offset=-8.0 if face_x>1050 else 8.0
        for index,item in group:
            actor=by_label[f"{item['name']} [{index:04d}]"]
            actor.modify()
            actor.static_mesh_component.set_mobility(u.ComponentMobility.MOVABLE)
            actor.static_mesh_component.set_material(0,grille)
            x,y,z=item['position']
            actor.set_actor_location(u.Vector(x+offset,y,z),False,True)
            add_tag(actor,'CellRelease.Moving')
        blocker=mesh(f'Cell {number:02} | Moving door collision',(face_x+offset,center_y,124),(.075,1.10,2.45),black,
             tag='CellRelease.Moving',block=True,invisible=True)
        add_tag(blocker,'CellRelease.Collision')
        for suffix,delta,width in (('left',-140,160),('right',140,160)):
            mesh(f'Cell {number:02} | Fixed grille collision {suffix}',(face_x,center_y+delta,124),(.065,width/100,2.45),black,
                 block=True,invisible=True)
        rail_x=face_x+offset
        mesh(f'Cell {number:02} | Sliding door track',(rail_x,center_y-58,256),(.095,2.36,.043),grille)
    for index,item in enumerate(layout.data['actors']):
        if '/Cell Facade' in item['path'] and item['name'] in ('Cell Fixed Vertical Bar','Cell Fixed Rail','Cell Entry Steel Post'):
            actor=by_label[f"{item['name']} [{index:04d}]"]
            actor.modify()
            actor.static_mesh_component.modify()
            actor.static_mesh_component.set_material(0,grille)
    if move_start:
        start=next(actor for actor in by_label.values() if isinstance(actor,u.PlayerStart))
        start.modify()
        start.set_actor_location(u.Vector(1800,-2457,165),False,True)
        start.set_actor_rotation(u.Rotator(yaw=180),False)
    u.log('CELL_RELEASE_INSTALLED: 6 sliding doors and one desk console.')

if __name__=='__main__':
    install()
