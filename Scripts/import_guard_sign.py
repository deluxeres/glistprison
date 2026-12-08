"""Import the supplied Meshy GLB without changing its mesh or UVs; add to current map."""
import json
import struct
import shutil
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
DEST = '/Game/Prison/Props/GuardSign'
ASSETS = u.EditorAssetLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()


def unpack_source():
    raw = (ROOT/'SourceAssets/GuardSign/GuardSign.glb').read_bytes()
    size = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20+size])
    binary = memoryview(raw)[28+size:]
    out = ROOT/'Saved/GuardSignImport'
    out.mkdir(parents=True, exist_ok=True)
    for i, name in enumerate(('BaseColor', 'MetallicRoughness', 'Normal')):
        view = doc['bufferViews'][doc['images'][i]['bufferView']]
        start = view.get('byteOffset', 0)
        (out/(name+'.jpg')).write_bytes(binary[start:start+view['byteLength']])

    def values(index):
        accessor = doc['accessors'][index]
        view = doc['bufferViews'][accessor['bufferView']]
        count = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[accessor['type']]
        code = {5123: 'H', 5125: 'I', 5126: 'f'}[accessor['componentType']]
        fmt = '<'+code*count
        stride = view.get('byteStride', struct.calcsize(fmt))
        start = view.get('byteOffset', 0)+accessor.get('byteOffset', 0)
        return [struct.unpack_from(fmt, binary, start+i*stride) for i in range(accessor['count'])]

    primitive = doc['meshes'][0]['primitives'][0]
    attrs = primitive['attributes']
    # glTF meters/Y up -> Unreal centimeters/Z up, front faces local -X.
    with (out/'SM_GuardSign.obj').open('w', encoding='ascii') as f:
        f.write('o GuardSign\n')
        for x,y,z in values(attrs['POSITION']):
            f.write('v %.8g %.8g %.8g\n'%(-z*100,x*100,y*100))
        for x,y,z in values(attrs['NORMAL']):
            f.write('vn %.8g %.8g %.8g\n'%(-z,x,y))
        for x,y in values(attrs['TEXCOORD_0']):
            f.write('vt %.8g %.8g\n'%(x,1-y))
        indices = [i[0]+1 for i in values(primitive['indices'])]
        for i in range(0,len(indices),3):
            f.write('f '+' '.join('%d/%d/%d'%(j,j,j) for j in (indices[i],indices[i+2],indices[i+1]))+'\n')
    return out


