"""Restore wall occlusion for the library and lounge lanterns."""
import datetime,shutil
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
E=u.get_editor_subsystem(u.EditorActorSubsystem);W=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.'),'Open PrisonLayout first.'
assert not W.get_game_world(),'Stop Play first.'
actors=E.get_all_level_actors()
wall=next((a for a in actors if a.get_name()=='StaticMeshActor_935'),None)
assert wall and wall.get_actor_label().startswith('Bare Wall'),'Shared library/lounge wall not found.'
targets=[]
for actor in actors:
    label=actor.get_actor_label()
    if label=='Library | Wall lantern warm light' or label.startswith(('Lounge | Lantern warm light | ','Lounge | Balanced wall lantern | ')):
        targets.extend((actor,c) for c in actor.get_components_by_class(u.LightComponent))
assert any(a.get_actor_label()=='Library | Wall lantern warm light' for a,_ in targets),'Library lantern light not found.'
backup=root/'Saved/Backups'/('library_light_leak_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
with u.ScopedEditorTransaction('Block lantern light through shared walls'):
    for actor,component in targets:
        actor.modify();component.modify()
        component.set_editor_property('cast_shadows',True)
    component=wall.static_mesh_component;component.modify()
    component.set_editor_property('cast_shadow',True)
    component.set_editor_property('cast_dynamic_shadow',True)
    component.set_editor_property('cast_shadow_as_two_sided',True)
    component.set_editor_property('affect_distance_field_lighting',True)
    component.set_editor_property('visible_in_ray_tracing',True)
if not globals().get('LIGHT_LEAK_PREVIEW_ONLY',False):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('LIBRARY_LIGHT_LEAK_FIXED: lantern shadow occlusion enabled; shared wall casts dynamic/two-sided shadows. Lights='+str(len(targets)))
