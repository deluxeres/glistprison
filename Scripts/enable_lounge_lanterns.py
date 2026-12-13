"""Give the two lounge bulkhead lanterns the library's warm light profile."""
import datetime,shutil
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
E=u.get_editor_subsystem(u.EditorActorSubsystem)
W=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.'),'Open PrisonLayout first.'
assert not W.get_game_world(),'Stop Play first.'
actors=E.get_all_level_actors()
lamps=[]
for actor in actors:
    p=actor.get_actor_location()
    if not (-2920<p.x<-1480 and -2220<p.y<320):continue
    meshes=[c.static_mesh for c in actor.get_components_by_class(u.StaticMeshComponent) if c.static_mesh]
    if 'Rustic_Bulkhead_Lantern' in actor.get_actor_label() or any('Rustic_Bulkhead_Lantern' in mesh.get_name() for mesh in meshes):lamps.append(actor)
assert len(lamps)==2,'Expected two lounge lanterns, found '+str(len(lamps))+'. Check their placement in the lounge.'
lamps.sort(key=lambda actor:(actor.get_actor_location().x,actor.get_actor_location().y))
existing={a.get_actor_label():a for a in actors}
backup=root/'Saved/Backups'/('lounge_lights_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
positions=[]
with u.ScopedEditorTransaction('Warm light for both lounge lanterns'):
    for lamp in lamps:
        center,extent=lamp.get_actor_bounds(False)
        if extent.length()<1:center=lamp.get_actor_location()
        sides=[(abs(center.x+2900),u.Vector(1,0,0),extent.x),(abs(center.x+1500),u.Vector(-1,0,0),extent.x),(abs(center.y+2200),u.Vector(0,1,0),extent.y),(abs(center.y-300),u.Vector(0,-1,0),extent.y)]
        _,normal,depth=min(sides,key=lambda item:item[0])
        position=center+normal*(depth+18)
        label='Lounge | Lantern warm light | '+lamp.get_name()
        light=existing.get(label)
        if light is None:light=E.spawn_actor_from_class(u.PointLight,position)
        assert light
        light.modify();light.set_actor_label(label);light.set_folder_path('Prison/Lounge/Lighting')
        light.set_actor_location(position,False,True)
        component=light.point_light_component
        component.set_mobility(u.ComponentMobility.MOVABLE)
        component.set_editor_property('intensity_units',u.LightUnits.LUMENS)
        component.set_editor_property('use_inverse_squared_falloff',True)
        component.set_intensity(220.0)
        component.set_attenuation_radius(360.0)
        component.set_editor_property('use_temperature',True)
        component.set_temperature(2700.0)
        component.set_editor_property('source_radius',5.0)
        component.set_editor_property('soft_source_radius',7.0)
        component.set_editor_property('cast_shadows',True)
        component.set_editor_property('indirect_lighting_intensity',.65)
        component.set_visibility(True)
        light.set_actor_hidden_in_game(False)
        assert light.attach_to_actor(lamp,'',u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,False)
        positions.append(str(position))
if not globals().get('LOUNGE_LIGHTS_PREVIEW_ONLY',False):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('LOUNGE_LANTERNS_READY: two warm lights, 2700 K / 220 lm, attached to fixtures. '+str(positions))
