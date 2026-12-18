"""Reduce excessive cadence and match the walk/run speeds, preserving the finished jump clips."""
import unreal as u,json,datetime,shutil,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];A=u.EditorAssetLibrary
folder=R/'Content/Prison/Characters/InmateV3/Locomotion'
unchanged=[R/'Content/Maps/PrisonLayout.umap',R/'Content/Maps/PrisonExterior.umap',folder/'ABP_Inmate_Advanced.uasset']+[folder/'Animations'/(name+'.uasset') for name in ['A_JumpRise','A_Airborne','A_Land','A_BackJumpRise','A_BackAirborne','A_BackLand']]
hashes={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in unchanged}
backup=R/'Saved/Backups'/('GaitTempo_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
for p in unchanged+[folder/'BS_Inmate_Directional2D.uasset',R/'Content/Prison/Characters/InmateV2/Generated/BP_Inmate_Advanced.uasset']:shutil.copy2(p,backup/p.name)
bp=u.load_asset('/Game/Prison/Characters/InmateV2/Generated/BP_Inmate_Advanced');cdo=u.get_default_object(bp.generated_class());move=cdo.get_editor_property('character_movement')
props=['pause_menu_music','pause_menu_music_volume','pause_menu_music_fade_in','pause_menu_music_fade_out']
def settings():
 r={}
 for p in props:
  v=cdo.get_editor_property(p);r[p]=v.get_path_name() if isinstance(v,u.Object) else str(v)
 return r
music=settings();result=u.GlistLocomotionBuilder.tune_inmate_gait('/Game/Prison/Characters/InmateV3/Locomotion/BS_Inmate_Directional2D',160.,350.,1.5,1.25);assert result.startswith('SUCCESS'),result
move.modify();cdo.modify();move.set_editor_property('walk_speed',160.);move.set_editor_property('sprint_speed',350.);move.set_editor_property('max_walk_speed',160.);assert A.save_loaded_asset(bp)
assert settings()==music
for p in unchanged:assert hashlib.sha256(p.read_bytes()).hexdigest()==hashes[str(p.relative_to(R))],str(p)
report=dict(backup=str(backup),walk_speed=160,sprint_speed=350,walk_playback=1.5,run_playback=1.25,unchanged_sha256=hashes,owner_music=music)
(R/'Saved/LocomotionRepair/tempo.json').write_text(json.dumps(report,indent=2));u.log('GAIT_TEMPO_UPDATED '+result+' maps_jumps_and_music_preserved=true')
