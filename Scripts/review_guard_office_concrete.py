"""Read-only viewport review of the saved office material."""
import unreal as u,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.')
u.EditorLevelLibrary.editor_set_game_view(True)
u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(1620,-2160,175),u.Rotator(yaw=-55))
class Review:
    start=time.time();handle=None;done=False
    @classmethod
    def tick(cls,dt):
        if cls.done or time.time()-cls.start<12:return
        cls.done=True
        u.AutomationLibrary.take_high_res_screenshot(1440,1000,str(root/'Saved/guard_office_concrete_final.png'),delay=1)
        u.unregister_slate_post_tick_callback(cls.handle)
        u.log('GLIST_GUARD_OFFICE_GPU_CAPTURE_REQUESTED')
Review.handle=u.register_slate_post_tick_callback(Review.tick)
