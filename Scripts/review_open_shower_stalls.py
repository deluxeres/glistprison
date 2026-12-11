"""Read-only visual check of the five showers, fixtures, floors and outer end panels."""
import unreal as u,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.')
u.EditorLevelLibrary.editor_set_game_view(True)
u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(2120,420,220),u.Rotator(yaw=90,pitch=-5))
class Review:
    start=time.time();done=False;handle=None
    @classmethod
    def tick(cls,dt):
        if cls.done or time.time()-cls.start<14:return
        cls.done=True
        u.AutomationLibrary.take_high_res_screenshot(1600,1000,str(root/'Saved/open_shower_stalls_final.png'),delay=1)
        u.unregister_slate_post_tick_callback(cls.handle);u.log('GLIST_OPEN_SHOWER_GPU_CAPTURE_REQUESTED')
Review.handle=u.register_slate_post_tick_callback(Review.tick)
