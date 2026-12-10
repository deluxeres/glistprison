"""Capture matching front/back and hinge poses in a separate map copy."""
import unreal as u,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Tests/AnimatedRoomDoorVisual.')
door=next(a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors() if isinstance(a,u.GlistRoomDoor) and 'RoomDoor.Guard' in [str(t) for t in a.tags])
class Review:
    views=[('front',(1280,-2710,165),0,0),('back',(1720,-2710,165),180,0),('opening',(1280,-2710,165),0,45),('open',(1280,-2710,165),0,95)]
    i=0;stage=0;started=time.time();handle=None
    @classmethod
    def tick(cls,dt):
        if time.time()-cls.started<6:return
        if cls.i==len(cls.views):
            door.get_editor_property('hinge').set_relative_rotation(u.Rotator(),False,False)
            assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
            u.unregister_slate_post_tick_callback(cls.handle)
            assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
            u.log('GLIST_ANIMATED_DOORS_GPU_REVIEW_DONE');return
        name,pos,yaw,angle=cls.views[cls.i];path=root/'Saved'/('animated_door_'+name+'.png')
        if cls.stage==0:
            door.get_editor_property('hinge').set_relative_rotation(u.Rotator(yaw=angle),False,False)
            u.EditorLevelLibrary.editor_set_game_view(True)
            u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(*pos),u.Rotator(yaw=yaw))
            cls.started=time.time();cls.stage=1
        elif cls.stage==1:
            u.AutomationLibrary.take_high_res_screenshot(1440,1000,str(path),delay=1)
            cls.started=time.time();cls.stage=2
        elif path.exists() and path.stat().st_mtime>cls.started-2:
            cls.i+=1;cls.stage=0;cls.started=time.time()
Review.handle=u.register_slate_post_tick_callback(Review.tick)
