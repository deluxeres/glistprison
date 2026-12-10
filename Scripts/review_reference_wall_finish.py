"""GPU view of the existing main corridor; does not save the level."""
import unreal as u,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
started=time.time();stage=0;handle=None
def tick(dt):
    global started,stage,handle
    if time.time()-started<15:return
    if stage==0:
        u.EditorLevelLibrary.editor_set_game_view(True)
        u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(1100,500,165),u.Rotator(pitch=0,yaw=180,roll=0))
        started=time.time();stage=1
    elif stage==1:
        u.AutomationLibrary.take_high_res_screenshot(1600,1000,str(root/'Saved/reference_wall_corridor.png'),delay=2.0)
        started=time.time();stage=2
    elif (root/'Saved/reference_wall_corridor.png').exists():
        u.unregister_slate_post_tick_callback(handle)
        u.log('GLIST_REFERENCE_WALL_GPU_CAPTURED')
handle=u.register_slate_post_tick_callback(tick)