def run():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() == 'PrisonLayout_WallPreview_Worn', world.get_path_name()
    assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), 'Stop Play first'
    was_dirty = bool(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())
    backup = ROOT/'Saved/Backups/PrisonLayout_Worn_before_guard_sign.umap'
    backup.parent.mkdir(parents=True, exist_ok=True)
    if not backup.exists():
        shutil.copy2(ROOT/'Content/Maps/PrisonLayout_WallPreview_Worn.umap', backup)
    out = unpack_source()
    mesh_path = DEST+'/SM_GuardSign'
    if not ASSETS.does_asset_exist(mesh_path):
        task = u.AssetImportTask()
        task.filename = str(out/'SM_GuardSign.obj')
        task.destination_path = DEST
        task.destination_name = 'SM_GuardSign'
        task.automated = True
        task.save = True
        options = u.FbxImportUI()
        options.import_mesh = True
        options.import_materials = False
        options.import_textures = False
        options.automated_import_should_detect_type = False
        options.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        options.static_mesh_import_data.set_editor_property('convert_scene', False)
        options.static_mesh_import_data.set_editor_property('convert_scene_unit', False)
        options.static_mesh_import_data.set_editor_property('combine_meshes', True)
        options.static_mesh_import_data.set_editor_property('normal_import_method', u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        task.options = options
        task.factory = u.FbxFactory()
        TOOLS.import_asset_tasks([task])
    mesh = u.load_asset(mesh_path)
    assert mesh, 'Sign mesh import failed'
    textures = {}
    for name in ('BaseColor','MetallicRoughness','Normal'):
        path = DEST+'/'+name
        if not ASSETS.does_asset_exist(path):
            task = u.AssetImportTask()
            task.filename = str(out/(name+'.jpg'))
            task.destination_path = DEST
            task.automated = True
            task.save = True
            TOOLS.import_asset_tasks([task])
        tex = u.load_asset(path)
        assert tex, path
        tex.set_editor_property('srgb', name == 'BaseColor')
        if name == 'Normal':
            tex.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property('flip_green_channel', True)
        elif name == 'MetallicRoughness':
            tex.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_MASKS)
        ASSETS.save_loaded_asset(tex)
        textures[name] = tex
    mat_path = DEST+'/M_GuardSign'
    mat = u.load_asset(mat_path) if ASSETS.does_asset_exist(mat_path) else TOOLS.create_asset('M_GuardSign',DEST,u.Material,u.MaterialFactoryNew())
    lib = u.MaterialEditingLibrary
    lib.delete_all_material_expressions(mat)
    mat.set_editor_property('two_sided', True)
    for name, channels in [('BaseColor',[('',u.MaterialProperty.MP_BASE_COLOR)]),('Normal',[('',u.MaterialProperty.MP_NORMAL)]),('MetallicRoughness',[('G',u.MaterialProperty.MP_ROUGHNESS),('B',u.MaterialProperty.MP_METALLIC)])]:
        node = lib.create_material_expression(mat,u.MaterialExpressionTextureSample)
        node.texture = textures[name]
        node.sampler_type = u.MaterialSamplerType.SAMPLERTYPE_NORMAL if name == 'Normal' else (u.MaterialSamplerType.SAMPLERTYPE_MASKS if name == 'MetallicRoughness' else u.MaterialSamplerType.SAMPLERTYPE_COLOR)
        for channel, prop in channels:
            assert lib.connect_material_property(node,channel,prop)
    lib.recompile_material(mat)
    ASSETS.save_loaded_asset(mat)
    mesh.set_material(0,mat)
    ASSETS.save_loaded_asset(mesh)
    editor = u.get_editor_subsystem(u.EditorActorSubsystem)
    actor = next((a for a in editor.get_all_level_actors() if a.get_actor_label() == 'Guard Office - Evidence Sign'),None)
    with u.ScopedEditorTransaction('Add guard office wall sign'):
        if actor is None:
            actor = editor.spawn_actor_from_class(u.StaticMeshActor,u.Vector(1850,-2776,195))
        actor.modify()
        actor.set_actor_label('Guard Office - Evidence Sign')
        actor.set_folder_path('Prison/Guard Office/Props')
        actor.static_mesh_component.set_static_mesh(mesh)
        actor.static_mesh_component.set_material(0,mat)
        actor.static_mesh_component.set_collision_profile_name('NoCollision')
        actor.set_actor_location(u.Vector(1850,-2776,195),False,True)
        actor.set_actor_rotation(u.Rotator(pitch=0,yaw=-90,roll=0),False)
        actor.set_actor_scale3d(u.Vector(1.5,1.5,1.5))
    editor.set_selected_level_actors([actor])
    u.get_editor_subsystem(u.UnrealEditorSubsystem).set_level_viewport_camera_info(u.Vector(1845,-2370,190),u.Rotator(pitch=0,yaw=-90,roll=0))
    if not was_dirty:
        assert u.EditorLoadingAndSavingUtils.save_current_level()
    report = {'actor':actor.get_actor_label(),'position_cm':[1850,-2776,195],'size_cm':[285,181,15],'map_saved':not was_dirty,'materials':'original GLB base color, normal, metallic/roughness','source_triangles':515672}
    (ROOT/'Saved/guard_sign_report.json').write_text(json.dumps(report,indent=2))
    u.log('GUARD_SIGN_SUCCESS '+json.dumps(report))


if __name__ == '__main__':
    run()
