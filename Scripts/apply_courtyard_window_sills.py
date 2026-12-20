"""Fit the six glazed courtyard windows with exterior concrete sills."""
import datetime
import shutil
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
map_path = '/Game/Maps/PrisonLayout'
mesh_path = '/Game/Prison/BuildingEnvelope/Meshes/SM_CourtyardWindowSill'
pairs = (
    (2309, 2310, -1), (2311, 2314, -1),
    (168, 607, -1), (1004, 1530, -1),
    (2453, 2646, 1), (1832, 1841, 1),
)

assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
backup = root / 'Saved/Backups' / ('WindowSillInstall_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(root / 'Content/Maps/PrisonLayout.umap', backup / 'PrisonLayout.umap')
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(map_path)
editor = u.get_editor_subsystem(u.EditorActorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors = {actor.get_name(): actor for actor in editor.get_all_level_actors()
          if actor.get_path_name().startswith(map_path + '.')}
targets = []
for frame_id, glass_id, side in pairs:
    frame = actors[f'StaticMeshActor_{frame_id}']
    glass = actors[f'StaticMeshActor_{glass_id}']
    center, extent = frame.get_actor_bounds(False)
    assert frame.get_actor_label().endswith(' | Frame and bars')
    assert glass.get_actor_label() == frame.get_actor_label().replace(' | Frame and bars', ' | Glass')
    assert side * center.y > 2175 and 80 < extent.x < 92 and 90 < extent.z < 100
    assert abs(glass.get_actor_location().x - center.x) < 20
    assert all(material and 'M_GuardObservationGlass_Dirty' in material.get_path_name()
               for material in glass.static_mesh_component.get_materials())
    targets.append((frame, glass, center, extent, side))

assets = u.EditorAssetLibrary
material = u.load_asset('/Game/Prison/BuildingEnvelope/Materials/M_Exterior_MatteConcrete')
assert material
sill = u.load_asset(mesh_path) if assets.does_asset_exist(mesh_path) else None
if not sill:
    dynamic_mesh = u.DynamicMesh()
    u.GeometryScript_Primitives.append_box(
        dynamic_mesh, u.GeometryScriptPrimitiveOptions(), u.Transform(), 192, 34, 9,
        origin=u.GeometryScriptPrimitiveOriginMode.CENTER,
    )
    bevel = u.GeometryScriptMeshBevelOptions()
    bevel.set_editor_property('bevel_distance', 1.25)
    u.GeometryScript_MeshModeling.apply_mesh_polygroup_bevel(dynamic_mesh, bevel)
    assert u.GeometryScript_MeshQueries.get_num_triangle_i_ds(dynamic_mesh) > 12
    assert u.GeometryScript_MeshQueries.get_is_closed_mesh(dynamic_mesh)
    sill, result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        dynamic_mesh, mesh_path, u.GeometryScriptCreateNewStaticMeshAssetOptions())
    assert sill and result == u.GeometryScriptOutcomePins.SUCCESS, result
    sill.set_material(0, material)
    assert assets.save_loaded_asset(sill, False)

new_names = set()
removed = set()
for frame, glass, center, extent, side in targets:
    # The reveal ends at Y +/-2214 cm. Overlap the jamb so no shadow gap opens behind the sill.
    location = u.Vector(center.x, side * 2214, center.z - extent.z - 4.0)
    actor = editor.spawn_actor_from_class(u.StaticMeshActor, location)
    actor.set_actor_label(frame.get_actor_label().replace(' | Frame and bars', ' | Courtyard sill'))
    actor.set_folder_path('Prison/Exterior/Courtyard Windows')
    component = actor.static_mesh_component
    component.set_static_mesh(sill)
    component.set_material(0, material)
    component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    center_out, size_out = actor.get_actor_bounds(False)
    assert 15 < side * center_out.y + size_out.y - 2214 < 19
    new_names.add(actor.get_name())
    removed.add(glass.get_name())
    assert editor.destroy_actor(glass)
    u.log(f'COURTYARD_WINDOW {frame.get_actor_label()} sill={location} glass removed')

after = {actor.get_name() for actor in editor.get_all_level_actors()
         if actor.get_path_name().startswith(map_path + '.')}
assert after == set(actors) - removed | new_names
assert u.EditorLoadingAndSavingUtils.save_map(world, map_path)
u.log(f'COURTYARD_WINDOWS_READY count={len(targets)} backup={backup}')
