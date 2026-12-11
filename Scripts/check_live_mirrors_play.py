"""Exercise both mirrors from a real first-person pawn in PIE; never save play-state."""
import unreal as u,time,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
if globals().get('Check') and Check.handle:
    u.unregister_slate_post_tick_callback(Check.handle)
if not u.EditorLevelLibrary.get_game_world():levels.editor_request_begin_play()
class Check:
    start=time.time();phase=0;handle=None
    @classmethod
    def tick(cls,dt):
        if time.time()-cls.start<3:return
        world=u.EditorLevelLibrary.get_game_world()
        if not world:return
        pc=u.GameplayStatics.get_player_controller(world,0)
        pawn=u.GameplayStatics.get_player_pawn(world,0) if pc else None
        if not pawn:return
        if cls.phase in [0,2]:
            x=1820 if cls.phase==0 else 1970
            pawn.set_actor_location(u.Vector(x,535,93),False,True)
            pc.set_control_rotation(u.Rotator(pitch=7,yaw=-90))
            pawn.get_movement_component().stop_movement_immediately()
            assert pawn.get_editor_property('FirstPersonCamera').is_active()
            cls.phase+=1;cls.start=time.time()
        elif cls.phase in [1,3]:
            u.AutomationLibrary.take_high_res_screenshot(1600,1000,str(root/'Saved'/('live_mirror_play_'+str(cls.phase)+'.png')),delay=1)
            cls.phase+=1;cls.start=time.time()
        else:
            mirrors=[a for a in u.GameplayStatics.get_all_actors_of_class(world,u.GlistMirror)]
            assert len(mirrors)==2
            assert all(a.get_editor_property('reflection_target') is None for a in mirrors)
            assert all(not a.get_editor_property('capture').get_editor_property('capture_every_frame') for a in mirrors)
            (root/'Saved/live_mirror_play_report.json').write_text(json.dumps(dict(mirrors=len(mirrors),first_person=True,render_targets=0,reflection_method='Lumen',pawn_locations_tested=[[1820,535,93],[1970,535,93]]),indent=2))
            u.unregister_slate_post_tick_callback(cls.handle)
            levels.editor_request_end_play();u.log('GLIST_MIRROR_PLAY_CHECK_DONE')
Check.handle=u.register_slate_post_tick_callback(Check.tick)
