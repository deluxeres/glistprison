"""Finish the alpha repair, preserving all current scene objects and owner edits."""
import unreal as u,json,shutil,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1];A=u.EditorAssetLibrary;M=u.MaterialEditingLibrary
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
old=u.load_asset('/Game/Prison/Props/main_cameras/text/M_CellNumber_A01')
mat=u.load_asset('/Game/Prison/Props/main_cameras/text/M_WallText_Alpha');assert mat
backup=root/'Saved/Backups'/('wall_text_finish_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
def snapshot():
 result={}
 for a in ed.get_all_level_actors():
  p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
  result[a.get_name()]=[round(float(v),5) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]]
 return result
before=snapshot();changed=[]
for a in ed.get_all_level_actors():
 for c in a.get_components_by_class(u.DecalComponent):
  if c.get_decal_material()==old:
   a.modify();c.modify();c.set_decal_material(mat);changed.append(a.get_name())
assert snapshot()==before
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'Saved/wall_text_final_report.json').write_text(json.dumps(dict(backup=str(backup),direct_decals_updated=changed,actors_preserved=len(before),level_saved=True,material=mat.get_path_name()),indent=2))
