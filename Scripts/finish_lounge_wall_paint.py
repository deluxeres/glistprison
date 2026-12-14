"""Extend the lounge paint mask to the current outer wall, including the new corner."""
import datetime,re,shutil
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
E=u.get_editor_subsystem(u.EditorActorSubsystem);W=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.'),'Open PrisonLayout first.'
assert not W.get_game_world(),'Stop Play first.'
actors=E.get_all_level_actors()
outer=next((a for a in actors if a.get_name()=='StaticMeshActor_1487'),None)
assert outer and outer.get_actor_label().startswith('Bare Wall'),'Lounge outer wall not found.'
center,extent=outer.get_actor_bounds(False)
west=center.x;east=-1500.;south=-2200.;north=300.
assert -4500<west<-2850 and extent.y>1000,'Unexpected lounge outer wall.'
mat_path='/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded'
mat=u.load_asset(mat_path);assert mat
M=u.MaterialEditingLibrary
marker='uv=lerp(plainUV,uv,painted);'
nodes=[n for n in M.get_material_expressions(mat) if isinstance(n,u.MaterialExpressionCustom) and marker in n.get_editor_property('code')]
assert len(nodes)==2,len(nodes)
backup=root/'Saved/Backups'/('lounge_full_paint_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
for rel in ('Content/Maps/PrisonLayout.umap','Content/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded.uasset'):
 shutil.copy2(root/rel,backup/Path(rel).name)
block=f'''
// West lounge / sofa room: current outer wall bounds, interior faces and corner returns.
float sofaRoom=step({west-18:.3f},P.x)*step(P.x,{east+18:.3f})*step({south-18:.3f},P.y)*step(P.y,{north+18:.3f})*step(abs(N.z),.5);
if(P.x<{west+20:.3f} && abs(N.x)>.5) sofaRoom*=step(.5,N.x);
if(P.x>{east-20:.3f} && abs(N.x)>.5) sofaRoom*=step(.5,-N.x);
if(P.y<{south+20:.3f} && abs(N.y)>.5) sofaRoom*=step(.5,N.y);
if(P.y>{north-20:.3f} && abs(N.y)>.5) sofaRoom*=step(.5,-N.y);
painted=max(painted,sofaRoom);
'''
with u.ScopedEditorTransaction('Finish lounge walls and expanded corner'):
 mat.modify()
 for n in nodes:
  code=n.get_editor_property('code')
  code,count=re.subn(r'// West lounge / sofa room:.*?painted=max\(painted,sofaRoom\);',block.strip(),code,flags=re.S)
  if count==0:code=code.replace(marker,block+marker)
  else:assert count==1,count
  n.modify();n.set_editor_property('code',code)
 M.recompile_material(mat)
if not globals().get('LOUNGE_PAINT_PREVIEW_ONLY',False):
 assert u.EditorAssetLibrary.save_loaded_asset(mat)
 assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('LOUNGE_FULL_PAINT_READY: west wall='+str(west)+'; corridor stripe and charcoal base extended through expanded corner.')
