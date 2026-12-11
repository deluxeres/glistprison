"""Read-only inventory of shower fixtures and room wall boundaries."""
import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
rows=[]
for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
    p,e=a.get_actor_bounds(False)
    rows.append(dict(name=a.get_name(),label=a.get_actor_label(),center=[p.x,p.y,p.z],extent=[e.x,e.y,e.z],components=[dict(name=c.get_name(),mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]) for c in a.get_components_by_class(u.StaticMeshComponent)]))
(root/'Saved/shower_wall_audit.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_SHOWER_AUDIT_READY')
