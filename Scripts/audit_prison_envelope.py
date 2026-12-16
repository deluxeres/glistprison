"""Read-only survey of the saved prison envelope; never saves the map."""
import unreal as u,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
rows=[]
for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
 cs=a.get_components_by_class(u.StaticMeshComponent)
 if not cs:continue
 label=a.get_actor_label()
 for c in cs:
  if not c.static_mesh:continue
  p,e,_=u.SystemLibrary.get_component_bounds(c)
  rows.append(dict(actor=a.get_name(),path=a.get_path_name(),label=label,component=c.get_name(),center=list(p.to_tuple()),extent=list(e.to_tuple()),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),mesh=c.static_mesh.get_path_name(),materials=[m.get_path_name() if m else None for m in c.get_materials()]))
dest=ROOT/'Saved/EnvelopeResearch';dest.mkdir(parents=True,exist_ok=True)
(dest/'survey.json').write_text(json.dumps(rows,indent=2))
u.log('ENVELOPE_SURVEY_DONE '+str(len(rows)))
