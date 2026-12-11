import unreal as u,json
from pathlib import Path
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
v,r=u.EditorLevelLibrary.get_level_viewport_camera_info()
def row(a):
 c,e=a.get_actor_bounds(False)
 return dict(name=a.get_name(),label=a.get_actor_label(),center=[c.x,c.y,c.z],extent=[e.x,e.y,e.z],components=[dict(name=s.get_name(),mesh=s.static_mesh.get_path_name() if s.static_mesh else None,materials=[s.get_material(i).get_path_name() if s.get_material(i) else None for i in range(s.get_num_materials())]) for s in a.get_components_by_class(u.StaticMeshComponent)])
Path('D:/glistprison/Saved/current_room_audit.json').write_text(json.dumps(dict(view=[v.x,v.y,v.z],rotation=[r.pitch,r.yaw,r.roll],selected=[row(a) for a in ed.get_selected_level_actors()],actors=[row(a) for a in ed.get_all_level_actors()]),indent=2))
