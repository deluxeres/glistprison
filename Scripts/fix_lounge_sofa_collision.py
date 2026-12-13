"""Replace the lounge sofa's enclosing collision with its actual cushion surface."""
import datetime,shutil
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
E=u.get_editor_subsystem(u.EditorActorSubsystem);W=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.'),'Open PrisonLayout first.'
assert not W.get_game_world(),'Stop Play first.'
targets=[]
for actor in E.get_all_level_actors():
    p=actor.get_actor_location()
    if not (-2920<p.x<-1480 and -2220<p.y<320):continue
    for component in actor.get_components_by_class(u.StaticMeshComponent):
        mesh=component.static_mesh
        if mesh and ('Forgotten_Comfort' in mesh.get_name() or mesh.get_name()=='SM_ForgottenComfort_LoungeWalkable'):
            targets.append((actor,component,mesh))
assert targets,'No Forgotten Comfort sofa found in the lounge.'
assert len({m.get_path_name() for _,_,m in targets})==1,'Sofa mesh variants require separate collision copies.'
backup=root/'Saved/Backups'/('lounge_sofa_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
A=u.EditorAssetLibrary;path='/Game/Prison/Meshes/SM_ForgottenComfort_LoungeWalkable'
mesh=u.load_asset(path) if A.does_asset_exist(path) else A.duplicate_asset(targets[0][2].get_path_name(),path)
assert mesh
mesh.modify();body=mesh.get_editor_property('body_setup');assert body
body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
if not globals().get('SOFA_COLLISION_PREVIEW_ONLY',False):assert A.save_loaded_asset(mesh)
with u.ScopedEditorTransaction('Fix sofa cushion landing collision'):
    for actor,component,_ in targets:
        actor.modify();component.modify()
        component.set_static_mesh(None);component.set_static_mesh(mesh)
        component.set_collision_profile_name('BlockAll')
        component.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
        component.set_editor_property('can_character_step_up_on',u.CanBeCharacterBase.ECB_YES)
if not globals().get('SOFA_COLLISION_PREVIEW_ONLY',False):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('LOUNGE_SOFA_COLLISION_READY: actual cushion surface, character landing enabled, sofas='+str(len(targets)))
