"""Run in the open PrisonLayout editor: library finish/window, retaining owner tile panels."""
import datetime
import json
import re
import shutil
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
preview = globals().get('LAUNDRY_PREVIEW_ONLY', False)
E = u.get_editor_subsystem(u.EditorActorSubsystem)
W = u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.'), 'Open PrisonLayout first.'
assert not W.get_game_world(), 'Stop Play first.'
actors = E.get_all_level_actors()
by_name = {a.get_name(): a for a in actors}
by_label = {a.get_actor_label(): a for a in actors}
wall_ids = ('234', '357', '828', '1311', '1657', '1667', '1760', '1865')
walls = [by_name['StaticMeshActor_' + i] for i in wall_ids]
assert all(a.get_actor_label().startswith(('Bare Wall', 'Window reveal')) for a in walls)
sources = [by_label['Library | Kitchen window 01 | ' + s] for s in ('Frame and bars', 'Glass')]
material_names = ('M_CellHall_WeatheredConcrete_Expanded', 'M_MessCorner_MatchedConcrete')
materials = [u.load_asset('/Game/Prison/Materials/' + s) for s in material_names]
marker = 'uv=lerp(plainUV,uv,painted);'
nodes = [[n for n in u.MaterialEditingLibrary.get_material_expressions(m)
          if isinstance(n, u.MaterialExpressionCustom) and marker in n.get_editor_property('code')]
         for m in materials]
assert all(len(group) == 2 for group in nodes), 'Unexpected wall material graph.'
backup = root / 'Saved/Backups' / ('laundry_finish_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
backup.mkdir(parents=True)
for rel in ['Content/Maps/PrisonLayout.umap'] + ['Content/Prison/Materials/' + n + '.uasset' for n in material_names]:
    shutil.copy2(root / rel, backup / Path(rel).name)
if not preview:
    # Capture the actual open scene, including the owner's unsaved tile panels.
    assert u.EditorLoadingAndSavingUtils.save_map(W.get_editor_world(), '/Game/Maps/LaundryBefore_' + backup.name), 'Could not back up the live scene.'
    assert u.EditorLoadingAndSavingUtils.save_map(W.get_editor_world(), '/Game/Maps/PrisonLayout')

block = '''// Laundry interior: retain the finish on the other side of shared walls.
float laundry=step(-1418,P.x)*step(P.x,-51)*step(682,P.y)*step(P.y,2218)*step(abs(N.z),.5);
if(P.x<-1380 && abs(N.x)>.5) laundry*=step(.5,N.x);
if(P.x>-89 && abs(N.x)>.5) laundry*=step(.5,-N.x);
if(P.y<720 && abs(N.y)>.5) laundry*=step(.5,N.y);
if(P.y>2180 && abs(N.y)>.5) laundry*=step(.5,-N.y);
painted=max(painted,laundry);'''

def fit_vertical(a, bottom, top):
    p, e = a.get_actor_bounds(False)
    ratio = (top - bottom) / (2 * e.z)
    s = a.get_actor_scale3d()
    loc = a.get_actor_location()
    a.modify()
    a.set_actor_scale3d(u.Vector(s.x, s.y, s.z * ratio))
    a.set_actor_location(u.Vector(loc.x, loc.y, (bottom + top) / 2 + (loc.z - p.z) * ratio), False, True)

with u.ScopedEditorTransaction('Library walls and window in laundry; preserve owner tiles'):
    for mat, group in zip(materials, nodes):
        mat.modify()
        for node in group:
            code = node.get_editor_property('code')
            code, count = re.subn(r'// Laundry interior:.*?painted=max\(painted,laundry\);', block, code, flags=re.S)
            assert count <= 1
            node.modify()
            node.set_editor_property('code', code if count else code.replace(marker, block + '\n' + marker))
        u.MaterialEditingLibrary.recompile_material(mat)
    # Owner-placed tile panels are retained; restore_laundry_tiles.py aligns their seams.
    # Keep exterior material slots and the neighbouring room's existing finish.
    for wall in walls:
        c = wall.static_mesh_component
        for slot, old in enumerate(c.get_materials()):
            if old and ('Tile' in old.get_name() or 'WashroomPaint' in old.get_name()):
                c.modify()
                c.set_material(slot, materials[0])
    fit_vertical(by_name['StaticMeshActor_1311'], 0, 184.8)
    fit_vertical(by_name['StaticMeshActor_828'], 375.2, 456)
    for src, suffix in zip(sources, ('Frame and bars', 'Glass')):
        label = 'Laundry | Library window | ' + suffix
        target = by_label.get(label)
        if not target:
            target = E.spawn_actor_from_class(u.StaticMeshActor, u.Vector(), u.Rotator())
        target.modify()
        target.set_actor_label(label)
        target.set_folder_path('Prison/Laundry/Windows')
        c, original = target.static_mesh_component, src.static_mesh_component
        c.modify()
        c.set_static_mesh(original.static_mesh)
        for slot, material in enumerate(original.get_materials()):
            c.set_material(slot, material)
        c.set_collision_profile_name(original.get_collision_profile_name())
        c.set_editor_property('cast_shadow', original.get_editor_property('cast_shadow'))
        target.set_actor_scale3d(src.get_actor_scale3d())
        r = src.get_actor_rotation()
        target.set_actor_rotation(u.Rotator(pitch=r.pitch, yaw=r.yaw + 180, roll=r.roll), False)
        p = src.get_actor_location()
        target.set_actor_location(u.Vector(-900 - (p.x + 1100), 2200 - (p.y + 2200), p.z), False, True)
    for a in actors:
        if not a.get_actor_label().startswith(('Window iron bar', 'Window frame stile', 'Window crossbar')):
            continue
        p, _ = a.get_actor_bounds(False)
        if -1000 < p.x < -800 and 2180 < p.y < 2220:
            assert E.destroy_actor(a)

if not preview:
    for mat in materials:
        assert u.EditorAssetLibrary.save_loaded_asset(mat)
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(backup / 'report.json').write_text(json.dumps({'preview': preview, 'owner_tiles_preserved': True}, indent=2), encoding='utf-8')
u.log('LAUNDRY_FINISH_READY: library wall paint and glazed window; owner tile panels preserved.')
