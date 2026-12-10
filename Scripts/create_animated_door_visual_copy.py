"""Create a review-only map copy; never save preview poses to the main map."""
import unreal as u
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Tests/AnimatedRoomDoorVisual')
