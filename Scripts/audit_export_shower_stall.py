"""Read-only export of the existing shower mesh for selective partition editing."""
import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'Saved/ShowerMesh';out.mkdir(parents=True,exist_ok=True)
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
actors=[a for a in ed.get_all_level_actors() if 'Meshy_AI_Abandoned_Shower_Stall' in a.get_actor_label()]
assert len(actors)==5,len(actors)
mesh=actors[0].get_component_by_class(u.StaticMeshComponent).static_mesh
task=u.AssetExportTask();task.object=mesh;task.filename=str(out/'OriginalStall.obj');task.automated=True;task.prompt=False;task.replace_identical=True;task.exporter=u.StaticMeshExporterOBJ()
assert u.Exporter.run_asset_export_task(task)
rows=[]
for a in actors:
    p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
    rows.append(dict(name=a.get_name(),label=a.get_actor_label(),location=[p.x,p.y,p.z],rotation=[r.pitch,r.yaw,r.roll],scale=[s.x,s.y,s.z]))
imp=mesh.get_editor_property('asset_import_data')
data=dict(mesh=mesh.get_path_name(),sources=[str(x) for x in imp.extract_filenames()] if imp else [],actors=rows)
(out/'audit.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_SHOWER_MESH_EXPORTED')
