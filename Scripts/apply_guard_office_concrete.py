"""Use the hall's owner reference on office walls, omitting only the yellow band."""
import unreal as u,json,shutil,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
backup=root/'Saved/Backups'/('guard_concrete_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
def snapshot():
    result={}
    for a in ed.get_all_level_actors():
        p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
        result[a.get_name()]=[[round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],[(c.get_name(),c.static_mesh.get_path_name() if c.static_mesh else None) for c in a.get_components_by_class(u.StaticMeshComponent)]]
    return result
before=snapshot()
src='/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded'
dest='/Game/Prison/Materials/M_GuardOffice_Concrete_NoStripe'
if u.EditorAssetLibrary.does_asset_exist(dest):
    shutil.copy2(root/'Content/Prison/Materials/M_GuardOffice_Concrete_NoStripe.uasset',backup/'M_GuardOffice_Concrete_NoStripe.uasset')
    mat=u.load_asset(dest)
else:mat=u.EditorAssetLibrary.duplicate_asset(src,dest)
assert mat
count=0
for node in u.MaterialEditingLibrary.get_material_expressions(mat):
    if not isinstance(node,u.MaterialExpressionCustom):continue
    code=node.get_editor_property('code')
    marker='uv=lerp(plainUV,uv,painted);'
    if marker not in code:continue
    if 'float officeV=' in code:
        code=code.replace('P.z<108 ? 1.0-P.z/283.2','P.z<108 ? 1.0-P.z*(.365/108.0)')
        node.set_editor_property('code',code);count+=1;continue
    code=code.replace(marker,marker+'''
// Keep the same distressed upper concrete and charcoal lower paint as the hall.
// Skip the photograph's yellow pixels on the office side, leaving exterior faces unchanged.
if(office>.5) {
    float officeV=P.z<108 ? 1.0-P.z*(.365/108.0) : .520-(P.z-108)*(.04966/42.0);
    if(P.z>150) officeV=.47034-(P.z-150)*(.45/306.0);
    uv=float2(horizontal/424.8,officeV);
}
''')
    node.set_editor_property('code',code);count+=1
assert count==2,count
u.MaterialEditingLibrary.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat)
ids={95,101,284,391,444,490,1000,1336,1537,1729}
changed=[]
for a in ed.get_all_level_actors():
    if a.get_name() not in {'StaticMeshActor_'+str(i) for i in ids}:continue
    assert a.get_actor_label().startswith('Bare Wall'),a.get_actor_label()
    for c in a.get_components_by_class(u.StaticMeshComponent):
        for i in range(c.get_num_materials()):
            old=c.get_material(i)
            assert old and old.get_path_name().startswith('/Game/Prison/Materials/M_'),str(old)
            c.modify();c.set_material(i,mat);changed.append([a.get_name(),i])
assert len(changed)==10,len(changed)
assert snapshot()==before,'Scene transforms or meshes changed'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'Saved/guard_concrete_report.json').write_text(json.dumps(dict(backup=str(backup),changed=changed,actors_preserved=len(before),material=dest),indent=2))
u.log('GLIST_GUARD_CONCRETE_READY')
