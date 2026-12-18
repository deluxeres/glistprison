"""Install the five crouch motions and original-speed standing gait; preserve the saved level."""
import unreal as u,json,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];A=u.EditorAssetLibrary;backup=Path((R/'Saved/CrouchRepair/backup_path.txt').read_text().strip())
worldfiles=[R/'Content/Maps/PrisonLayout.umap',R/'Content/Maps/PrisonExterior.umap'];hashes={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in worldfiles}
jumps=[R/'Content/Prison/Characters/InmateV3/Locomotion/Animations'/(n+'.uasset') for n in ['A_JumpRise','A_Airborne','A_Land','A_BackJumpRise','A_BackAirborne','A_BackLand']];hashes.update({str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in jumps})
bp=u.load_asset('/Game/Prison/Characters/InmateV2/Generated/BP_Inmate_Advanced');cdo=u.get_default_object(bp.generated_class());body=cdo.get_editor_property('mesh');move=cdo.get_editor_property('character_movement')
props=['pause_menu_music','pause_menu_music_volume','pause_menu_music_fade_in','pause_menu_music_fade_out']
def settings():
 r={}
 for p in props:
  v=cdo.get_editor_property(p);r[p]=v.get_path_name() if isinstance(v,u.Object) else str(v)
 return r
music=settings();clips={}
for p in A.list_assets('/Game/Prison/Characters/InmateCrouch/Source'):
 o=u.load_asset(p)
 if isinstance(o,u.AnimSequence):clips[o.get_name().removeprefix('Inmate_CrouchMotions')]=o
# Confirm direction after GLTF conversion and the owner's mesh orientation.
for name,axis,sign in [('CrouchForward',0,1),('CrouchBackward',0,-1),('CrouchLeft',1,-1),('CrouchRight',1,1)]:
 a=clips[name];first=u.AnimationLibrary.get_bone_pose_for_time(a,'mixamorig_Hips',0.,False).translation;last=u.AnimationLibrary.get_bone_pose_for_time(a,'mixamorig_Hips',a.sequence_length,False).translation;delta=u.MathLibrary.transform_direction(body.get_relative_transform(),last-first);u.log('CROUCH_DIRECTION '+name+' '+str(delta));assert delta.to_tuple()[axis]*sign>10,(name,delta)
result=u.GlistLocomotionBuilder.add_inmate_crouch('/Game/Prison/Characters/InmateV3/Locomotion/ABP_Inmate_Advanced',clips,'/Game/Prison/Characters/InmateCrouch/Generated',45.);u.log('CROUCH_BUILD '+result);assert result.startswith('SUCCESS'),result
result=u.GlistLocomotionBuilder.tune_inmate_gait('/Game/Prison/Characters/InmateV3/Locomotion/BS_Inmate_Directional2D',120.,280.,1.,1.);assert result.startswith('SUCCESS'),result
move.modify();cdo.modify()
for prop,value in [('walk_speed',120.),('sprint_speed',280.),('max_walk_speed',120.),('walk_acceleration',700.),('sprint_acceleration',1000.),('max_walk_speed_crouched',45.),('crouched_half_height',70.),('braking_deceleration_walking',650.)]:move.set_editor_property(prop,value)
nav=move.get_editor_property('nav_agent_props');nav.set_editor_property('can_crouch',True);move.set_editor_property('nav_agent_props',nav)
assert A.save_loaded_asset(bp)
assert settings()==music
for p,h in hashes.items():assert hashlib.sha256((R/p).read_bytes()).hexdigest()==h,p
(R/'Saved/CrouchRepair/installed.json').write_text(json.dumps(dict(backup=str(backup),protected_sha256=hashes,music=music,standing_rates=1.,walk=120,run=280,crouch=45),indent=2));u.log('CROUCH_INSTALLED maps_jumps_and_owner_music_preserved=true')
