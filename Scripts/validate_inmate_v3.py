"""Verify source-frame extraction, map preservation and the existing owner pawn defaults."""
import unreal as u,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];A=u.EditorAssetLibrary
report=json.loads((R/'Saved/LocomotionRepair/installed.json').read_text());backup=Path(report['backup'])
for name in ['PrisonLayout','PrisonExterior']:assert (R/('Content/Maps/'+name+'.umap')).read_bytes()==(backup/(name+'.umap')).read_bytes()
bp=u.load_asset('/Game/Prison/Characters/InmateV2/Generated/BP_Inmate_Advanced');cdo=u.get_default_object(bp.generated_class());body=cdo.get_editor_property('mesh')
assert body.get_editor_property('anim_class').get_path_name()==report['new_anim_class']
for p,expected in report['preserved_settings'].items():
 v=cdo.get_editor_property(p);value=v.get_path_name() if isinstance(v,u.Object) else str(v);assert value==expected,(p,value,expected)
mapping=[('A_JumpRise','Regular_Jump',.5,.8),('A_Airborne','Regular_Jump',.8,1.1),('A_Land','Regular_Jump',1.1,50/30),('A_BackJumpRise','Back_Jump',5/30,10/30),('A_BackAirborne','Back_Jump',10/30,.6),('A_BackLand','Back_Jump',.6,28/30)]
for target,source,start,end in mapping:
 a=u.load_asset('/Game/Prison/Characters/InmateV3/Locomotion/Animations/'+target);src=u.load_asset('/Game/Prison/Characters/InmateV3/Source/Inmate_SelectedMotions'+source);assert abs(a.sequence_length-(end-start))<.0001
 for bone in ['mixamorig_Spine','mixamorig_LeftUpLeg','mixamorig_RightFoot']:
  for fraction in [0,.5,1.]:
   x=u.AnimationLibrary.get_bone_pose_for_time(a,bone,a.sequence_length*fraction,False);y=u.AnimationLibrary.get_bone_pose_for_time(src,bone,start+(end-start)*fraction,False)
   assert sum((p-q)**2 for p,q in zip(x.translation.to_tuple(),y.translation.to_tuple()))<.01,(target,bone,'translation')
   assert abs(sum(p*q for p,q in zip(x.rotation.to_tuple(),y.rotation.to_tuple())))>.9999,(target,bone,'rotation')
 assert not a.get_editor_property('enable_root_motion')
u.log('V3_PRESERVATION_PASS exact_source_ranges=true maps_unchanged=true owner_music_preserved=true')
