"""Render the restored cell slider in both end positions, without saving changes."""
import unreal as u,time
from pathlib import Path
DEST=Path('D:/glistprison/Saved/CellGateRepair');E=u.get_editor_subsystem(u.EditorActorSubsystem)
leaves=[a for a in E.get_all_level_actors() if 'CellRelease.Moving' in [str(t) for t in a.tags]]
assert len(leaves)==6
closed={a:a.get_actor_location() for a in leaves}
state=dict(stage=0,start=time.monotonic(),requested=False,reapplied=False)
u.EditorLevelLibrary.editor_set_game_view(True);u.get_editor_subsystem(u.LevelEditorSubsystem).editor_set_viewport_realtime(True)
def camera():u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(1030,-1252,170),u.Rotator(pitch=-4,yaw=180,roll=0))
def tick(dt):
 u.get_editor_subsystem(u.LevelEditorSubsystem).editor_invalidate_viewports()
 elapsed=time.monotonic()-state['start']
 if not state['reapplied'] and elapsed>2:camera();state['reapplied']=True
 if not state['requested'] and elapsed>(25 if state['stage']==0 else 8):
  state['path']=DEST/('CellSlider_'+('Closed' if state['stage']==0 else 'Open')+'.png');state['stamp']=time.time();state['requested']=True
  u.AutomationLibrary.take_high_res_screenshot(1600,1000,str(state['path']),delay=0.)
 if state['requested'] and state['path'].exists() and state['path'].stat().st_mtime>state['stamp']:
  if state['stage']==1:
   for a,p in closed.items():a.set_actor_location(p,False,True)
   u.unregister_slate_post_tick_callback(handle);u.log('CELL_SLIDER_RENDER_DONE');return
  for a,p in closed.items():a.set_actor_location(p+u.Vector(0,-128,0),False,True)
  state.update(stage=1,start=time.monotonic(),requested=False,reapplied=False)
camera();handle=u.register_slate_post_tick_callback(tick)
