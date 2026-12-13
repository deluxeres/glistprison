"""Continue the corridor paint across narrow concrete returns beside the shower."""
import datetime
import shutil
import re
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
M=u.MaterialEditingLibrary
A=u.EditorAssetLibrary
backup=root/'Saved/Backups'/('bathroom_corner_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
marker='uv=lerp(plainUV,uv,painted);'
addition='''
// Paint the exposed concrete returns on the outside of the shower corner.
// Include both sides of the narrow return and the bevel between them.
float showerCorner=step(1540,P.x)*step(P.x,1660)*step(250,P.y)*step(P.y,1160)*step(abs(N.z),.65);
painted=max(painted,showerCorner);
'''
# The final shower tile projection still selects the shower-facing side.
names=['M_CellHall_WeatheredConcrete_Expanded','M_Lounge_CorridorConcrete','M_ShowerWalls_OwnerTiles','M_Lounge_SharedShowerConcrete']
changed=[]
for name in names:
 path='/Game/Prison/Materials/'+name
 mat=u.load_asset(path)
 if not mat:continue
 file=root/'Content/Prison/Materials'/(name+'.uasset')
 if file.exists():shutil.copy2(file,backup/file.name)
 if '-run=pythonscript' in u.SystemLibrary.get_command_line().lower():
  preview=path+'_CornerPreview'
  mat=u.load_asset(preview) if A.does_asset_exist(preview) else A.duplicate_asset(path,preview)
 count=0
 for node in M.get_material_expressions(mat):
  if not isinstance(node,u.MaterialExpressionCustom):continue
  code=node.get_editor_property('code')
  if marker not in code:continue
  for old,new in [('if(P.x<-1480)','if(P.x<-1480 && abs(N.x)>.5)'),('if(P.x>80)','if(P.x>80 && abs(N.x)>.5)'),('if(P.y<-2180)','if(P.y<-2180 && abs(N.y)>.5)'),('if(P.y>280)','if(P.y>280 && abs(N.y)>.5)')]:
   code=code.replace(old,new)
  if '// Paint the exposed concrete returns' in code:
   code,replacements=re.subn(r'// Paint the exposed concrete returns.*?painted=max\(painted,showerCorner(?:\*outsideFace)?\);',addition.strip(),code,flags=re.S)
   assert replacements==1,(name,replacements)
  else:
   code=code.replace(marker,addition+marker)
  assert 'showerCorner*outsideFace' not in code

  node.modify();node.set_editor_property('code',code);count+=1
 assert count==2,(name,count)
 M.recompile_material(mat)
 assert A.save_loaded_asset(mat),name
 changed.append(name)
u.log('BATHROOM_CORNER_PAINT_READY '+str(changed))
