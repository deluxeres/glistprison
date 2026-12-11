import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'Saved/Mirrors';out.mkdir(parents=True,exist_ok=True)
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
actors=[a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors() if 'Rusty_Locker_Room_Mirror' in a.get_actor_label()]
assert len(actors)==2,len(actors)
mesh=actors[0].get_component_by_class(u.StaticMeshComponent).static_mesh
t=u.AssetExportTask();t.object=mesh;t.filename=str(out/'OriginalMirror.obj');t.automated=True;t.prompt=False;t.replace_identical=True;t.exporter=u.StaticMeshExporterOBJ();assert u.Exporter.run_asset_export_task(t)
rows=[]
for a in actors:
    p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
    rows.append(dict(name=a.get_name(),location=[p.x,p.y,p.z],rotation=[r.pitch,r.yaw,r.roll],scale=[s.x,s.y,s.z]))
(out/'audit.json').write_text(json.dumps(rows,indent=2))
