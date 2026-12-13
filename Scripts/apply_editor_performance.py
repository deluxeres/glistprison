"""Apply bounded editor rendering and asset compilation for this workstation."""
import unreal as u
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
world=editor.get_editor_world()
commands = [
    't.MaxFPS 40',
    'Editor.AsyncStaticMeshCompilationMaxConcurrency 2',
    'Editor.AsyncTextureCompilationMaxConcurrency 2',
]
for command in commands:
    u.SystemLibrary.execute_console_command(world,command)
u.log('GLIST_EDITOR_PERFORMANCE_APPLIED: 40 FPS; two mesh and two texture builds.')
