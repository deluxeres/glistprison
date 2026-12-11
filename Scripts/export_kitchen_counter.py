import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'Saved/KitchenMesh'
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
actors=[a for a in ed.get_all_level_actors() if a.get_name() in {'StaticMeshActor_2248','StaticMeshActor_2249','StaticMeshActor_2250','StaticMeshActor_2251'}]
rows=[]
for a in actors:
 c=a.get_component_by_class(u.StaticMeshComponent);t=a.get_actor_transform()
 pts=[t.transform_location(u.Vector(*p)) for p in [(0,0,0),(1,0,0),(0,1,0),(0,0,1)]]
 rows.append(dict(name=a.get_name(),basis=[[p.x,p.y,p.z] for p in pts],mesh=c.static_mesh.get_path_name(),materials=[c.get_material(i).get_path_name() for i in range(c.get_num_materials())]))
task=u.AssetExportTask();task.object=actors[0].get_component_by_class(u.StaticMeshComponent).static_mesh;task.filename=str(out/'OriginalCounter.obj');task.automated=True;task.prompt=False;task.replace_identical=True;task.exporter=u.StaticMeshExporterOBJ();assert u.Exporter.run_asset_export_task(task)
(out/'counter_transforms.json').write_text(json.dumps(rows,indent=2))

