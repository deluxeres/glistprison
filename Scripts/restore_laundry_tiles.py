"""Restore only the owner's laundry tile panels, without reloading the current map."""
import datetime
import json
import shutil
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
preview = globals().get('LAUNDRY_PREVIEW_ONLY', False)
E = u.get_editor_subsystem(u.EditorActorSubsystem)
W = u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.'), 'Open PrisonLayout first.'
assert not W.get_game_world(), 'Stop Play first.'
rows = json.loads((root / 'Scripts/laundry_tiles_layout.json').read_text(encoding='utf-8'))
assert len(rows) == 17
mesh = u.load_asset(rows[0]['mesh'])
assert mesh, 'Original tile asset missing.'
backup = root / 'Saved/Backups' / ('restore_laundry_tiles_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
backup.mkdir(parents=True)
shutil.copy2(root / 'Content/Maps/PrisonLayout.umap', backup / 'PrisonLayout.umap')
if not preview:
    assert u.EditorLoadingAndSavingUtils.save_map(W.get_editor_world(), '/Game/Maps/LaundryTilesBefore_' + backup.name)
    assert u.EditorLoadingAndSavingUtils.save_map(W.get_editor_world(), '/Game/Maps/PrisonLayout')
actors = E.get_all_level_actors()
by_label = {a.get_actor_label(): a for a in actors}
by_tag = {str(t): a for a in actors for t in a.tags if str(t).startswith('LaundryTileOriginal_')}
# Shared edges replace the former overlapping rectangles. The upper row remains partial.
columns = (1284., 1472., 1662., 1851., 2039., 2089.)
yb = (1188.,) + tuple((a + b) / 2 for a, b in zip(columns, columns[1:])) + (2184.,)
levels = (94., 283., 363.)
zb = (0., 188.5, 323., 456.)
restored = []
with u.ScopedEditorTransaction('Restore owner laundry tiles and align overlapping seams'):
    for row in rows:
        tag = 'LaundryTileOriginal_' + row['id']
        a = by_tag.get(tag) or by_label.get(row['label'])
        if not a:
            a = E.spawn_actor_from_class(u.StaticMeshActor, u.Vector(*row['location']), u.Rotator())
        a.modify()
        a.set_actor_label(row['label'])
        a.set_folder_path('Prison/Laundry/Tiles')
        a.tags = list(a.tags) + ([u.Name(tag)] if u.Name(tag) not in a.tags else [])
        c = a.static_mesh_component
        c.modify()
        c.set_static_mesh(mesh)
        for i, path in enumerate(row['materials']):
            if path:
                c.set_material(i, u.load_asset(path))
        p, e = row['center'], row['extent']
        col = min(range(len(columns)), key=lambda i: abs(columns[i] - p[1]))
        level = min(range(len(levels)), key=lambda i: abs(levels[i] - p[2]))
        ry = (yb[col + 1] - yb[col] - .15) / (2 * e[1])
        rz = (zb[level + 1] - zb[level] - .15) / (2 * e[2])
        pitch, yaw, roll = row['rotation']
        a.set_actor_rotation(u.Rotator(pitch=pitch, yaw=yaw, roll=roll), False)
        sx, sy, sz = row['scale']
        # Some panels were turned a quarter turn within the wall plane.
        fx, fz = (rz, ry) if abs(pitch) > 45 else (ry, rz)
        a.set_actor_scale3d(u.Vector(sx * fx, sy, sz * fz))
        loc = row['location']
        a.set_actor_location(u.Vector(loc[0], (yb[col] + yb[col + 1]) / 2 + (loc[1] - p[1]) * ry,
                                      (zb[level] + zb[level + 1]) / 2 + (loc[2] - p[2]) * rz), False, True)
        duplicate = row['id'] == 'StaticMeshActor_1805'
        # Retain the exact duplicate as an editable object, with its rendering disabled.
        c.set_visibility(not duplicate, True)
        a.set_actor_hidden_in_game(duplicate)
        a.set_is_temporarily_hidden_in_editor(duplicate)
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION if duplicate else u.CollisionEnabled.QUERY_AND_PHYSICS)
        restored.append(a)
if not preview:
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('LAUNDRY_TILES_RESTORED: 17 original panels; 16 visible, one exact duplicate retained hidden; seams aligned.')
