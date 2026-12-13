import unreal as u,json
from pathlib import Path
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
rows=[]
for a in ed.get_all_level_actors():
 cs=a.get_components_by_class(u.StaticMeshComponent)
 if not cs:continue
 p,e=a.get_actor_bounds(False)
 rows.append(dict(name=a.get_name(),label=a.get_actor_label(),center=[p.x,p.y,p.z],extent=[e.x,e.y,e.z],components=[dict(mesh=c.static_mesh.get_path_name() if c.static_mesh else '',materials=[c.get_material(i).get_path_name() if c.get_material(i) else '' for i in range(c.get_num_materials())]) for c in cs]))
Path('D:/glistprison/Saved/hood_extension_audit.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
