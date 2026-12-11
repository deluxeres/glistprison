"""Read-only GPU review: expanded shower end wall and both sides of the fixed frame."""
import unreal as u,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.')
class Review:
    views=[('expanded_wall',(2150,740,190),-20,9),('frame_inside',(1960,800,185),-145,3),('frame_outside',(1300,520,160),0,0)]
    i=0;stage=0;start=time.time();handle=None
    @classmethod
    def tick(cls,dt):
        if time.time()-cls.start<6:return
        if cls.i>=len(cls.views):
            u.unregister_slate_post_tick_callback(cls.handle);u.log('GLIST_SHOWER_COVERAGE_FRAME_GPU_DONE');return
        name,pos,yaw,pitch=cls.views[cls.i]
        path=root/'Saved'/('shower_final_'+name+'.png')
        if cls.stage==0:
            u.EditorLevelLibrary.editor_set_game_view(True)
            u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(*pos),u.Rotator(yaw=yaw,pitch=pitch))
            cls.stage=1;cls.start=time.time()
        elif cls.stage==1:
            cls.stage=2;cls.start=time.time()
            u.AutomationLibrary.take_high_res_screenshot(1440,1000,str(path),delay=1)
        elif path.exists() and path.stat().st_mtime>cls.start-2:
            cls.i+=1;cls.stage=0;cls.start=time.time()
Review.handle=u.register_slate_post_tick_callback(Review.tick)
