"""Soft, shadowed bounce fill restricted to the upper cell-hall side bands."""
import unreal as u,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def apply():
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.'),world.get_path_name()
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    existing={a.get_actor_label():a for a in editor.get_all_level_actors() if isinstance(a,u.RectLight)}
    clean=not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    with u.ScopedEditorTransaction('Fill dark upper corridor niches'):
        for side,x in [('Left',850),('Right',1250)]:
            for i,y in enumerate([-2200,-1700,-1200,-700]):
                label='Upper Niche Soft Fill %s %02d'%(side,i+1)
                a=existing.get(label)
                if a is None:a=editor.spawn_actor_from_class(u.RectLight,u.Vector(x,y,345))
                a.modify();a.set_actor_label(label);a.set_folder_path('Lighting/Upper Niche Bounce Fill')
                a.set_actor_location(u.Vector(x,y,345),False,False)
                a.set_actor_rotation(u.Rotator(pitch=25,yaw=180 if side=='Left' else 0,roll=0),False)
                c=a.light_component;c.modify();c.set_mobility(u.ComponentMobility.MOVABLE)
                c.set_editor_property('intensity_units',u.LightUnits.LUMENS)
                c.set_intensity(180);c.set_attenuation_radius(280)
                c.set_source_width(240);c.set_source_height(65)
                c.set_use_temperature(True);c.set_temperature(4500)
                c.set_cast_shadows(True);c.set_indirect_lighting_intensity(.8)
                c.set_volumetric_scattering_intensity(.05)
    if clean:assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
    report={'upper_niche_rect_lights':8,'lumens_each':180,'height_cm':345,'range_cm':280,'source_size_cm':[240,65],'cast_shadows':True,'floor_outside_direct_light_radius':True,'saved':clean}
    (ROOT/'SourceAssets/niche_fill_report.json').write_text(json.dumps(report,indent=2))
    u.log('GLIST_NICHE_FILL_READY '+json.dumps(report))

if __name__=='__main__':
    if '-run=pythonscript' in u.SystemLibrary.get_command_line().lower():
        assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
    apply()
