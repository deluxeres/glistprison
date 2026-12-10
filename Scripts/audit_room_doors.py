"""Read-only inventory of existing solid room doors and trim."""
import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
rows=[]
for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
    label=a.get_actor_label()
    meshes=[]
    for c in a.get_components_by_class(u.StaticMeshComponent):
        mesh=c.static_mesh
        meshes.append(dict(component=c.get_name(),mesh=mesh.get_path_name() if mesh else None,materials=[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]))
    if not any(t in (label+' '+str(meshes)).lower() for t in ['door','washroompaint']):continue
    p,e=a.get_actor_bounds(False);loc=a.get_actor_location();rot=a.get_actor_rotation();s=a.get_actor_scale3d()
    rows.append(dict(name=a.get_name(),label=label,center=[p.x,p.y,p.z],extent=[e.x,e.y,e.z],location=[loc.x,loc.y,loc.z],rotation=[rot.pitch,rot.yaw,rot.roll],scale=[s.x,s.y,s.z],meshes=meshes))
(root/'Saved/room_door_audit.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
