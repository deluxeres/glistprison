"""Read-only rendered comparison after masking the four exterior window fills."""
import unreal as u,time
from pathlib import Path
D=Path('D:/glistprison/Saved/WindowFillRepair')
shots=[('Facade',(-1700,-4200,650),(-8,90,0)),('FoodInterior',(-550,-2020,175),(-3,110,0)),('LoungeInterior',(-2900,-2000,175),(-3,60,0))]
u.EditorLevelLibrary.editor_set_game_view(True);u.get_editor_subsystem(u.LevelEditorSubsystem).editor_set_viewport_realtime(True)
s=dict(i=0,start=time.monotonic(),requested=False,reapplied=False)
def cam():
 _,p,r=shots[s['i']];u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(*p),u.Rotator(pitch=r[0],yaw=r[1],roll=r[2]))
def tick(dt):
 u.get_editor_subsystem(u.LevelEditorSubsystem).editor_invalidate_viewports();t=time.monotonic()-s['start']
 if not s['reapplied'] and t>2:cam();s['reapplied']=True
 if not s['requested'] and t>(25 if s['i']==0 else 8):
  s['path']=D/('Verified_'+shots[s['i']][0]+'.png');s['stamp']=time.time();s['requested']=True;u.AutomationLibrary.take_high_res_screenshot(1600,1000,str(s['path']),delay=0.)
 if s['requested'] and s['path'].exists() and s['path'].stat().st_mtime>s['stamp']:
  s['i']+=1
  if s['i']==len(shots):u.unregister_slate_post_tick_callback(handle);u.log('WINDOW_FILL_VERIFIED_RENDER_DONE');return
  s.update(start=time.monotonic(),requested=False,reapplied=False);cam()
cam();handle=u.register_slate_post_tick_callback(tick)
