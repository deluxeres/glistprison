import unreal as u,json,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
source=json.loads((root/'SourceAssets/layout.json').read_text())
editor=u.get_editor_subsystem(u.EditorActorSubsystem)
clean=not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
fixed=0
with u.ScopedEditorTransaction('Correct imported spotlight and spawn rotations'):
    for actor in editor.get_all_level_actors():
        if isinstance(actor,u.SpotLight):
            p=actor.get_actor_location()
            light=min((l for l in source['lights'] if l['type']=='Spot'),key=lambda l:sum((v-w)**2 for v,w in zip(l['position'],[p.x,p.y,p.z])))
            d=light['direction']
            actor.modify()
            actor.set_actor_rotation(u.Rotator(pitch=math.degrees(math.atan2(d[2],math.hypot(d[0],d[1]))),yaw=math.degrees(math.atan2(d[1],d[0])),roll=0),False)
            fixed+=1
        elif isinstance(actor,u.DirectionalLight):
            actor.modify();actor.set_actor_rotation(u.Rotator(pitch=-35,yaw=-30,roll=0),False)
        elif isinstance(actor,u.PlayerStart):
            actor.modify();actor.set_actor_rotation(u.Rotator(pitch=0,yaw=180,roll=0),False)
if clean:u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'SourceAssets/rotation_report.json').write_text(json.dumps({'spotlights_fixed':fixed,'spawn_yaw':180,'saved':clean},indent=2))
u.log('GLIST_LIGHT_ROTATION_FIXED')
