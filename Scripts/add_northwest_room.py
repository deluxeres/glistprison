"""Build the empty room behind the north-west corridor door. Run in PrisonLayout."""
import datetime
import re
import shutil
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
E = u.get_editor_subsystem(u.EditorActorSubsystem)
W = u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.'), 'Open PrisonLayout first.'
assert not W.get_game_world(), 'Stop Play first.'
PREVIEW = globals().get('NEW_ROOM_PREVIEW_ONLY', False)
PREFIX = 'Northwest room | '
actors = E.get_all_level_actors()
by_name = {a.get_name(): a for a in actors}
by_label = {a.get_actor_label(): a for a in actors}
door = by_name.get('GlistRoomDoor_4')
assert door, 'North-west corridor door not found.'
dp, de = door.get_actor_bounds(False)
assert abs(dp.x + 2020) < 30 and abs(dp.y - 700) < 30, 'Door was moved; room placement must be checked.'
sources = [by_label.get('Library | Kitchen window 01 | ' + s) for s in ('Frame and bars', 'Glass')]
assert all(sources), 'Library window frame/glass not found.'
cube = u.load_asset('/Engine/BasicShapes/Cube')
wall = u.load_asset('/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded')
floor_mat = u.load_asset('/Game/Prison/Materials/M_010_PolishedConcrete_v1')
diffuser = u.load_asset('/Game/Prison/Materials/M_Lounge_CeilingDiffuser')
ceiling_actor = by_name.get('StaticMeshActor_1092')
assert ceiling_actor and ceiling_actor.get_actor_label().startswith('Ceiling'), 'Ceiling reference missing.'
ceiling_mat = ceiling_actor.static_mesh_component.get_material(0)
assert all((cube, wall, floor_mat, diffuser, ceiling_mat))
M = u.MaterialEditingLibrary
marker = 'uv=lerp(plainUV,uv,painted);'
nodes = [n for n in M.get_material_expressions(wall) if isinstance(n, u.MaterialExpressionCustom) and marker in n.get_editor_property('code')]
assert len(nodes) == 2, 'Unexpected wall material graph.'

