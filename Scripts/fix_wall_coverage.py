"""Extend existing scanned concrete to every wall face; preserve scene objects."""
import unreal as u,json,re,shutil,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
backup=root/'Saved/Backups'/('wall_coverage_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
for path in ['Content/Maps/PrisonLayout.umap','Content/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded.uasset']:
    shutil.copy2(root/path,backup/Path(path).name)
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
def snapshot():
    result={}
    for a in ed.get_all_level_actors():
        p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
        result[a.get_name()]=dict(transform=[round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],meshes=[c.static_mesh.get_path_name() if c.static_mesh else None for c in a.get_components_by_class(u.StaticMeshComponent)])
    return result
before=snapshot()
path='/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded'
mat=u.load_asset(path)
M=u.MaterialEditingLibrary
changed_nodes=0
for node in M.get_material_expressions(mat):
    if not isinstance(node,u.MaterialExpressionCustom): continue
    code=node.get_editor_property('code')
    if 'Scan' not in code: continue
    # Keep paint's room/corridor masks, remove spatial and face restrictions on concrete.
    code=code.replace('scanZone = max(scanZone,plinth);','scanZone = 1.0;')
    code=code.replace('float2 wallPlane = float2(abs(N.x)>abs(N.y)?P.y:P.x,P.z);','float2 wallPlane = abs(N.z)>.5 ? P.xy : float2(abs(N.x)>abs(N.y)?P.y:P.x,P.z);')
    code=code.replace('(plinth > .5 ? P.xy : wallPlane*float2(1,-1))','(abs(N.z)>.5 ? P.xy : wallPlane*float2(1,-1))')
    code=code.replace('float3 tangent = abs(N.x)>abs(N.y)?float3(0,1,0):float3(1,0,0);','float3 tangent = abs(N.z)>.5 ? float3(1,0,0) : (abs(N.x)>abs(N.y)?float3(0,1,0):float3(1,0,0));')
    code=code.replace('float3 down = plinth > .5 ? float3(0,1,0) : normalize(float3(0,0,-1)+N*N.z);','float3 down = abs(N.z)>.5 ? float3(0,1,0) : normalize(float3(0,0,-1)+N*N.z);')
    node.set_editor_property('code',code);changed_nodes+=1
assert changed_nodes==2,changed_nodes
M.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat)
changes=[]
for a in ed.get_all_level_actors():
    for c in a.get_components_by_class(u.StaticMeshComponent):
        for i in range(c.get_num_materials()):
            old=c.get_material(i)
            if old and old.get_path_name().startswith('/Game/Prison/Materials/M_000_Layout_Wall.'):
                c.modify();c.set_material(i,mat);changes.append([a.get_actor_label(),i])
assert snapshot()==before,'Actor transforms or meshes changed'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
report=dict(backup=str(backup),actors_preserved=len(before),material_slots_replaced=changes,custom_nodes_fixed=changed_nodes)
(root/'Saved/wall_coverage_fix_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_WALL_COVERAGE_FIXED '+str(len(changes)))
