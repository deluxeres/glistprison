"""Read-only console diagnostics; no world or asset changes."""
import unreal as u
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
for name in ['r.Lumen.DiffuseIndirect.AsyncCompute','r.Lumen.AsyncCompute','r.RDG.AsyncCompute','r.Nanite.AsyncRasterization','r.Shadow.Virtual.Enable','r.DynamicGlobalIlluminationMethod','r.ReflectionMethod']:
    u.SystemLibrary.execute_console_command(world,name+' ?')
    u.log('GLIST_GPU_SETTING '+name+'='+str(u.SystemLibrary.get_console_variable_int_value(name)))
