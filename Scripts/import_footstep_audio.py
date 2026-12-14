"""Import only the generated footstep sounds; no map changes."""
import runpy
from pathlib import Path
import unreal as u
root = Path(__file__).resolve().parents[1]
sources = runpy.run_path(str(root/'Scripts/generate_footstep_audio.py'))['generate']()
for name, path in sources:
    task = u.AssetImportTask()
    task.filename = str(path)
    task.destination_path = '/Game/Prison/Audio/Footsteps'
    task.destination_name = 'S_Footstep_Soft' + name
    task.automated = True
    task.replace_existing = True
    task.save = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    sound = u.load_asset(task.destination_path+'/'+task.destination_name)
    assert isinstance(sound, u.SoundWave)
    sound.set_editor_property('volume', .8)
    assert u.EditorAssetLibrary.save_loaded_asset(sound)
u.log('FOOTSTEP_AUDIO_READY: four walk and four run variants.')
