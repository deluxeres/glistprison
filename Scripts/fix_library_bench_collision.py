"""Use exact static furniture collision so the inmate can land on library benches."""
import datetime,shutil
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
E=u.get_editor_subsystem(u.EditorActorSubsystem)
W=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.')
assert not W.get_game_world(),'Stop Play first.'
targets=[]
for actor in E.get_all_level_actors():
    p=actor.get_actor_location()
    if not (-1515<p.x<115 and -2215<p.y<315):continue
    for component in actor.get_components_by_class(u.StaticMeshComponent):
        mesh=component.static_mesh
        if mesh and 'Industrial_Picnic_Table' in mesh.get_name():targets.append((actor,component,mesh))
assert len(targets)==2,'Expected two library picnic tables; found '+str(len(targets))
backup=root/'Saved/Backups'/('library_benches_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
dest='/Game/Prison/Meshes/SM_Industrial_Picnic_Table_LibraryWalkable'
A=u.EditorAssetLibrary
mesh=u.load_asset(dest) if A.does_asset_exist(dest) else A.duplicate_asset(targets[0][2].get_path_name(),dest)
assert mesh
mesh.modify()
body=mesh.get_editor_property('body_setup')
assert body
body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
assert A.save_loaded_asset(mesh)
with u.ScopedEditorTransaction('Fix library bench landing collision'):
    for actor,component,_ in targets:
        actor.modify();component.modify()
        component.set_static_mesh(None)
        component.set_static_mesh(mesh)
        component.set_collision_profile_name('BlockAll')
        component.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
        component.set_editor_property('can_character_step_up_on',u.CanBeCharacterBase.ECB_YES)
if not globals().get('LIBRARY_PREVIEW_ONLY',False):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('LIBRARY_BENCH_COLLISION_READY: 2 library tables, exact surface collision, character base enabled.')
