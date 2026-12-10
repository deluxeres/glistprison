"""Read-only close ceiling view after assigning beam materials."""
import unreal as u,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
class Review:
    started=time.time();stage=0;handle=None
    @classmethod
    def tick(cls,dt):
        if time.time()-cls.started<8:return
        if cls.stage==0:
            u.EditorLevelLibrary.editor_set_game_view(True)
            u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(1050,-1680,260),u.Rotator(pitch=38,yaw=90,roll=0))
            cls.started=time.time();cls.stage=1
        elif cls.stage==1:
            u.AutomationLibrary.take_high_res_screenshot(1440,1000,str(root/'Saved/review_beam_steel.png'),delay=1)
            cls.started=time.time();cls.stage=2
        else:
            u.unregister_slate_post_tick_callback(cls.handle)
Review.handle=u.register_slate_post_tick_callback(Review.tick)
