"""GPU captures of corridor strip, room-side exclusion, and distressed concrete."""
import unreal as u,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.')
u.EditorLevelLibrary.editor_set_game_view(True)
views=[('wall_stripe_hall',(1050,-2380,175),90),('wall_stripe_cell_inside',(1800,-1800,165),90),('wall_stripe_washroom_inside',(1800,500,165),180),('wall_stripe_close',(800,-650,160),90)]
index=0;pending=None;handle=None
def tick(dt):
    global index,pending,handle
    if pending is not None:
        path,started=pending
        if not path.exists() or path.stat().st_mtime<started or path.stat().st_size<1000:
            if time.time()-started>40:
                u.unregister_slate_post_tick_callback(handle)
                u.log_error('Wall review screenshot timed out: '+str(path))
            return
        pending=None
    if index==len(views):
        u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(1050,-2380,175),u.Rotator(pitch=0,yaw=90,roll=0))
        u.unregister_slate_post_tick_callback(handle)
        u.log('GLIST_WALL_FINISH_GPU_REVIEW_COMPLETE')
        return
    name,p,yaw=views[index];index+=1
    u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(*p),u.Rotator(pitch=0,yaw=yaw,roll=0))
    path=ROOT/'Saved'/(name+'.png');pending=(path,time.time())
    u.AutomationLibrary.take_high_res_screenshot(1600,1000,str(path),delay=2.0)
handle=u.register_slate_post_tick_callback(tick)
