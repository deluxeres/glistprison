import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'Saved/KitchenMesh';out.mkdir(parents=True,exist_ok=True)
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
v,r=u.EditorLevelLibrary.get_level_viewport_camera_info()
actors=ed.get_selected_level_actors()
rows=[]
for a in ed.get_all_level_actors():
 p,e=a.get_actor_bounds(False)
 if a not in actors and (p-v).length()>1800:continue
 for c in a.get_components_by_class(u.StaticMeshComponent):
  mesh=c.static_mesh
  if not mesh:continue
  rows.append(dict(name=a.get_name(),label=a.get_actor_label(),selected=a in actors,center=[p.x,p.y,p.z],extent=[e.x,e.y,e.z],mesh=mesh.get_path_name(),sources=list(mesh.get_editor_property('asset_import_data').extract_filenames()),materials=[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]))
  if a in actors:
   t=u.AssetExportTask();t.object=mesh;t.filename=str(out/(a.get_name()+'.obj'));t.automated=True;t.prompt=False;t.replace_identical=True;t.exporter=u.StaticMeshExporterOBJ();assert u.Exporter.run_asset_export_task(t)
(out/'audit.json').write_text(json.dumps(dict(view=[v.x,v.y,v.z],rotation=[r.pitch,r.yaw,r.roll],actors=rows),indent=2))

