"""Add EasyRain wet concrete only inside laundry and retain shallow interactive water."""
import hashlib
import json
from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[1]
A, M = u.EditorAssetLibrary, u.MaterialEditingLibrary
folder = '/Game/Prison/Materials/LaundryWater/EasyRainFinish'
master_path = folder + '/M_Laundry_WetConcrete'
assert not A.does_asset_exist(master_path), 'Already installed; preserve manual edits'
protected = [root / 'Content/Maps/PrisonExterior.umap', root / 'Content/Prison/Materials/M_010_PolishedConcrete_v1.uasset',
             root / 'Content/Prison/Materials/M_017_PrisonYardGround.uasset']
protected += list((root / 'Content/EasyRain').rglob('*.uasset'))
hashes = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
by_name = {a.get_name(): a for a in ed.get_all_level_actors()}
floors = [by_name['StaticMeshActor_' + str(n)] for n in (2403, 15, 21)]
original = u.load_asset('/Game/Prison/Materials/M_010_PolishedConcrete_v1')
assert all(a.static_mesh_component.get_material(0) == original for a in floors)
assert by_name['StaticMeshActor_1826'].static_mesh_component.get_material(0).get_path_name().startswith('/Game/Prison/Materials/M_017_PrisonYardGround.')

def snapshot():
    result = {}
    for actor in ed.get_all_level_actors():
        value = dict(label=actor.get_actor_label(), transform=actor.get_actor_transform().export_text())
        if isinstance(actor, u.StaticMeshActor):
            comp = actor.static_mesh_component
            value['mesh'] = comp.static_mesh.get_path_name() if comp.static_mesh else None
            value['materials'] = [m.get_path_name() if m else None for m in comp.get_materials()]
        result[actor.get_path_name()] = value
    return result

before = snapshot()
mat = A.duplicate_asset(original.get_path_name(), master_path)
assert isinstance(mat, u.Material) and not mat.get_editor_property('use_material_attributes')

def node(cls, **values):
    obj = M.create_material_expression(mat, cls)
    for name, value in values.items():
        obj.set_editor_property(name, value)
    return obj

def link(source, output, target, pin):
    assert M.connect_material_expressions(source, output, target, pin), (source, output, pin)

attrs = node(u.MaterialExpressionMakeMaterialAttributes)
connections = []
for prop, pin in [('BASE_COLOR','BaseColor'), ('METALLIC','Metallic'), ('SPECULAR','Specular'),
                  ('ROUGHNESS','Roughness'), ('NORMAL','Normal'), ('EMISSIVE_COLOR','EmissiveColor'),
                  ('AMBIENT_OCCLUSION','AmbientOcclusion'), ('WORLD_POSITION_OFFSET','WorldPositionOffset')]:
    key = getattr(u.MaterialProperty, 'MP_' + prop)
    source = M.get_material_property_input_node(mat, key)
    if source:
        link(source, M.get_material_property_input_node_output_name(mat, key), attrs, pin)
        connections.append(pin)
assert 'BaseColor' in connections and 'Roughness' in connections, connections
fn = node(u.MaterialExpressionMaterialFunctionCall)
assert fn.set_material_function(u.load_asset('/Game/EasyRain/Materials/Functions/MF_EasyRain_Puddles'))
link(attrs, '', fn, 'Material Attributes')
position = node(u.MaterialExpressionWorldPosition)
xy = node(u.MaterialExpressionComponentMask, r=True, g=True)
link(position, '', xy, ''); link(xy, '', fn, 'World Position XY')
controls = {'Puddle Coverage': .22, 'Puddle Sharpness': 12., 'Puddle Wetness Falloff': 1.15,
            'Puddle Mask Scale': 1600., 'Wind Normal Intensity': .012, 'Wind Speed': .04, 'Wind Ripple Tiling': 1.}
for name, value in controls.items():
    link(node(u.MaterialExpressionScalarParameter, parameter_name=name, default_value=value), '', fn, name)
zero = node(u.MaterialExpressionConstant, r=0.)
for name in ['Rain Normal Intensity', 'Rain Ripples Amount', 'Rain Ripples Speed']:
    link(zero, '', fn, name)
