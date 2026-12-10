"""Read-only GPU captures of door recess, cell-block recess and ceiling."""
import unreal as u,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
class Review:
    views=[('door_recess',(-2720,500,170),0,180),('cell_recess',(400,-2120,170),0,-90),('ceiling',(1050,-1500,170),65,90)]
    index=0
    stage=0
    started=time.time()
    handle=None
    @classmethod
    def tick(cls,dt):
        if time.time()-cls.started<12:return
        if cls.index==len(cls.views):
            u.unregister_slate_post_tick_callback(cls.handle);u.log('GLIST_RECESSES_CEILING_REVIEW_DONE');return
        name,pos,pitch,yaw=cls.views[cls.index]
        file=root/'Saved'/('review_'+name+'.png')
        if cls.stage==0:
            u.EditorLevelLibrary.editor_set_game_view(True)
            u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(*pos),u.Rotator(pitch=pitch,yaw=yaw,roll=0))
            cls.started=time.time();cls.stage=1
        elif cls.stage==1:
            u.AutomationLibrary.take_high_res_screenshot(1440,1000,str(file),delay=1)
            cls.stage=2;cls.started=time.time()
        elif file.exists() and file.stat().st_mtime>cls.started-2:
            cls.index+=1;cls.stage=0;cls.started=time.time()
Review.handle=u.register_slate_post_tick_callback(Review.tick)
