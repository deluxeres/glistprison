"""Validate already assigned window materials and save the current scene."""
import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
rows=[]
for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
    for c in a.get_components_by_class(u.StaticMeshComponent):
        mats=[c.get_material(i).get_path_name() if c.get_material(i) else '' for i in range(c.get_num_materials())]
        if any('M_GuardObservation' in s for s in mats):rows.append(dict(actor=a.get_actor_label(),materials=mats))
assert any('Glass' in str(r['materials']) for r in rows)
assert any('Frame' in str(r['materials']) for r in rows)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'Saved/guard_window_materials_report.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
u.EditorLevelLibrary.editor_set_game_view(True)
u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(1200,-2425,175),u.Rotator(pitch=0,yaw=0,roll=0))
u.AutomationLibrary.take_high_res_screenshot(1440,1000,str(root/'Saved/review_guard_window.png'),delay=5)
u.log('GLIST_GUARD_WINDOW_SAVED')
