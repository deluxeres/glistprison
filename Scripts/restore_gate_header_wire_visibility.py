"""Expose the retained trimmed wire above the gate without changing the concrete geometry."""
import unreal as u,json,shutil,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.')
ed=u.get_editor_subsystem(u.EditorActorSubsystem);actors={a.get_name():a for a in ed.get_all_level_actors()}
headers=[actors[n] for n in ['StaticMeshActor_975','StaticMeshActor_1076']]
occluders=[actors[n] for n in ['StaticMeshActor_927','StaticMeshActor_929']]
backup=root/'Saved/Backups'/('gate_header_visibility_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout_before_save.umap')
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
front=max(a.get_actor_bounds(False)[0].x+a.get_actor_bounds(False)[1].x for a in occluders)
changes=[]
with u.ScopedEditorTransaction('Reveal retained gate header wire above frame'):
 for a in headers:
  p,e=a.get_actor_bounds(False);loc=a.get_actor_location()
  delta=front+.3-(p.x-e.x)
  # Geometry has already been trimmed above the frame. Only depth is corrected.
  assert 317.9<=p.z-e.z<=318.2,(a.get_name(),p.z-e.z)
  assert abs(delta)<30,delta
  a.modify();a.set_actor_location(u.Vector(loc.x+delta,loc.y,loc.z),False,False)
  a.set_actor_hidden_in_game(False);a.set_is_temporarily_hidden_in_editor(False)
  for c in a.get_components_by_class(u.StaticMeshComponent):c.modify();c.set_visibility(True)
  changes.append(dict(actor=a.get_name(),depth_offset_cm=delta,bottom_z=p.z-e.z))
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.EditorLevelLibrary.editor_invalidate_viewports()
(root/'Saved/gate_header_restored.json').write_text(json.dumps(dict(backup=str(backup),concrete_unchanged=True,gate_unchanged=True,changes=changes,front_surface_x=front),indent=2))
