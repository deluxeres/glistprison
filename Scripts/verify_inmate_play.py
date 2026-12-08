"""Short PIE-only movement/pose verification; does not modify editor level/assets."""
import json,time,math
from pathlib import Path
import unreal as u

root=Path(__file__).resolve().parents[1]
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
assert world
pawn=u.GameplayStatics.get_player_pawn(world,0)
assert pawn.get_class().get_name()=='BP_InmateCharacter_C'
pc=u.GameplayStatics.get_player_controller(world,0)
pawn.set_actor_location(u.Vector(1050,-2200,92.2),False,True)
pawn.set_actor_rotation(u.Rotator(pitch=0,yaw=90,roll=0),False)
pc.set_control_rotation(u.Rotator(pitch=-10,yaw=90,roll=0))
oldwalk=pawn.get_editor_property('WalkSpeed')
phases=[('idle',0,220,.6),('walk',1,220,1.3),('stop',0,220,.6),('run',1,450,1.3),('backward',-1,220,1.0),('rest',0,220,.6)]
records=[]
started=time.monotonic()
previous=None
handle=None

def tick(dt):
    global handle,previous
    if not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        u.unregister_slate_post_tick_callback(handle)
        return
    t=time.monotonic()-started
    end=0
    phase=None
    for candidate in phases:
        end+=candidate[3]
        if t<end:
            phase=candidate
            break
    if phase is None:
        u.SystemLibrary.set_double_property_by_name(pawn,'WalkSpeed',oldwalk)
        u.unregister_slate_post_tick_callback(handle)
        result={'class':pawn.get_class().get_path_name(),'bones':pawn.mesh.get_num_bones(),'records':records}
        for label,target in [('walk',220),('run',450)]:
            samples=[r['speed'] for r in records if r['phase']==label]
            result[label+'_max']=max(samples,default=0)
            assert abs(result[label+'_max']-target)<8,result
        assert records and all(r['z']>85 for r in records), 'Pawn fell through floor'
        result['passed']=True
        (root/'Saved/inmate_play_verification.json').write_text(json.dumps(result,indent=2))
        u.log('INMATE_PLAY_VERIFICATION_SUCCESS')
        return
    name,direction,speed,duration=phase
    u.SystemLibrary.set_double_property_by_name(pawn,'WalkSpeed',float(speed))
    if direction:
        pawn.add_movement_input(u.Vector(0,1,0),direction,False)
    vel=pawn.get_velocity()
    anim=pawn.mesh.get_anim_instance()
    position=pawn.get_actor_location()
    records.append({'phase':name,'t':round(t,3),'speed':round(math.hypot(vel.x,vel.y),2),'anim_speed':round(anim.get_editor_property('Speed'),2),'forward':round(anim.get_editor_property('ForwardSpeed'),2),'z':round(position.z,2),'x':round(position.x,2),'y':round(position.y,2),'arm':str(pawn.mesh.get_socket_location('LeftArm'))})

handle=u.register_slate_post_tick_callback(tick)