# Preserve the currently open world, including unsaved edits, before changing it.
backup = ROOT / 'Saved/Backups' / ('northwest_room_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
backup.mkdir(parents=True, exist_ok=True)
for rel in ('Content/Maps/PrisonLayout.umap', 'Content/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded.uasset'):
    shutil.copy2(ROOT / rel, backup / Path(rel).name)
if not PREVIEW:
    assert u.EditorLoadingAndSavingUtils.save_map(W.get_editor_world(), '/Game/Maps/PrisonLayout'), 'Could not save current edits before backup.'
    shutil.copy2(ROOT / 'Content/Maps/PrisonLayout.umap', backup / 'PrisonLayout_WithCurrentEdits.umap')

def actor(label, cls=u.StaticMeshActor):
    label = PREFIX + label
    a = by_label.get(label)
    if a is None:
        a = E.spawn_actor_from_class(cls, u.Vector())
        by_label[label] = a
    assert isinstance(a, cls), label
    a.modify()
    a.set_actor_label(label)
    a.set_folder_path('Prison/NorthwestRoom')
    a.set_actor_hidden_in_game(False)
    return a

def box(label, lo, hi, material):
    a = actor(label)
    c = a.static_mesh_component
    c.modify()
    c.set_static_mesh(cube)
    c.set_material(0, material)
    c.set_collision_profile_name('BlockAll')
    c.set_editor_property('cast_shadow', True)
    c.set_editor_property('cast_shadow_as_two_sided', True)
    a.set_actor_rotation(u.Rotator(), False)
    a.set_actor_scale3d(u.Vector(*[(hi[i]-lo[i])/100 for i in range(3)]))
    a.set_actor_location(u.Vector(*[(hi[i]+lo[i])/2 for i in range(3)]), False, True)
    return a

def rect(label, pos, rotation, width, height, lumens, kelvin, radius):
    a = actor(label, u.RectLight)
    a.set_actor_location(u.Vector(*pos), False, True)
    a.set_actor_rotation(rotation, False)
    c = a.rect_light_component
    c.modify()
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', u.LightUnits.LUMENS)
    c.set_intensity(lumens)
    c.set_attenuation_radius(radius)
    c.set_editor_property('source_width', width)
    c.set_editor_property('source_height', height)
    c.set_editor_property('use_temperature', True)
    c.set_temperature(kelvin)
    c.set_editor_property('cast_shadows', True)
    c.set_visibility(True)
    return a

# Partition uncovered floor only: existing floor slabs remain intact, without coplanar overlap.
coverage = []
for a in actors:
    if a.get_actor_label().startswith(PREFIX) or not a.get_actor_label().startswith('Floor '):
        continue
    p, e = a.get_actor_bounds(False)
    if abs(p.z+e.z) < 1 and e.z < 30:
        coverage.append((p.x-e.x, p.y-e.y, p.x+e.x, p.y+e.y))
xs = sorted({-3300., -1400.} | {max(-3300., min(-1400., r[i])) for r in coverage for i in (0, 2)})
ys = sorted({700., 2200.} | {max(700., min(2200., r[i])) for r in coverage for i in (1, 3)})
block = '''
// Northwest room: corridor finish on interior walls and opening returns.
float northwestRoom=step(-3318,P.x)*step(P.x,-1382)*step(682,P.y)*step(P.y,2218)*step(abs(N.z),.5);
if(P.x<-3280 && abs(N.x)>.5) northwestRoom*=step(.5,N.x);
if(P.x>-1420 && abs(N.x)>.5) northwestRoom*=step(.5,-N.x);
if(P.y<720 && abs(N.y)>.5) northwestRoom*=step(.5,N.y);
if(P.y>2180 && abs(N.y)>.5) northwestRoom*=step(.5,-N.y);
painted=max(painted,northwestRoom);
'''
with u.ScopedEditorTransaction('Add room behind north-west corridor door'):
    wall.modify()
    for node in nodes:
        code = node.get_editor_property('code')
        code, count = re.subn(r'// Northwest room:.*?painted=max\(painted,northwestRoom\);', block.strip(), code, flags=re.S)
        assert count <= 1
        if not count:
            code = code.replace(marker, block + marker)
        node.modify()
        node.set_editor_property('code', code)
    M.recompile_material(wall)
    for ix, (left, right) in enumerate(zip(xs, xs[1:])):
        for iy, (front, back) in enumerate(zip(ys, ys[1:])):
            x, y = (left+right)/2, (front+back)/2
            if not any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in coverage):
                box(f'Floor {ix:02d}-{iy:02d}', (left, front, -30), (right, back, 0), floor_mat)
    box('Ceiling', (-3314, 700, 456), (-1386, 2214, 486), ceiling_mat)
    box('West wall', (-3314, 700, 0), (-3286, 2214, 456), wall)
    # Existing east wall and front wall already enclose the room and retain the working door.
    for name in ('StaticMeshActor_1657', 'StaticMeshActor_599', 'StaticMeshActor_480', 'StaticMeshActor_540', 'StaticMeshActor_654', 'StaticMeshActor_700'):
        a = by_name[name]
        c = a.static_mesh_component
        c.modify()
        c.set_material(0, wall)
        c.set_editor_property('cast_shadow', True)
        c.set_editor_property('cast_shadow_as_two_sided', True)
    edges = [(-3314., -2835.), (-2665., -2035.), (-1865., -1386.)]
    for i, (left, right) in enumerate(edges, 1):
        box(f'North wall pier {i}', (left, 2186, 0), (right, 2214, 456), wall)
    for i, x in enumerate((-2750., -1950.), 1):
        box(f'Window {i} sill', (x-85, 2186, 0), (x+85, 2214, 184.8), wall)
        box(f'Window {i} header', (x-85, 2186, 375.2), (x+85, 2214, 456), wall)
        for src, part in zip(sources, ('Frame and bars', 'Glass')):
            a = actor(f'Window {i} | {part}')
            sc, c = src.static_mesh_component, a.static_mesh_component
            c.modify()
            c.set_static_mesh(sc.static_mesh)
            for slot in range(sc.get_num_materials()):
                c.set_material(slot, sc.get_material(slot))
            c.set_collision_profile_name(sc.get_collision_profile_name())
            c.set_editor_property('cast_shadow', sc.get_editor_property('cast_shadow'))
            p, r = src.get_actor_location(), src.get_actor_rotation()
            a.set_actor_scale3d(src.get_actor_scale3d())
            a.set_actor_rotation(u.Rotator(pitch=r.pitch, yaw=r.yaw+180, roll=r.roll), False)
            a.set_actor_location(u.Vector(x-(p.x+1100), 2200-(p.y+2200), p.z), False, True)
        box(f'Ceiling fixture {i}', (x-10, 1380, 437), (x+10, 1520, 445), diffuser)
        rect(f'Ceiling soft light {i}', (x, 1450, 435), u.Rotator(pitch=-90), 132, 16, 1100, 4000, 1250)
        rect(f'Window daylight {i}', (x, 2178, 280), u.Rotator(yaw=-90), 155, 170, 110, 5400, 650)
if not PREVIEW:
    assert u.EditorAssetLibrary.save_loaded_asset(wall)
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('NORTHWEST_ROOM_READY: 19 x 15 m, corridor finish, ceiling, two glazed library windows and shadowed soft lighting. Door preserved.')
