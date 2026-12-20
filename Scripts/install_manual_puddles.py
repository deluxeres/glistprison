"""Replace whole-room wetness with three individually editable puddle actors."""
import hashlib
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
A = u.EditorAssetLibrary
bp_path = '/Game/Prison/Water/Puddles/BP_Puddle'
assert not A.does_asset_exist(bp_path), 'Already installed; retain manual placements'
protected = [root / 'Content/Maps/PrisonExterior.umap', root / 'Content/Prison/Materials/M_010_PolishedConcrete_v1.uasset',
             root / 'Content/Prison/Materials/M_017_PrisonYardGround.uasset']
protected += list((root / 'Content/EasyRain').rglob('*.uasset'))
hashes = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()

def snapshot():
    result = {}
    for actor in ed.get_all_level_actors():
        value = dict(label=actor.get_actor_label(), transform=actor.get_actor_transform().export_text())
        if isinstance(actor, u.StaticMeshActor):
            comp = actor.static_mesh_component
            value.update(mesh=comp.static_mesh.get_path_name() if comp.static_mesh else None,
                         materials=[m.get_path_name() if m else None for m in comp.get_materials()])
        result[actor.get_path_name()] = value
    return result

before = snapshot()
by_name = {a.get_name(): a for a in ed.get_all_level_actors()}
floors = [by_name['StaticMeshActor_' + str(n)] for n in (2403,15,21)]
dry = u.load_asset('/Game/Prison/Materials/M_010_PolishedConcrete_v1')
for floor in floors:
    current = floor.static_mesh_component.get_material(0)
    assert current == dry or current.get_path_name().startswith('/Game/Prison/Materials/LaundryWater/EasyRainFinish/'), floor.get_actor_label()
    floor.static_mesh_component.set_material(0, dry)
removed = []
for actor in list(u.GameplayStatics.get_all_actors_of_class(world, u.GlistLaundryWater)):
    removed.append(actor.get_path_name()); assert ed.destroy_actor(actor)
factory = u.BlueprintFactory(); factory.set_editor_property('parent_class', u.GlistLaundryWater)
bp = u.AssetToolsHelpers.get_asset_tools().create_asset('BP_Puddle','/Game/Prison/Water/Puddles',u.Blueprint,factory)
assert bp
u.BlueprintEditorLibrary.compile_blueprint(bp); assert A.save_loaded_asset(bp)
placements = [('Puddle | Washers',(-1190,1740,0),82,(125,52),7),
              ('Puddle | Drain',(-460,1650,0),91,(95,42),23),
              ('Puddle | Small spill',(-980,2040,0),-27,(74,49),42)]
created = []
for label, position, yaw, size, seed in placements:
    actor = ed.spawn_actor_from_class(bp.generated_class(),u.Vector(*position),u.Rotator(yaw=yaw))
    actor.set_actor_label(label); actor.set_folder_path('Prison/Laundry/Puddles')
    actor.set_editor_property('half_extent',u.Vector2D(*size))
    actor.set_editor_property('shape_seed',seed)
    actor.set_editor_property('edge_variation',.14 if seed != 42 else .1)
    actor.set_editor_property('surface_roughness',.11)
    actor.set_editor_property('optical_depth',.55)
    assert not actor.get_components_by_class(u.DecalComponent)
    created.append(actor.get_path_name())
after = snapshot(); changed = {a.get_path_name() for a in floors}
for path, value in before.items():
    if path in removed:
        continue
    expected = dict(value)
    if path in changed:
        expected['materials'] = list(expected['materials']); expected['materials'][0] = dry.get_path_name()
    assert after[path] == expected, path
assert set(after)-set(before) == set(created)
assert len(u.GameplayStatics.get_all_actors_of_class(world,u.GlistLaundryWater)) == 3
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout')
for path, digest in hashes.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest() == digest, path
report = dict(blueprint=bp.get_path_name(),removed_room_water=removed,placed=created,
              floor_restored=dry.get_path_name(),protected_sha256=hashes,
              backup=(root/'Saved/ManualPuddles/backup_path.txt').read_text().strip())
(root/'Saved/ManualPuddles/installed.json').write_text(json.dumps(report,indent=2))
u.log('MANUAL_PUDDLES_READY count=3 room_wetness_removed=true existing_geometry_preserved=true')
