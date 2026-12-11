"""Extend the existing corridor paint around the outside face of the shower doorway."""
import unreal as u,json,shutil,datetime,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.')
view,rotation=u.EditorLevelLibrary.get_level_viewport_camera_info()
doors=[a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors() if isinstance(a,u.GlistRoomDoor)]
pitch,yaw=math.radians(rotation.pitch),math.radians(rotation.yaw)
direction=(math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch))
def aim_score(a):
    q=a.get_actor_location();delta=(q.x-view.x,q.y-view.y,q.z-view.z)
    return sum(x*y for x,y in zip(delta,direction))/max(.001,math.sqrt(sum(x*x for x in delta)))
door=max(doors,key=aim_score)
p=door.get_actor_location()
(root/'Saved/corridor_door_finish_audit.json').write_text(json.dumps(dict(door=door.get_actor_label(),location=[p.x,p.y,p.z],view=[view.x,view.y,view.z]),indent=2))
assert abs(p.x-1600)<20 and abs(p.y-520)<20,'The current view is at a different doorway'
backup=root/'Saved/Backups'/('shower_corridor_finish_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
for path in ['Content/Maps/PrisonLayout.umap','Content/Prison/Materials/M_ShowerWalls_OwnerTiles.uasset']:
    shutil.copy2(root/path,backup/Path(path).name)
mat=u.load_asset('/Game/Prison/Materials/M_ShowerWalls_OwnerTiles');assert mat
old='step(P.x,1550)*step(270,P.y)*step(P.y,730)'
new='step(P.x,1620)*step(270,P.y)*step(P.y,730)'
count=0
for node in u.MaterialEditingLibrary.get_material_expressions(mat):
    if not isinstance(node,u.MaterialExpressionCustom):continue
    code=node.get_editor_property('code')
    if old not in code:continue
    node.set_editor_property('code',code.replace(old,new));count+=1
assert count==2,count
u.MaterialEditingLibrary.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat)
(root/'Saved/shower_corridor_finish_report.json').write_text(json.dumps(dict(backup=str(backup),nodes_fixed=count,map_changed=False,geometry_changed=False,stripe_center_cm=120),indent=2))
u.log('GLIST_SHOWER_CORRIDOR_FINISH_FIXED')
