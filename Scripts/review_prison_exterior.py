"""Open a non-destructive overview of the authored exterior for visual review."""
import unreal as u
u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(-14500,-16500,11000),u.Rotator(pitch=-26,yaw=48,roll=0))
u.EditorLevelLibrary.editor_set_game_view(True)
u.log('EXTERIOR_REVIEW_READY')
