"""Import edited copies, leaving the level and the original Meshy asset untouched."""
import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
audit=json.loads((root/'Saved/ShowerMesh/audit.json').read_text(encoding='utf-8'))
old=u.load_asset(audit['mesh']);assert old
def bounds(mesh):
    b=mesh.get_bounding_box();return [[b.min.x,b.min.y,b.min.z],[b.max.x,b.max.y,b.max.z]]
rows=dict(original=bounds(old),new=[])
dest='/Game/Prison/Props/ShowerOpen'
for name in ['NoPartitions','KeepNegativeEnd','KeepPositiveEnd']:
    asset='SM_Shower_'+name
    task=u.AssetImportTask();task.filename=str(root/'SourceAssets/ShowerStalls'/(asset+'.obj'));task.destination_path=dest;task.destination_name=asset;task.automated=True;task.save=True
    o=u.FbxImportUI();o.import_mesh=True;o.import_materials=False;o.import_textures=False;o.automated_import_should_detect_type=False;o.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    o.static_mesh_import_data.set_editor_property('convert_scene',False);o.static_mesh_import_data.set_editor_property('convert_scene_unit',False);o.static_mesh_import_data.set_editor_property('combine_meshes',True)
    o.static_mesh_import_data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task.options=o;task.factory=u.FbxFactory();u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh=u.load_asset(dest+'/'+asset);assert mesh
    mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert u.EditorAssetLibrary.save_loaded_asset(mesh)
    rows['new'].append(dict(name=asset,bounds=bounds(mesh),slots=[str(x.material_slot_name) for x in mesh.static_materials]))
(root/'Saved/ShowerMesh/import_report.json').write_text(json.dumps(rows,indent=2))
u.log('GLIST_OPEN_SHOWER_COPIES_IMPORTED')
