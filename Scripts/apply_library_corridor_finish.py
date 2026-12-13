"""Extend the existing corridor wall photograph to library-facing surfaces."""
import datetime
import shutil
from pathlib import Path
import unreal as u

root=Path(__file__).resolve().parents[1]
path='/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded'
asset=root/'Content/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded.uasset'
backup=root/'Saved/Backups'/('library_wall_finish_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(asset,backup/asset.name)
mat=u.load_asset(path)
assert mat
if '-run=pythonscript' in u.SystemLibrary.get_command_line().lower():
    preview=path+'_LibraryPreview'
    mat=u.load_asset(preview) if u.EditorAssetLibrary.does_asset_exist(preview) else u.EditorAssetLibrary.duplicate_asset(path,preview)
    assert mat
marker='uv=lerp(plainUV,uv,painted);'
addition='''
// Library interior. Shared wall backs retain their existing finish.
float libraryInside=step(-1515,P.x)*step(P.x,115)*step(-2215,P.y)*step(P.y,315)*step(abs(N.z),.5);
if(P.x<-1480) libraryInside*=step(.5,N.x);
if(P.x>80) libraryInside*=step(.5,-N.x);
if(P.y<-2180) libraryInside*=step(.5,N.y);
if(P.y>280) libraryInside*=step(.5,-N.y);
painted=max(painted,libraryInside);
'''
changed=0
for node in u.MaterialEditingLibrary.get_material_expressions(mat):
 if not isinstance(node,u.MaterialExpressionCustom):continue
 code=node.get_editor_property('code')
 if marker not in code:continue
 if '// Library interior.' not in code:
  node.modify()
  node.set_editor_property('code',code.replace(marker,addition+marker))
 changed+=1
assert changed==2,changed
u.MaterialEditingLibrary.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat)
u.log('LIBRARY_CORRIDOR_FINISH_READY: two material expressions; interior faces only.')
