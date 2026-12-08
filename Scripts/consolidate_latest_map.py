"""One-off, owner-requested consolidation. Requires an external verified map backup."""
import json
import hashlib
import zipfile
from pathlib import Path
import unreal as u

assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'Saved/single_project_backup.json').read_text(encoding='utf-8-sig'))
archive=Path(manifest['archive'])
assert archive.is_file() and root not in archive.parents
with zipfile.ZipFile(archive) as backup:
    assert backup.testzip() is None
    for name in ['Content/Maps/PrisonLayout.umap','Content/Maps/PrisonLayout_WallPreview_Worn.umap']:
        expected=manifest['files'][name].lower()
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected,'Map changed after backup: '+name
        assert hashlib.sha256(backup.read(Path(name).name)).hexdigest()==expected,'Backup mismatch: '+name

editor=u.get_editor_subsystem(u.EditorActorSubsystem)
def signature():
    entries=[]
    for a in editor.get_all_level_actors():
        # Actor names of world infrastructure can change with the world package name.
        if isinstance(a,(u.WorldSettings,u.LevelScriptActor)):
            continue
        p=a.get_actor_location(); r=a.get_actor_rotation(); s=a.get_actor_scale3d()
        meshes=sorted(c.get_editor_property('static_mesh').get_path_name() for c in a.get_components_by_class(u.StaticMeshComponent) if c.get_editor_property('static_mesh'))
        entries.append((a.get_actor_label(),a.get_class().get_path_name(),tuple(round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]),meshes))
    return sorted(entries,key=str)

source='/Game/Maps/PrisonLayout_WallPreview_Worn'
destination='/Game/Maps/PrisonLayout'
world=u.EditorLoadingAndSavingUtils.load_map(source)
assert world
before=signature()
mode=world.get_world_settings().get_editor_property('default_game_mode')
assert mode and mode.get_name()=='BP_GlistGameMode_C'
cdo=u.get_default_object(mode)
assert cdo.get_editor_property('default_pawn_class').get_name()=='BP_Inmate_Advanced_C'
assert cdo.get_editor_property('hud_class').get_name()=='GlistControlsHUD'
assert u.EditorLoadingAndSavingUtils.save_map(world,destination),'Failed to save canonical map'
world=u.EditorLoadingAndSavingUtils.load_map(destination)
assert world and world.get_name()=='PrisonLayout'
after=signature()
assert before==after,'Actor transforms, labels or mesh references changed'
assert world.get_world_settings().get_editor_property('default_game_mode')==mode
report={'source':source,'canonical_map':destination,'actors_preserved':len(after),'scene_signature_equal':True,'pawn':'BP_Inmate_Advanced_C','hud':'GlistControlsHUD','backup':str(archive)}
(root/'Saved/single_project_map_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_SINGLE_PROJECT_SUCCESS '+json.dumps(report,ensure_ascii=False))
