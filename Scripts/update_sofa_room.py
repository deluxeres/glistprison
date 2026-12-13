"""Apply corridor walls and library windows to the west lounge (sofa room)."""
import datetime,shutil
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
E=u.get_editor_subsystem(u.EditorActorSubsystem)
W=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.'),'Open PrisonLayout first.'
assert not W.get_game_world(),'Stop Play first.'
preview=globals().get('ROOM_PREVIEW_ONLY',False)
actors=E.get_all_level_actors()
by_name={a.get_name():a for a in actors}
by_label={a.get_actor_label():a for a in actors}
sources=[by_label.get('Library | Kitchen window 01 | '+part) for part in ('Frame and bars','Glass')]
assert all(sources),'Library window frame or glass is missing.'
for a in sources:assert a.static_mesh_component.static_mesh
bottoms=[by_name[n] for n in ('StaticMeshActor_3','StaticMeshActor_1908')]
tops=[by_name[n] for n in ('StaticMeshActor_1293','StaticMeshActor_1710')]
for a in bottoms+tops:assert a.get_actor_label().startswith('Window reveal concrete')
mat_path='/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded'
mat=u.load_asset(mat_path);assert mat
M=u.MaterialEditingLibrary
marker='uv=lerp(plainUV,uv,painted);'
nodes=[n for n in M.get_material_expressions(mat) if isinstance(n,u.MaterialExpressionCustom) and marker in n.get_editor_property('code')]
assert len(nodes)==2,len(nodes)
backup=root/'Saved/Backups'/('sofa_room_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
for rel in ('Content/Maps/PrisonLayout.umap','Content/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded.uasset'):
    shutil.copy2(root/rel,backup/Path(rel).name)
addition='''
// West lounge / sofa room: interior wall faces and concrete reveals.
float sofaRoom=step(-2915,P.x)*step(P.x,-1485)*step(-2215,P.y)*step(P.y,315)*step(abs(N.z),.5);
if(P.x<-2880 && abs(N.x)>.5) sofaRoom*=step(.5,N.x);
if(P.x>-1520 && abs(N.x)>.5) sofaRoom*=step(.5,-N.x);
if(P.y<-2180 && abs(N.y)>.5) sofaRoom*=step(.5,N.y);
if(P.y>280 && abs(N.y)>.5) sofaRoom*=step(.5,-N.y);
painted=max(painted,sofaRoom);
'''
def fit_vertical(actor,bottom,top):
    p,e=actor.get_actor_bounds(False)
    ratio=(top-bottom)/(e.z*2)
    location=actor.get_actor_location();scale=actor.get_actor_scale3d()
    actor.modify()
    actor.set_actor_scale3d(u.Vector(scale.x,scale.y,scale.z*ratio))
    actor.set_actor_location(u.Vector(location.x,location.y,(bottom+top)/2+(location.z-p.z)*ratio),False,True)
    p,e=actor.get_actor_bounds(False)
    assert abs(p.z-e.z-bottom)<.1 and abs(p.z+e.z-top)<.1
with u.ScopedEditorTransaction('Corridor finish and library windows in sofa room'):
    mat.modify()
    for node in nodes:
        code=node.get_editor_property('code')
        if '// West lounge / sofa room:' not in code:
            node.modify();node.set_editor_property('code',code.replace(marker,addition+marker))
    M.recompile_material(mat)
    for number,x in enumerate((-2450.,-1830.),1):
        for original,part in zip(sources,('Frame and bars','Glass')):
            label=f'Sofa room | Library window {number:02d} | {part}'
            target=by_label.get(label)
            if target is None:target=E.spawn_actor_from_class(u.StaticMeshActor,u.Vector())
            assert target
            target.modify();target.set_actor_label(label);target.set_folder_path('Prison/Lounge/Windows')
            src=original.static_mesh_component;component=target.static_mesh_component
            component.modify();component.set_static_mesh(src.static_mesh)
            for i in range(src.get_num_materials()):component.set_material(i,src.get_material(i))
            component.set_collision_profile_name(src.get_collision_profile_name())
            component.set_editor_property('cast_shadow',src.get_editor_property('cast_shadow'))
            target.set_actor_rotation(original.get_actor_rotation(),False)
            target.set_actor_scale3d(original.get_actor_scale3d())
            target.set_actor_location(original.get_actor_location()+u.Vector(x+1100,0,0),False,True)
            target.set_actor_hidden_in_game(False)
    for actor in bottoms:fit_vertical(actor,0,184.8)
    for actor in tops:fit_vertical(actor,375.2,456)
    retired=0
    for actor in actors:
        p,e=actor.get_actor_bounds(False)
        if -2600<p.x<-1700 and -2220<p.y<-2180 and actor.get_actor_label().startswith(('Window iron bar','Window frame stile','Window crossbar')):
            assert E.destroy_actor(actor);retired+=1
    assert retired==0 or 26<=retired<=40,retired
if not preview:
    assert u.EditorAssetLibrary.save_loaded_asset(mat)
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('SOFA_ROOM_FINISH_READY: corridor wall paint, two library windows with glass; retired bars='+str(retired))
