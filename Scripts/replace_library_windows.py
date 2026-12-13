"""Replace library bars with the existing kitchen window and its glass."""
import datetime
import shutil
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
commandlet='-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
if commandlet:assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.')
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(),'Stop Play first.'
actors=ed.get_all_level_actors()
by_name={a.get_name():a for a in actors}
by_label={a.get_actor_label():a for a in actors}
source=by_name['StaticMeshActor_2242']
glass=by_name['StaticMeshActor_2304']
assert '/Props/kitchen/Meshy_AI_model_' in source.static_mesh_component.static_mesh.get_path_name()
assert 'Observation Glass' in glass.get_actor_label()
backup=root/'Saved/Backups'/('library_kitchen_windows_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')

def fit_vertical(actor,bottom,top):
    center,extent=actor.get_actor_bounds(False)
    ratio=(top-bottom)/(2*extent.z)
    scale=actor.get_actor_scale3d()
    pos=actor.get_actor_location()
    new_z=(bottom+top)/2+(pos.z-center.z)*ratio
    actor.modify()
    actor.set_actor_scale3d(u.Vector(scale.x,scale.y,scale.z*ratio))
    actor.set_actor_location(u.Vector(pos.x,pos.y,new_z),False,True)
    actual,bounds=actor.get_actor_bounds(False)
    assert abs(actual.z-bounds.z-bottom)<.1 and abs(actual.z+bounds.z-top)<.1

with u.ScopedEditorTransaction('Kitchen windows in library'):
    for number,x in enumerate((-1100.,-480.),1):
        for original,suffix in ((source,'Frame and bars'),(glass,'Glass')):
            label=f'Library | Kitchen window {number:02d} | {suffix}'
            target=by_label.get(label)
            if not target:
                target=ed.spawn_actor_from_class(u.StaticMeshActor,original.get_actor_location(),original.get_actor_rotation())
                assert target
            comp=target.static_mesh_component
            src=original.static_mesh_component
            comp.modify()
            comp.set_static_mesh(src.static_mesh)
            for slot in range(src.get_num_materials()):
                comp.set_material(slot,src.get_material(slot))
            comp.set_collision_profile_name(src.get_collision_profile_name())
            comp.set_editor_property('cast_shadow',src.get_editor_property('cast_shadow'))
            target.modify()
            target.set_actor_label(label)
            target.set_folder_path('Prison/Library/Windows')
            target.set_actor_scale3d(original.get_actor_scale3d())
            rotation=original.get_actor_rotation()
            target.set_actor_rotation(u.Rotator(pitch=rotation.pitch,yaw=rotation.yaw+180,roll=rotation.roll),False)
            src_center,_=original.get_actor_bounds(False)
            desired=u.Vector(x-(src_center.x-400),-2200-(src_center.y-2200),src_center.z)
            center,_=target.get_actor_bounds(False)
            pos=target.get_actor_location()
            target.set_actor_location(pos+(desired-center),False,True)
            assert target.static_mesh_component.static_mesh==original.static_mesh_component.static_mesh
            for slot in range(original.static_mesh_component.get_num_materials()):
                assert target.static_mesh_component.get_material(slot)==original.static_mesh_component.get_material(slot)
    # Match the sill/head heights of both openings to the kitchen assembly.
    for name in ('StaticMeshActor_589','StaticMeshActor_1666'):
        fit_vertical(by_name[name],0,184.8)
    for name in ('StaticMeshActor_648','StaticMeshActor_1863'):
        fit_vertical(by_name[name],375.2,456)
    removed=0
    for actor in actors:
        center,extent=actor.get_actor_bounds(False)
        if (-1250<center.x<-350 and -2220<center.y<-2180
            and actor.get_actor_label().startswith(('Window iron bar','Window frame stile','Window crossbar'))):
            assert ed.destroy_actor(actor)
            removed+=1
    assert removed==0 or 26<=removed<=40,removed
if not commandlet and not globals().get('LIBRARY_PREVIEW_ONLY',False):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('LIBRARY_KITCHEN_WINDOWS_READY: two copied kitchen frames with glass; equal openings; retired bars='+str(removed))
