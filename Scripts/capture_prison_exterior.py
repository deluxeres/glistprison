"""Capture the real Unreal renderer at several exterior viewpoints without editing the map."""
import unreal as u,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
run_id=time.strftime('%Y%m%d_%H%M%S')
shots=[('Overview',(-14500,-16500,11000),(-26,48,0)),('ServiceRoad',(-346,-6300,170),(-1,-90,0)),('WindowForest',(2800,0,180),(0,0,0)),('ForestDetail',(8500,-8500,220),(-2,25,0)),('Perimeter',(-346,-293,23000),(-90,90,0))]
state={'index':0,'elapsed':0.,'started':time.monotonic(),'captured':False}
u.EditorLevelLibrary.editor_set_game_view(True)
def set_view():
 name,p,r=shots[state['index']];u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(*p),u.Rotator(pitch=r[0],yaw=r[1],roll=r[2]));state['elapsed']=0;state['started']=time.monotonic();state['captured']=False;u.log('EXTERIOR_VIEW '+name)
def tick(dt):
 state['elapsed']=time.monotonic()-state['started']
 if not state['captured'] and state['elapsed']>(20 if state['index']==0 else 6):
  filename=str(ROOT/'Saved/ExteriorResearch'/('Exterior_'+run_id+'_'+shots[state['index']][0]+'.png'))
  state['capture_path']=Path(filename)
  state['requested']=time.time()
  u.AutomationLibrary.take_high_res_screenshot(1600,1000,filename,delay=0.)
  state['captured']=True
 if state['captured'] and state['capture_path'].exists() and state['capture_path'].stat().st_mtime>state['requested']:
  state['index']+=1
  if state['index']==len(shots):u.unregister_slate_post_tick_callback(handle);u.log('EXTERIOR_SCREENSHOTS_DONE');return
  set_view()
set_view();handle=u.register_slate_post_tick_callback(tick)