link(node(u.MaterialExpressionConstant, r=1.), '', fn, 'Rain Ripples Tiling')
link(node(u.MaterialExpressionStaticBool, value=False), '', fn, 'Add Displacement?')
region = node(u.MaterialExpressionCustom, output_type=u.CustomMaterialOutputType.CMOT_FLOAT1)
pin = u.CustomInput(); pin.set_editor_property('input_name', 'P'); region.set_editor_property('inputs', [pin])
region.set_editor_property('code', '''
float edge=min(min(P.x+1384,-84-P.x),min(P.y-720,2180-P.y));
return smoothstep(0,20,edge)*(1-smoothstep(0.5,2,abs(P.z)));
''')
link(position, '', region, 'P')
blend = node(u.MaterialExpressionBlendMaterialAttributes)
link(attrs, '', blend, 'A'); link(fn, 'Material Attributes', blend, 'B'); link(region, '', blend, 'Alpha')
mat.set_editor_property('use_material_attributes', True)
assert M.connect_material_property(blend, '', u.MaterialProperty.MP_MATERIAL_ATTRIBUTES)
M.layout_material_expressions(mat); M.recompile_material(mat); assert A.save_loaded_asset(mat)
instance = u.AssetToolsHelpers.get_asset_tools().create_asset('MI_Laundry_AfterWashing', folder, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
M.set_material_instance_parent(instance, mat); M.update_material_instance(instance)
for name, value in {'Override Blueprint Globals':True, 'Use Puddles':True, 'Add Puddle Displacement?':False,
                    'Z Mask':True, 'Slope Angle Cutoff':True, 'BlueprintGlobalsMultiplier':False}.items():
    M.set_material_instance_static_switch_parameter_value(instance, name, value)
    assert M.get_material_instance_static_switch_parameter_value(instance, name) == value, name
controls.update({'Surface Wetness Amount':.32, 'Wet Surface Darkening':.2, 'Water Specular':.5, 'Puddle Opacity':0.})
for name, value in controls.items():
    M.set_material_instance_scalar_parameter_value(instance, name, value)
    assert abs(M.get_material_instance_scalar_parameter_value(instance, name) - value) < .001, name
M.set_material_instance_vector_parameter_value(instance, 'Puddle Color', u.LinearColor(.44,.48,.5,1))
M.update_material_instance(instance); assert A.save_loaded_asset(instance)
for actor in floors:
    actor.static_mesh_component.set_material(0, instance)

# Only old downward-facing floor decals in this room are eligible; wall decor is retained.
removed = []
for actor in list(ed.get_all_level_actors()):
    if not isinstance(actor, u.DecalActor):
        continue
    comp = actor.decal; p = comp.get_world_location()
    normal = u.MathLibrary.get_forward_vector(comp.get_world_rotation())
    if -1384 < p.x < -84 and 720 < p.y < 2180 and abs(p.z) < 70 and abs(normal.z) > .9:
        removed.append(actor.get_path_name()); assert ed.destroy_actor(actor)
water = u.GameplayStatics.get_all_actors_of_class(world, u.GlistLaundryWater)
assert len(water) <= 1
if not water:
    water = [ed.spawn_actor_from_class(u.GlistLaundryWater, u.Vector(-734,1450,0))]
water = water[0]
water.set_actor_label('Laundry | Shallow puddles and foot ripples')
water.set_folder_path('Prison/Laundry/Water')
assert not water.get_components_by_class(u.DecalComponent), 'Projected wet-floor layer must be removed from native class'
after = snapshot(); changed_floor_paths = {a.get_path_name() for a in floors}
for path, value in before.items():
    if path in removed:
        continue
    expected = dict(value)
    if path in changed_floor_paths:
        expected['materials'] = list(expected['materials']); expected['materials'][0] = instance.get_path_name()
    assert after[path] == expected, path
assert set(after) - set(before) <= {water.get_path_name()}
assert u.EditorLoadingAndSavingUtils.save_map(world, '/Game/Maps/PrisonLayout')
for path, digest in hashes.items():
    assert hashlib.sha256((root / path).read_bytes()).hexdigest() == digest, path
report = dict(material=instance.get_path_name(), water=water.get_path_name(), removed_floor_decals=removed,
              projected_water_decals=0, protected_sha256=hashes, controls=controls,
              backup=(root / 'Saved/LaundryWetRefresh/backup_path.txt').read_text().strip())
(root / 'Saved/LaundryWetRefresh/installed.json').write_text(json.dumps(report, indent=2))
u.log('LAUNDRY_WET_FINISH_READY floor_decals_removed=' + str(len(removed)) + ' native_projected_layer_removed=true yard_unchanged=true')
