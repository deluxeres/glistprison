"""Match the long window wall to adjacent corridor concrete, including relief/gloss."""
import unreal as u,json,re,shutil,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1]
A=u.EditorAssetLibrary;M=u.MaterialEditingLibrary
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.')
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
backup=root/'Saved/Backups'/('mess_corner_surface_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
a=next(a for a in ed.get_all_level_actors() if a.get_name()=='StaticMeshActor_1865')
c=a.get_component_by_class(u.StaticMeshComponent)
old=c.get_material(0)
src='/Game/Prison/Materials/M_Lounge_CorridorConcrete'
dst='/Game/Prison/Materials/M_MessCorner_MatchedConcrete'
assert not A.does_asset_exist(dst), 'Already applied; inspect existing material instead'
mat=A.duplicate_asset(src,dst);assert mat
codes=[]
for n in M.get_material_expressions(mat):
 if not isinstance(n,u.MaterialExpressionCustom):continue
 code=n.get_editor_property('code')
 if 'uv=lerp(plainUV,uv,painted);' not in code:continue
 code,count=re.subn(r'float painted=[^;]+;', 'float painted=step(abs(N.z),.5)*step(-84,P.x);',code)
 assert count==1
 n.set_editor_property('code',code);codes.append(code)
assert len(codes)==2,len(codes)
assert M.get_material_property_input_node(mat,u.MaterialProperty.MP_NORMAL)
assert M.get_material_property_input_node(mat,u.MaterialProperty.MP_ROUGHNESS)
M.recompile_material(mat);assert A.save_loaded_asset(mat)
with u.ScopedEditorTransaction('Match mess hall corner concrete surface'):
 a.modify();c.modify();c.set_material(0,mat)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
# Review the reported seam without changing any actor transforms.
camera=u.EditorLevelLibrary.get_level_viewport_camera_info()
u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(344.6154,1714.3643,227.5109),u.Rotator(pitch=-4,yaw=106,roll=0))
u.EditorLevelLibrary.editor_invalidate_viewports()
(root/'Saved/mess_corner_surface_report.json').write_text(json.dumps(dict(backup=str(backup),actor=a.get_name(),old=old.get_path_name(),new=dst,source=src,code=codes,normal_connected=True,roughness_connected=True,level_saved=True,previous_camera=str(camera)),indent=2))
