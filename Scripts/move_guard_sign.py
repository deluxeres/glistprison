"""Move only the existing sign to the adjoining left wall and enlarge 2.5x."""
import unreal as u

ed = u.get_editor_subsystem(u.EditorActorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_name() == 'PrisonLayout_WallPreview_Worn'
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), 'Stop Play first'
was_dirty = bool(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())
actor = next(a for a in ed.get_all_level_actors() if a.get_actor_label() == 'Guard Office - Evidence Sign')
with u.ScopedEditorTransaction('Move and enlarge guard office sign'):
    actor.modify()
    actor.set_actor_location(u.Vector(1850,-2776,195),False,True)
    actor.set_actor_rotation(u.Rotator(pitch=0,yaw=-90,roll=0),False)
    actor.set_actor_scale3d(u.Vector(1.5,1.5,1.5))
ed.set_selected_level_actors([actor])
u.get_editor_subsystem(u.UnrealEditorSubsystem).set_level_viewport_camera_info(u.Vector(1845,-2370,190),u.Rotator(pitch=0,yaw=-90,roll=0))
if not was_dirty:
    assert u.EditorLoadingAndSavingUtils.save_current_level()
u.log('GUARD_SIGN_MOVED: '+str(actor.get_actor_bounds(False))+', saved='+str(not was_dirty))
