"""Import the owner's rigged FBX and existing maps, without touching any level."""
import json
from pathlib import Path
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'SourceAssets/Characters/Inmate'
DEST='/Game/Prison/Characters/Inmate'
assets=u.AssetToolsHelpers.get_asset_tools()

def run():
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    existing=u.load_asset(DEST+'/SK_InmateMixamo') if u.EditorAssetLibrary.does_asset_exist(DEST+'/SK_InmateMixamo') else None
    if not existing or not existing.skeleton:
        task=u.AssetImportTask()
        task.filename=str(SRC/'Inmate_All.fbx')
        task.destination_path=DEST
        task.destination_name='SK_InmateMixamo'
        task.automated=True
        task.save=True
        task.replace_existing=True
        options=u.FbxImportUI()
        options.import_as_skeletal=True
        options.import_mesh=True
        options.import_animations=True
        options.import_materials=False
        options.import_textures=False
        options.automated_import_should_detect_type=False
        options.mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH
        options.anim_sequence_import_data.set_editor_property('use_default_sample_rate',False)
        options.anim_sequence_import_data.set_editor_property('custom_sample_rate',60)
        options.anim_sequence_import_data.set_editor_property('snap_to_closest_frame_boundary',True)
        options.skeletal_mesh_import_data.set_editor_property('convert_scene',True)
        options.skeletal_mesh_import_data.set_editor_property('convert_scene_unit',True)
        task.options=options
        task.factory=u.FbxFactory()
        assets.import_asset_tasks([task])
        u.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
        u.log('INMATE_IMPORTED_OBJECTS '+str(task.imported_object_paths))
    textures={}
    for name in ('BaseColor','Normal','Roughness','Metallic'):
        path=DEST+'/Inmate_'+name
        if not u.EditorAssetLibrary.does_asset_exist(path):
            task=u.AssetImportTask()
            task.filename=str(SRC/('Inmate_'+name+'.png'))
            task.destination_path=DEST
            task.automated=True
            task.save=True
            assets.import_asset_tasks([task])
        tex=u.load_asset(path)
        assert tex,path
        tex.set_editor_property('srgb',name=='BaseColor')
        if name=='Normal':
            tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_NORMALMAP)
        elif name!='BaseColor':
            tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_MASKS)
        u.EditorAssetLibrary.save_loaded_asset(tex)
        textures[name]=tex
    path=DEST+'/M_Inmate'
    mat=u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else assets.create_asset('M_Inmate',DEST,u.Material,u.MaterialFactoryNew())
    lib=u.MaterialEditingLibrary
    lib.delete_all_material_expressions(mat)
    for name,prop in [('BaseColor',u.MaterialProperty.MP_BASE_COLOR),('Normal',u.MaterialProperty.MP_NORMAL),('Roughness',u.MaterialProperty.MP_ROUGHNESS),('Metallic',u.MaterialProperty.MP_METALLIC)]:
        node=lib.create_material_expression(mat,u.MaterialExpressionTextureSample)
        node.texture=textures[name]
        node.sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR if name=='BaseColor' else (u.MaterialSamplerType.SAMPLERTYPE_NORMAL if name=='Normal' else u.MaterialSamplerType.SAMPLERTYPE_MASKS)
        assert lib.connect_material_property(node,'' if name in ('BaseColor','Normal') else 'R',prop)
    lib.recompile_material(mat)
    u.EditorAssetLibrary.save_loaded_asset(mat)
    mesh=u.load_asset(DEST+'/SK_InmateMixamo')
    assert mesh
    slots=list(mesh.materials)
    for slot in slots:
        slot.material_interface=mat
    mesh.set_editor_property('materials',slots)
    u.EditorAssetLibrary.save_loaded_asset(mesh)
    assert mesh.skeleton, 'Missing skeleton'
    report={'assets':list(u.EditorAssetLibrary.list_assets(DEST)),'mesh_bounds':str(mesh.get_bounds()), 'skeleton':str(mesh.skeleton),'api':{n:hasattr(u,n) for n in ('BlueprintGraphEditor','BlueprintGraphPinLibrary','SubobjectDataSubsystem','K2Node_Event')}}
    for obj,name in [(u.BlueprintGraphEditor,'graph'),(u.SubobjectDataSubsystem,'components')]:
        report[name]=[x for x in dir(obj) if not x.startswith('_')]
    for path in report['assets']:
        obj=u.load_asset(path)
        if isinstance(obj,u.AnimSequence):
            report['animation']={'path':path,'length':obj.sequence_length,'skeleton':mesh.skeleton.get_path_name()}
    (ROOT/'Saved/inmate_import_report.json').write_text(json.dumps(report,indent=2,default=str))
    u.log('INMATE_IMPORT_SUCCESS')

if __name__=='__main__':
    run()
