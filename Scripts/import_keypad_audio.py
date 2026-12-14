"""Import the original keypad WAV; does not load or save any map."""
import runpy
from pathlib import Path
import unreal as u
root = Path(__file__).resolve().parents[1]
generators = runpy.run_path(str(root/'Scripts/generate_keypad_audio.py'))
for name, generator, volume in (('S_KeypadSoftTap', 'generate', .75), ('S_KeypadSuccess', 'generate_success', .7)):
    source = generators[generator]()
    asset_path = '/Game/Prison/Audio/' + name
    if name == 'S_KeypadSoftTap' and u.EditorAssetLibrary.does_asset_exist(asset_path):
        continue
    task = u.AssetImportTask()
    task.filename = str(source)
    task.destination_path = '/Game/Prison/Audio'
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    sound = u.load_asset(asset_path)
    assert isinstance(sound, u.SoundWave)
    sound.set_editor_property('volume', volume)
    assert u.EditorAssetLibrary.save_loaded_asset(sound)
u.log('KEYPAD_SOFT_AUDIO_READY')
