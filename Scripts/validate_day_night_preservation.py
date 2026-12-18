"""Read-only check that installation preserved the owner's scene and authored lighting."""
import unreal as u,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];E=u.get_editor_subsystem(u.EditorActorSubsystem)
report=json.loads((R/'Saved/DayNightResearch/installed.json').read_text());backup=Path(report['backup'])
# Reuse only the read-only helper definitions, never the installer body.
scope={};text=(R/'Scripts/install_day_night_cycle.py').read_text();helper=text[text.index('def snap(a):'):text.index('before={')];exec(helper,dict(u=u),scope)
snap=scope['snap'];lighting_snapshot=scope['light_snapshot']
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
actors=list(E.get_all_level_actors());previous=json.loads((backup/'actors.json').read_text(encoding='utf-8'));light_before=json.loads((backup/'lighting.json').read_text(encoding='utf-8'))
current={a.get_path_name():a for a in actors}
for path,old in previous.items():assert snap(current[path])==old,('Owner object changed',path)
for path,old in light_before.items():assert lighting_snapshot(current[path])==old,('Authored lighting changed',path)
new=[a for a in actors if a.get_path_name() not in previous];assert len(new)==1 and isinstance(new[0],u.DayNightCycleManager)
m=new[0];assert m.get_editor_property('configuration').day_duration_seconds==1200
for prop in ['sun','sky_light','sky_atmosphere','height_fog','post_process']:assert m.get_editor_property(prop).get_asset_path_name() if hasattr(m.get_editor_property(prop),'get_asset_path_name') else m.get_editor_property(prop)
assert hashlib.sha256((R/'Content/Maps/PrisonExterior.umap').read_bytes()).digest()==hashlib.sha256((backup/'PrisonExterior.umap').read_bytes()).digest()
(R/'Saved/DayNightResearch/preserved.json').write_text(json.dumps(dict(owner_objects_preserved=len(previous),authored_environment_preserved=True,exterior_map_byte_identical=True,new_managers=1),indent=2));u.log('DAY_NIGHT_PRESERVATION_PASS '+str(len(previous)))
