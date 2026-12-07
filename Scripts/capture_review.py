import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
camera_info=u.EditorLevelLibrary.get_level_viewport_camera_info()
details={'camera_before':str(camera_info),'rotator_positional':str(u.Rotator(0,90,0)), 'GI':u.SystemLibrary.get_console_variable_int_value('r.DynamicGlobalIlluminationMethod'),'reflections':u.SystemLibrary.get_console_variable_int_value('r.ReflectionMethod')}
(root/'SourceAssets/render_settings.json').write_text(json.dumps(details,indent=2))
u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(x=1050,y=-2380,z=175),u.Rotator(pitch=0,yaw=90,roll=0))
u.EditorLevelLibrary.editor_set_game_view(True)
u.AutomationLibrary.take_high_res_screenshot(1600,1000,str(root/'Saved/PrisonLayout_Unreal.png'),delay=2.0)
u.log('GLIST_RENDER_CAPTURE_REQUESTED')
