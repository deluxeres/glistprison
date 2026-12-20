"""Move the courtyard window fills just inside and finish the visible steel."""
import datetime
import shutil
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
map_path = '/Game/Maps/PrisonLayout'
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
backup = root / 'Saved/Backups' / ('WindowLighting_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(root / 'Content/Maps/PrisonLayout.umap', backup / 'PrisonLayout.umap')
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(map_path)
editor = u.get_editor_subsystem(u.EditorActorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors = {actor.get_name(): actor for actor in editor.get_all_level_actors()
          if actor.get_path_name().startswith(map_path + '.')}
steel = u.load_asset('/Game/Prison/Materials/M_GuardObservationFrame_WornSteel')
assert steel

for light_id, frame_id in ((15,2309),(0,2311),(6,168),(17,1004),(23,2453),(12,1832)):
    actor = actors[f'SpotLight_{light_id}']
    frame = actors[f'StaticMeshActor_{frame_id}']
    assert isinstance(actor, u.SpotLight) and frame.get_actor_label().endswith(' | Frame and bars')
    origin = actor.get_actor_location()
    forward = actor.get_actor_forward_vector()
    side = 1 if origin.y > 0 else -1
    assert side * origin.y > 2300 and side * forward.y < -.8, actor.get_name()
    distance = (side * 2160 - origin.y) / forward.y
    position = origin + forward * distance
    assert 180 < position.z < 355, position
    actor.set_actor_location(position, False, False)
    light = actor.get_component_by_class(u.SpotLightComponent)
    # Keep the direction through the window. Compensate for the shorter distance to the room.
    light.set_intensity(light.intensity * (500 / (500 + distance)) ** 2)
    light.set_light_function_material(None)
    light.set_volumetric_scattering_intensity(0.)
    light.set_specular_scale(.35)
    frame.static_mesh_component.set_material(0, steel)
    u.log(f'COURTYARD_LIGHT {actor.get_name()} moved {distance:.1f} cm along beam')

assert u.EditorLoadingAndSavingUtils.save_map(world, map_path)
u.log(f'COURTYARD_LIGHTS_READY backup={backup}')
