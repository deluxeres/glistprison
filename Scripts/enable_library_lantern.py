"""Enable a warm local light for the bulkhead lamp above LIBRARY."""
import datetime,shutil
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith('/Game/Maps/PrisonLayout.'),'Open PrisonLayout first.'
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(),'Stop Play first.'
actors=ed.get_all_level_actors()
lamps=[a for a in actors if 'Rustic_Bulkhead_Lantern' in a.get_actor_label() and -1600<a.get_actor_location().x<-1300 and -400<a.get_actor_location().y<250]
assert len(lamps)==1,'Expected the library wall lantern; found '+str(len(lamps))
lamp=lamps[0]
center,extent=lamp.get_actor_bounds(False)
if extent.length()<1: center=lamp.get_actor_location()
label='Library | Wall lantern warm light'
existing=[a for a in actors if a.get_actor_label()==label]
assert len(existing)<=1
position=u.Vector(center.x+max(extent.x,0)+18,center.y,center.z)
backup=root/'Saved/Backups'/('library_lamp_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
with u.ScopedEditorTransaction('Enable library wall lantern'):
    actor=existing[0] if existing else ed.spawn_actor_from_class(u.PointLight,position)
    actor.modify();actor.set_actor_label(label);actor.set_folder_path('Prison/Library/Lighting')
    actor.set_actor_location(position,False,True)
    component=actor.point_light_component
    component.set_mobility(u.ComponentMobility.MOVABLE)
    component.set_editor_property('intensity_units',u.LightUnits.LUMENS)
    component.set_editor_property('use_inverse_squared_falloff',True)
    component.set_intensity(220.0)
    component.set_attenuation_radius(360.0)
    component.set_editor_property('use_temperature',True)
    component.set_temperature(2700.0)
    component.set_editor_property('source_radius',5.0)
    component.set_editor_property('soft_source_radius',7.0)
    component.set_editor_property('cast_shadows',False)
    component.set_editor_property('indirect_lighting_intensity',.65)
    component.set_visibility(True)
    actor.set_actor_hidden_in_game(False)
if not globals().get('LIBRARY_PREVIEW_ONLY',False):
    # Persist the newly imported lamp together with its light in the open editor.
    for comp in lamp.get_components_by_class(u.StaticMeshComponent):
        if comp.static_mesh:
            u.EditorAssetLibrary.save_loaded_asset(comp.static_mesh)
            for i in range(comp.get_num_materials()):
                material=comp.get_material(i)
                if material:u.EditorAssetLibrary.save_loaded_asset(material)
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('LIBRARY_LANTERN_READY: 220 lm, 2700 K; light location '+str(position))
