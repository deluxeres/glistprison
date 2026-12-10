"""Capture the fixed guard room, connecting corridor and upper wall faces."""
import unreal as u,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
views=[('guard_room',(1700,-2660,170),0,45),('connecting_corridor',(1050,-360,175),0,90),('upper_faces',(1100,-2000,310),30,150)]
index=0;frames=0;handle=None
def tick(dt):
    global index,frames,handle
    frames+=1
    if frames<180:return
    if index<len(views):
        name,pos,pitch,yaw=views[index]
        u.EditorLevelLibrary.editor_set_game_view(True)
        u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(*pos),u.Rotator(pitch=pitch,yaw=yaw,roll=0))
        u.AutomationLibrary.take_high_res_screenshot(1440,1000,str(root/'Saved'/('coverage_'+name+'.png')),delay=3.0)
        index+=1;frames=0
    else:
        u.unregister_slate_post_tick_callback(handle)
        (root/'Saved/wall_coverage_review_done.txt').write_text('GPU captures completed')
        u.log('GLIST_WALL_COVERAGE_REVIEW_COMPLETE')
handle=u.register_slate_post_tick_callback(tick)
