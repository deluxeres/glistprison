"""Apply wall area lights to the current map without rebuilding its geometry."""
import unreal as u,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def apply_rect_lights():
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.'),world.get_path_name()
    actors=editor.get_all_level_actors()
    old=[a for a in actors if isinstance(a,u.PointLight) and a.get_actor_label()=='Wall Warm Point']
    strips=sorted([a for a in actors if isinstance(a,u.StaticMeshActor) and a.get_actor_label().startswith('Wall Fixture Glowing Strip [')],key=lambda a:(a.get_actor_location().x,a.get_actor_location().y))
    assert len(strips)==6,('Expected six existing wall fixtures',len(strips))
    existing={a.get_actor_label():a for a in actors if isinstance(a,u.RectLight)}
    clean=not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    with u.ScopedEditorTransaction('Use Rect Lights for wall fixtures'):
        for i,strip in enumerate(strips):
            p=strip.get_actor_location();inward=1 if p.x<1050 else -1
            label='Wall Area Light %02d'%(i+1)
            rect=existing.get(label)
            if rect is None:rect=editor.spawn_actor_from_class(u.RectLight,u.Vector(p.x+inward*21,p.y,p.z))
            rect.modify();rect.set_actor_label(label);rect.set_folder_path('Lighting/Wall Area Lights')
            rect.set_actor_location(u.Vector(p.x+inward*21,p.y,p.z),False,False)
            rect.set_actor_rotation(u.Rotator(pitch=-15,yaw=0 if inward>0 else 180,roll=0),False)
            c=rect.light_component;c.modify();c.set_mobility(u.ComponentMobility.MOVABLE)
            c.set_editor_property('intensity_units',u.LightUnits.LUMENS)
            c.set_intensity(450);c.set_attenuation_radius(650)
            c.set_source_width(69);c.set_source_height(8)
            c.set_use_temperature(True);c.set_temperature(4500)
            c.set_cast_shadows(True);c.set_indirect_lighting_intensity(1.2)
            c.set_volumetric_scattering_intensity(.2)
        for point in old:editor.destroy_actor(point)
    if clean:
        assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
    report={'rect_lights':6,'replaced_point_lights':len(old),'source_size_cm':[69,8],'temperature_kelvin':4500,'intensity_lumens':450,'shadowing':True,'saved':clean}
    (ROOT/'SourceAssets/render_setup_report.json').write_text(json.dumps(report,indent=2))
    u.log('GLIST_RECT_LIGHTS_READY '+json.dumps(report))

if __name__=='__main__':
    # Commandlet only: load from disk. Interactive invocation preserves the open map.
    if '-run=pythonscript' in u.SystemLibrary.get_command_line().lower():
        assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
    apply_rect_lights()
