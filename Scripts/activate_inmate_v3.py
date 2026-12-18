"""Build a separate animation set and update only the owner's existing character animation class."""
import unreal as u,json,shutil,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[1];A=u.EditorAssetLibrary
(R/'Saved/LocomotionRepair').mkdir(parents=True,exist_ok=True)
assert not A.does_asset_exist('/Game/Prison/Characters/InmateV3/Locomotion/ABP_Inmate_Advanced'),'V3 locomotion already installed'
backup_record=R/'Saved/LocomotionRepair/backup_path.txt'
if not backup_record.exists():
 backup_dir=R/'Saved/Backups'/('LocomotionV3_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup_dir.mkdir(parents=True)
 for p in ['Content/Maps/PrisonLayout.umap','Content/Maps/PrisonExterior.umap','Content/Prison/Characters/InmateV2/Generated/BP_Inmate_Advanced.uasset','Content/Prison/Characters/InmateV2/Generated/ABP_Inmate_Advanced.uasset']:shutil.copy2(R/p,backup_dir/Path(p).name)
 backup_record.write_text(str(backup_dir))
mesh=u.load_asset('/Game/Prison/Characters/InmateV2/Source/Inmate_AllMotions/SkeletalMeshes/Inmate_AllMotions');assert mesh
clips={}
for p in A.list_assets('/Game/Prison/Characters/InmateV3/Source'):
 o=u.load_asset(p)
 if isinstance(o,u.AnimSequence):clips[o.get_name().removeprefix('Inmate_SelectedMotions')]=o
result=u.GlistLocomotionBuilder.build_inmate_locomotion(mesh,clips,'/Game/Prison/Characters/InmateV3/Locomotion',False);u.log('V3_BUILD '+result);assert result.startswith('SUCCESS'),result
bp=u.load_asset('/Game/Prison/Characters/InmateV2/Generated/BP_Inmate_Advanced');cdo=u.get_default_object(bp.generated_class());body=cdo.get_editor_property('mesh')
props=['pause_menu_music','pause_menu_music_volume','pause_menu_music_fade_in','pause_menu_music_fade_out','dora_mesh','dora_locomotion_asset']
def settings():
 r={}
 for p in props:
  v=cdo.get_editor_property(p);r[p]=v.get_path_name() if isinstance(v,u.Object) else str(v)
 return r
before=settings();transform=body.get_relative_transform().export_text();materials=[m.get_path_name() for m in body.get_materials()];oldclass=body.get_editor_property('anim_class').get_path_name()
newclass=u.load_class(None,'/Game/Prison/Characters/InmateV3/Locomotion/ABP_Inmate_Advanced.ABP_Inmate_Advanced_C');assert newclass
cdo.modify();body.modify();body.set_editor_property('anim_class',newclass)
assert settings()==before;assert body.get_relative_transform().export_text()==transform;assert [m.get_path_name() for m in body.get_materials()]==materials
assert A.save_loaded_asset(bp)
backup=Path((R/'Saved/LocomotionRepair/backup_path.txt').read_text().strip())
for name in ['PrisonLayout','PrisonExterior']:assert (R/('Content/Maps/'+name+'.umap')).read_bytes()==(backup/(name+'.umap')).read_bytes()
(R/'Saved/LocomotionRepair/installed.json').write_text(json.dumps(dict(old_anim_class=oldclass,new_anim_class=newclass.get_path_name(),preserved_settings=before,backup=str(backup)),indent=2));u.log('V3_ACTIVATED maps_unchanged=true owner_music_and_character_preserved=true')
