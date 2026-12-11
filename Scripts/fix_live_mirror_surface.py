import unreal as u,json,shutil,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1]
backup=root/'Saved/Backups'/('mirror_surface_fit_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
for path in ['Content/Maps/PrisonLayout.umap','Content/Prison/Materials/M_LiveMirror_Surface.uasset']:
    shutil.copy2(root/path,backup/Path(path).name)
mat=u.load_asset('/Game/Prison/Materials/M_LiveMirror_Surface');assert mat
mat.set_editor_property('two_sided',True)
u.MaterialEditingLibrary.recompile_material(mat);assert u.EditorAssetLibrary.save_loaded_asset(mat)
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
sources={a.get_name():a for a in ed.get_all_level_actors()}
report=json.loads((root/'Saved/live_mirrors_install_report.json').read_text(encoding='utf-8'))
for row in report['mirrors']:
    old=sources[row['frame']];a=sources[row['name']];p=old.get_actor_location();s=old.get_actor_scale3d()
    a.modify();a.set_actor_location(u.Vector(p.x,p.y+7.77*s.y+.12,p.z+8.7377*s.z),False,False)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('GLIST_MIRROR_SURFACE_FIT_READY')
