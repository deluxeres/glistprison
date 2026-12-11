"""Restore the common stripe height and finish concrete around the shower door."""
import unreal as u,json,shutil,datetime,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
sys.path.insert(0,str(root/'Scripts'))
from shower_wall_material_code import COLOR
backup=root/'Saved/Backups'/('shower_band_door_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
for path in ['Content/Maps/PrisonLayout.umap','Content/Prison/Materials/M_ShowerWalls_OwnerTiles.uasset']:
    shutil.copy2(root/path,backup/Path(path).name)
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
def snapshot():
    result={}
    for a in ed.get_all_level_actors():
        p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
        result[a.get_name()]=[[round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],[(c.get_name(),c.static_mesh.get_path_name() if c.static_mesh else None) for c in a.get_components_by_class(u.StaticMeshComponent)]]
    return result
before=snapshot()
mat=u.load_asset('/Game/Prison/Materials/M_ShowerWalls_OwnerTiles');assert mat
count=0
for node in u.MaterialEditingLibrary.get_material_expressions(mat):
    if not isinstance(node,u.MaterialExpressionCustom):continue
    code=node.get_editor_property('code')
    marker='float3 tileColor=Texture2DSample(ShowerTex,ShowerTexSampler,tileUV).rgb;'
    if marker not in code:continue
    code=code[:code.index(marker)]+COLOR
    node.set_editor_property('code',code);count+=1
assert count==1,count
u.MaterialEditingLibrary.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat)
changed=[]
for a in ed.get_all_level_actors():
    if a.get_name() not in {'StaticMeshActor_749','StaticMeshActor_1190','StaticMeshActor_1528'}:continue
    assert a.get_actor_label().startswith(('Washroom Lintel','Washroom Concrete Jamb')),a.get_actor_label()
    for c in a.get_components_by_class(u.StaticMeshComponent):
        for i in range(c.get_num_materials()):
            old=c.get_material(i)
            assert old and old.get_path_name().startswith('/Game/Prison/Materials/'),str(old)
            c.modify();c.set_material(i,mat);changed.append([a.get_name(),a.get_actor_label(),i])
assert len(changed)==3,len(changed)
assert snapshot()==before,'Scene transforms or meshes changed'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'Saved/shower_band_door_fix_report.json').write_text(json.dumps(dict(backup=str(backup),changed=changed,actors_preserved=len(before),stripe_center_cm=120,stripe_width_cm=24,full_height_projection=True),ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_SHOWER_BAND_DOOR_FIXED')
