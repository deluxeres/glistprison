"""Render current saved facade and floor junctions; does not save or alter scene actors."""
import unreal as u,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'Saved/EnvelopeResearch';run=time.strftime('%Y%m%d_%H%M%S')
shots=[('SouthFacade',(-1900,-4800,1100),(-20,81,0)),('EastFacade',(4200,-1000,700),(-13,180,0)),('Bathroom',(4200,1600,850),(-17,-157,0)),('Interior',(1050,-1900,170),(0,90,0))]
if '-glistroofreview' in u.SystemLibrary.get_command_line().lower():
 DEST=ROOT/'Saved/RoofAlignment'
 shots=[('RoofCorner',(3100,1850,1150),(-33,-136,0)),('RoofOverview',(-6000,-6500,3300),(-20,47,0)),('Interior',(1050,-1900,170),(0,90,0))]
if '-glistpanelreview' in u.SystemLibrary.get_command_line().lower():
 DEST=ROOT/'Saved/ExteriorPanelFinish'
 shots=[('PaneledRoof',(3100,1850,1150),(-33,-136,0)),('PaneledFacade',(2900,-500,420),(-6,180,0)),('Interior',(1050,-1900,170),(0,90,0))]
if '-glistbitumenreview' in u.SystemLibrary.get_command_line().lower():
 DEST=ROOT/'Saved/ConcreteBitumenFinish'
 shots=[('BitumenRoof',(3100,1850,1150),(-33,-136,0)),('ConcreteFacade',(2900,-500,420),(-6,180,0)),('Interior',(1050,-1900,170),(0,90,0))]
if '-glisttouchupreview' in u.SystemLibrary.get_command_line().lower():
 DEST=ROOT/'Saved/ExteriorFaceTouchups'
 shots=[('GuardEntrance',(-900,-2780,350),(0,8,0)),('WestEntrance',(-4400,500,330),(0,0,0)),('FrontParapet',(-1700,-3900,800),(-12,90,0))]
state={'i':0,'started':time.monotonic(),'captured':False}
u.EditorLevelLibrary.editor_set_game_view(True)
u.get_editor_subsystem(u.LevelEditorSubsystem).editor_set_viewport_realtime(True)
def view():
 name,p,r=shots[state['i']];u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(*p),u.Rotator(pitch=r[0],yaw=r[1],roll=r[2]));state.update(started=time.monotonic(),captured=False,reapplied=False)
 u.log('ENVELOPE_REVIEW '+name)
def tick(dt):
 u.get_editor_subsystem(u.LevelEditorSubsystem).editor_invalidate_viewports()
 if not state['reapplied'] and time.monotonic()-state['started']>2:
  _,p,r=shots[state['i']];u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(*p),u.Rotator(pitch=r[0],yaw=r[1],roll=r[2]));state['reapplied']=True
 if not state['captured'] and time.monotonic()-state['started']>(25 if state['i']==0 else 8):
  state['path']=DEST/('Envelope_'+run+'_'+shots[state['i']][0]+'.png');state['requested']=time.time()
  u.AutomationLibrary.take_high_res_screenshot(1600,1000,str(state['path']),delay=0.);state['captured']=True
 if state['captured'] and state['path'].exists() and state['path'].stat().st_mtime>state['requested']:
  state['i']+=1
  if state['i']==len(shots):u.unregister_slate_post_tick_callback(handle);u.log('ENVELOPE_REVIEW_DONE');return
  view()
view();handle=u.register_slate_post_tick_callback(tick)
