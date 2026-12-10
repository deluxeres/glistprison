"""Inspect new doors in the existing guard and main-corridor openings."""
import unreal as u,time,runpy,traceback
from pathlib import Path
root=Path(__file__).resolve().parents[1]
class Review:
    views=[('guard_fixed',(1280,-2710,165),0,0),('guard_back_fixed',(1720,-2710,165),0,180),('room_fixed',(-580,510,165),0,-90)]
    index=0;stage=0;started=time.time();handle=None;checked=False
    @classmethod
    def tick(cls,dt):
        if time.time()-cls.started<10:return
        if not cls.checked:
            cls.checked=True
            try:runpy.run_path(str(root/'Scripts/validate_room_door_openings.py'))
            except Exception:u.log_warning('DOOR_COLLISION_REVIEW '+traceback.format_exc())
        if cls.index==len(cls.views):
            u.unregister_slate_post_tick_callback(cls.handle);u.log('GLIST_ROOM_DOORS_GPU_REVIEW_DONE');return
        name,pos,pitch,yaw=cls.views[cls.index];file=root/'Saved'/('door_'+name+'_review.png')
        if cls.stage==0:
            u.EditorLevelLibrary.editor_set_game_view(True)
            u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(*pos),u.Rotator(pitch=pitch,yaw=yaw,roll=0))
            cls.started=time.time();cls.stage=1
        elif cls.stage==1:
            u.AutomationLibrary.take_high_res_screenshot(1440,1000,str(file),delay=1)
            cls.started=time.time();cls.stage=2
        elif file.exists() and file.stat().st_mtime>cls.started-2:
            cls.index+=1;cls.stage=0;cls.started=time.time()
Review.handle=u.register_slate_post_tick_callback(Review.tick)
