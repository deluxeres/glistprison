"""Read-only complex collision rays through installed grille slots and bars."""
import unreal as u,json,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
if '-run=pythonscript' in u.SystemLibrary.get_command_line().lower():
    assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world();assert world
report=json.loads((root/'Saved/room_door_install_report.json').read_text(encoding='utf-8'))
actors={a.get_name():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
slots=[-.141,-.0695,0,.0695,.1395];bars=[-.103,-.034,.035,.104]
rows=[]
for row in report['replaced']:
    a=actors[row['name']];p=a.get_actor_location();s=a.get_actor_scale3d();r=a.get_actor_rotation();c=math.cos(math.radians(r.yaw));n=math.sin(math.radians(r.yaw))
    def trace(x,y):
        z=47.75 if y=='grille' else 0
        def point(depth):
            xx=depth*s.x;yy=x*100*s.y
            return u.Vector(p.x+c*xx-n*yy,p.y+n*xx+c*yy,p.z+z*s.z)
        result=u.SystemLibrary.line_trace_single(world,point(-30),point(30),u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],u.DrawDebugTrace.NONE,False)
        return result is not None
    holes=[trace(x,'grille') for x in slots]
    metal=[trace(x,'grille') for x in bars]
    panel=trace(0,'panel')
    frame=[]
    for y,z in [(-row['opening_cm'][0]/2,0),(row['opening_cm'][0]/2,0),(0,row['opening_cm'][1]/2),(0,-row['opening_cm'][1]/2+.5)]:
        px,py,pz=row['center']
        start=u.Vector(px-c*40-n*y,py-n*40+c*y,pz+z)
        end=u.Vector(px+c*40-n*y,py+n*40+c*y,pz+z)
        frame.append(u.SystemLibrary.line_trace_single(world,start,end,u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],u.DrawDebugTrace.NONE,False) is not None)
    rows.append(dict(door=a.get_actor_label(),slot_blocked=holes,bars_blocked=metal,panel_blocked=panel,frame_sealed=frame))
(root/'Saved/room_door_collision_validation.json').write_text(json.dumps(rows,indent=2))
assert all(not any(r['slot_blocked']) and all(r['bars_blocked']) and r['panel_blocked'] and all(r['frame_sealed']) for r in rows),rows
u.log('GLIST_ROOM_DOOR_OPENINGS_PASS')
