"""Apply corridor finish to the lounge walls/columns without changing geometry."""
import unreal as u,json,shutil,datetime,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.')
A=u.EditorAssetLibrary;M=u.MaterialEditingLibrary
backup=root/'Saved/Backups'/('lounge_corridor_finish_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
def snapshot():
 result={}
 for a in ed.get_all_level_actors():
  p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
  result[a.get_name()]=[[round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],[(c.get_name(),c.static_mesh.get_path_name() if c.static_mesh else None) for c in a.get_components_by_class(u.StaticMeshComponent)]]
 return result
before=snapshot()
def room_material(src,dst):
 if A.does_asset_exist(dst):return u.load_asset(dst)
 mat=A.duplicate_asset(src,dst);assert mat
 count=0
 for node in M.get_material_expressions(mat):
  if not isinstance(node,u.MaterialExpressionCustom):continue
  code=node.get_editor_property('code')
  if 'uv=lerp(plainUV,uv,painted);' not in code:continue
  code,n=re.subn(r'float painted=[^;]+;', 'float painted=step(abs(N.z),.5);',code)
  assert n==1
  node.set_editor_property('code',code);count+=1
 assert count==2,count
 M.recompile_material(mat);assert A.save_loaded_asset(mat)
 return mat
base='/Game/Prison/Materials/'
plain=room_material(base+'M_CellHall_WeatheredConcrete_Expanded',base+'M_Lounge_CorridorConcrete')
shared=room_material(base+'M_ShowerWalls_OwnerTiles',base+'M_Lounge_SharedShowerConcrete')
shared_instances={}
for side in ['West','North']:
 src=base+'MI_ShowerWalls_'+side;dst=base+'MI_Lounge_SharedShower_'+side
 mi=u.load_asset(dst) if A.does_asset_exist(dst) else A.duplicate_asset(src,dst);assert mi
 M.set_material_instance_parent(mi,shared)
 assert A.save_loaded_asset(mi)
 shared_instances[side]=mi
# The pictured lounge occupies x -69..2180, y 700..2200, wrapping the shower.
# Retain the shower-facing tile on the three shared panels.
shared_ids={'StaticMeshActor_358':'West','StaticMeshActor_2046':'West','StaticMeshActor_911':'North'}
changed=[]
with u.ScopedEditorTransaction('Corridor finish on lounge walls and columns'):
 for a in ed.get_all_level_actors():
  p,e=a.get_actor_bounds(False);label=a.get_actor_label()
  if a.get_name() in shared_ids:
   target=shared_instances[shared_ids[a.get_name()]]
  else:
   inside=-85<=p.x<=2195 and 690<=p.y<=2215
   architectural=label.startswith(('Bare Wall','Window reveal concrete','Door frame')) or a.get_name() in {'StaticMeshActor_2062','StaticMeshActor_2063','StaticMeshActor_2225'}
   if not (inside and architectural):continue
   # Existing shower panels east of the lounge are not part of this room.
   if p.x>1615 and p.y<1120:continue
   target=plain
  for c in a.get_components_by_class(u.StaticMeshComponent):
   for i in range(c.get_num_materials()):
    old=c.get_material(i)
    if old and 'M_004_WashroomPaint' in old.get_path_name():continue
    assert old and any(t in old.get_path_name() for t in ['WeatheredConcrete_Expanded','ShowerWalls_','Lounge_']),str(old)
    a.modify();c.modify();c.set_material(i,target)
    changed.append(dict(name=a.get_name(),label=label,old=old.get_path_name(),new=target.get_path_name()))
assert len(changed)>=30,len(changed)
assert snapshot()==before,'Geometry/transforms changed'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'Saved/lounge_finish_report.json').write_text(json.dumps(dict(backup=str(backup),changed=changed,actors_preserved=len(before),geometry_unchanged=True,stripe_center_cm=120),indent=2))
u.log('GLIST_LOUNGE_FINISH_READY '+str(len(changed)))

