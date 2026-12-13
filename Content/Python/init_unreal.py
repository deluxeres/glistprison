"""Gameplay runs in native actors; no editor-only Python door tick is installed."""

# Bound background preparation and editor redraw after loading the project.
import unreal as u
for command in ('t.MaxFPS 40', 'Editor.AsyncStaticMeshCompilationMaxConcurrency 2', 'Editor.AsyncTextureCompilationMaxConcurrency 2'):
    u.SystemLibrary.execute_console_command(None, command)
