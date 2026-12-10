"""Install corrected hinge mesh and bridge wall/door reveals with editable jambs."""
import unreal as u,json,math,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
runpy.run_path(str(ROOT/'Scripts/import_room_door_open_grille.py'))
report=json.loads((ROOT/'Saved/room_door_install_report.json').read_text(encoding='utf-8'))
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
actors={a.get_name():a for a in ed.get_all_level_actors()}
cube=u.load_asset('/Engine/BasicShapes/Cube')
mat=u.load_asset('/Game/Prison/Materials/M_GuardObservationFrame_WornSteel');assert mat
parts=[]
for row in report['replaced']:
    a=actors[row['name']];width,height=row['opening_cm'];px,py,pz=row['center'];yaw=row['yaw'];cs=math.cos(math.radians(yaw));sn=math.sin(math.radians(yaw))
    definitions=[('Left',-width/2,0,4,height+4),('Right',width/2,0,4,height+4),('Head',0,height/2,width+4,4),('Sill',0,-height/2+.5,width+4,1)]
    for name,y,z,w,h in definitions:
        label='Room Door Reveal | '+row['name']+' | '+name
        matches=[x for x in ed.get_all_level_actors() if x.get_actor_label()==label]
        part=matches[0] if matches else ed.spawn_actor_from_class(u.StaticMeshActor,u.Vector(px-sn*y,py+cs*y,pz+z),u.Rotator(yaw=yaw))
        part.set_actor_label(label);part.set_folder_path('Prison/RoomDoors/Frames')
        c=part.get_component_by_class(u.StaticMeshComponent);c.set_static_mesh(cube);c.set_material(0,mat);c.set_collision_profile_name('BlockAll')
        # 32cm deep covers the original 28cm wall reveal on both sides.
        part.set_actor_scale3d(u.Vector(.32,w/100,h/100))
        parts.append(label)
assert len(parts)==24
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(ROOT/'Saved/room_door_frame_fix_report.json').write_text(json.dumps(dict(hinges='opposite handle',fixed_doors=6,frame_parts=parts,old_objects_untouched=True),ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_ROOM_DOOR_FRAMES_FIXED')
