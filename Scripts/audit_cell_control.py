"""Read-only inspection of saved door tags and the owner's electrical panels."""
import json
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
assert world
rows=[]
counts={}
for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
    label=a.get_actor_label()
    tags=[str(t) for t in a.tags]
    for t in tags:
        if t.startswith('CellRelease.'): counts[t]=counts.get(t,0)+1
    interesting=any(t in label.lower() for t in ['cell release','control_panel','electrical','enclosure'])
    if interesting or any(t.startswith('CellRelease.') and t not in ['CellRelease.Moving','CellRelease.Collision'] for t in tags):
        meshes=[]
        for c in a.get_components_by_class(u.StaticMeshComponent):
            m=c.get_editor_property('static_mesh')
            meshes.append({'component':c.get_name(),'mesh':m.get_path_name() if m else None,'materials':[str(c.get_material(i)) for i in range(c.get_num_materials())]})
        center,extent=a.get_actor_bounds(False)
        rows.append({'name':a.get_name(),'label':label,'tags':tags,'location':str(a.get_actor_location()),'rotation':str(a.get_actor_rotation()),'scale':str(a.get_actor_scale3d()),'bounds_center':str(center),'bounds_extent':str(extent),'attach_parent':str(a.get_attach_parent_actor()),'meshes':meshes})
report={'map':world.get_path_name(),'counts':counts,'actors':rows}
(root/'Saved/cell_control_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_CELL_AUDIT_COUNTS '+str(counts))
