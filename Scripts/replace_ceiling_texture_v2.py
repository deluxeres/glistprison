"""Replace only the ceiling image; preserve existing material graph and scale."""
import unreal as u,sys,shutil,datetime,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
import import_layout as m
backup=ROOT/'Saved/Backups'/('ceiling_v2_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
texture=m.texture('PrisonCeiling_OwnerReference_v2.png')
texture.set_editor_property('address_x',u.TextureAddress.TA_MIRROR)
texture.set_editor_property('address_y',u.TextureAddress.TA_MIRROR)
assert u.EditorAssetLibrary.save_loaded_asset(texture)
count=0
for name in ['M_015_Ceiling_SatinConcrete','M_CellHall_Ceiling_Darker']:
    shutil.copy2(ROOT/('Content/Prison/Materials/'+name+'.uasset'),backup/(name+'.uasset'))
    mat=u.load_asset('/Game/Prison/Materials/'+name)
    assert mat
    for node in u.MaterialEditingLibrary.get_material_expressions(mat):
        if isinstance(node,u.MaterialExpressionTextureObject):
            old=node.get_editor_property('texture')
            if old and 'PrisonCeiling_OwnerReference' in old.get_name():
                node.set_editor_property('texture',texture);count+=1
    u.MaterialEditingLibrary.recompile_material(mat)
    assert u.EditorAssetLibrary.save_loaded_asset(mat)
assert count==2,count
(ROOT/'Saved/ceiling_v2_report.json').write_text(json.dumps(dict(texture=texture.get_path_name(),materials_updated=count,map_changed=False,backup=str(backup)),indent=2))
u.log('GLIST_CEILING_V2_READY')
