import unreal as u
# This tool previews doors in PIE; a standalone game has no editor subsystem.
if '-game' not in u.SystemLibrary.get_command_line().lower().split():
    import cell_release_preview
    cell_release_preview.install()
