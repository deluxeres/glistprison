import unreal as u,json
from pathlib import Path
M=u.MaterialEditingLibrary;A=u.EditorAssetLibrary;ed=u.get_editor_subsystem(u.EditorActorSubsystem)
actors={a.get_name():a for a in ed.get_all_level_actors()}
wall=u.load_asset('/Game/Prison/Materials/M_MessCorner_Concrete_Fixed')
for n in M.get_material_expressions(wall):
 if not isinstance(n,u.MaterialExpressionCustom):continue
 code=n.get_editor_property('code')
 if 'return Texture2DSample' not in code:continue
 if 'step(-84,P.x)' in code:continue
 code=code.replace('return Texture2DSample','v=lerp(.04+saturate((456-P.z)/456.0)*.43,v,step(-84,P.x));\nreturn Texture2DSample')
 n.set_editor_property('code',code)
M.recompile_material(wall);assert A.save_loaded_asset(wall)
for name,mat in [('StaticMeshActor_2039',u.load_asset('/Game/Prison/Materials/M_Lounge_CorridorConcrete')),('StaticMeshActor_1865',wall)]:
 a=actors[name];a.modify();c=a.get_component_by_class(u.StaticMeshComponent);c.modify();c.set_material(0,mat)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.EditorLevelLibrary.editor_invalidate_viewports()
Path('D:/glistprison/Saved/mess_actual_corner_fixed.json').write_text(json.dumps(dict(actual_wall='StaticMeshActor_1865',adjacent_wall_restored='StaticMeshActor_2039',outside_room_preserved=True,level_saved=True),indent=2))
