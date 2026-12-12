import unreal as u,json
from pathlib import Path
ed=u.get_editor_subsystem(u.EditorActorSubsystem);M=u.MaterialEditingLibrary
rows=[]
for a in ed.get_all_level_actors():
 p,e=a.get_actor_bounds(False)
 if -100<p.x<2250 and 680<p.y<2250:
  for c in a.get_components_by_class(u.StaticMeshComponent):
   mats=[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]
   if any(m and any(w in m for w in ['Concrete','ShowerWalls','Lounge_']) for m in mats):rows.append(dict(name=a.get_name(),label=a.get_actor_label(),center=[p.x,p.y,p.z],extent=[e.x,e.y,e.z],materials=mats))
 decals=[]
for a in ed.get_all_level_actors():
 for c in a.get_components_by_class(u.DecalComponent):
  mat=c.get_decal_material();tex=None
  if isinstance(mat,u.MaterialInstanceConstant):
   tex=M.get_material_instance_texture_parameter_value(mat,'CellTexture')
  p=a.get_actor_location();decals.append(dict(name=a.get_name(),label=a.get_actor_label(),location=[p.x,p.y,p.z],material=mat.get_path_name() if mat else None,texture=tex.get_path_name() if tex else None))
Path('D:/glistprison/Saved/mess_hall_finish_audit.json').write_text(json.dumps(dict(walls=rows,decals=decals),indent=2))
