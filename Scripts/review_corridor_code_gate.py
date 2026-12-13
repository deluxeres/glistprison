"""Read-only geometry checks and a useful editor camera for the completed gate."""
import unreal as u,json
from pathlib import Path
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
gate=next(a for a in ed.get_all_level_actors() if isinstance(a,u.GlistCodeGate))
def bounds(c):
 p,e,r=u.SystemLibrary.get_component_bounds(c)
 return dict(min=[p.x-e.x,p.y-e.y,p.z-e.z],max=[p.x+e.x,p.y+e.y,p.z+e.z])
left=bounds(gate.get_editor_property('left_leaf'));right=bounds(gate.get_editor_property('right_leaf'));frame=bounds(gate.get_editor_property('frame'))
assert abs(left['max'][1]-500)<.1,left
assert abs(right['min'][1]-500)<.1,right
assert abs(gate.get_actor_location().x+1150)<.1
headers=[]
for a in ed.get_all_level_actors():
 if a.get_name() not in ['StaticMeshActor_975','StaticMeshActor_1076']:continue
 p,e=a.get_actor_bounds(False);assert p.z-e.z>=frame['max'][2]-.01
 headers.append(dict(actor=a.get_name(),bottom=p.z-e.z))
assert len(headers)==2
u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(-700,500,185),u.Rotator(pitch=0,yaw=180,roll=0))
u.EditorLevelLibrary.editor_invalidate_viewports()
Path('D:/glistprison/Saved/gate_final_geometry.json').write_text(json.dumps(dict(left=left,right=right,frame=frame,headers=headers,access_code=gate.get_editor_property('access_code'),geometry_checks_passed=True),indent=2))
