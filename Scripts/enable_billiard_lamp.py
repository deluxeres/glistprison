"""Soft, modest downward illumination from the pendant above the billiard table."""
import datetime,shutil,math
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
E=u.get_editor_subsystem(u.EditorActorSubsystem);W=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.'),'Open PrisonLayout first.'
assert not W.get_game_world(),'Stop Play first.'
actors=E.get_all_level_actors()
def meshes(a):return [c.static_mesh for c in a.get_components_by_class(u.StaticMeshComponent) if c.static_mesh]
tables=[a for a in actors if -2920<a.get_actor_location().x<-1480 and -2220<a.get_actor_location().y<320 and any('Vintage_Billiards_Table' in m.get_name() for m in meshes(a))]
assert len(tables)==1,'Expected one lounge billiard table; found '+str(len(tables))
table=tables[0];table_center,table_extent=table.get_actor_bounds(False)
candidates=[]
for a in actors:
    if a==table or not meshes(a):continue
    p,e=a.get_actor_bounds(False)
    distance=math.hypot(p.x-table_center.x,p.y-table_center.y)
    if distance<250 and p.z>240 and e.z>20 and max(e.x,e.y)<130:
        text=(a.get_actor_label()+' '+' '.join(m.get_name() for m in meshes(a))).lower()
        if a.get_actor_label().startswith(('Bare Wall','Window','Ceiling ','Beam ')) or 'bulkhead' in text:continue
        candidates.append((distance,a))
assert candidates,'No hanging fixture found over the billiard table. Keep the newly placed lamp in this room.'
candidates.sort(key=lambda item:item[0]);lamp=candidates[0][1]
assert len(candidates)==1 or candidates[1][0]-candidates[0][0]>40,'More than one overhead fixture: cannot choose safely.'
p,e=lamp.get_actor_bounds(False)
position=u.Vector(p.x,p.y,p.z-e.z-3.0)
assert position.z>table_center.z+table_extent.z+80,'Lamp is too low above the table.'
# Aim at the playing surface, allowing a slightly offset pendant.
aim=u.Vector(table_center.x,table_center.y,table_center.z+table_extent.z-3)
rotation=u.MathLibrary.find_look_at_rotation(position,aim)
backup=root/'Saved/Backups'/('billiard_lamp_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
label='Lounge | Billiard pendant soft light'
existing=[a for a in actors if a.get_actor_label()==label]
assert len(existing)<=1
with u.ScopedEditorTransaction('Soft light onto billiard table'):
    light=existing[0] if existing else E.spawn_actor_from_class(u.SpotLight,position,rotation)
    assert isinstance(light,u.SpotLight)
    light.modify();light.set_actor_label(label);light.set_folder_path('Prison/Lounge/Lighting')
    light.set_actor_location(position,False,True);light.set_actor_rotation(rotation,False)
    c=light.spot_light_component;c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units',u.LightUnits.LUMENS)
    c.set_editor_property('use_inverse_squared_falloff',True)
    c.set_intensity(220.0)
    c.set_attenuation_radius(min(650.0,max(350.0,position.z-aim.z+170)))
    c.set_inner_cone_angle(30.0);c.set_outer_cone_angle(52.0)
    c.set_editor_property('source_radius',8.0);c.set_editor_property('soft_source_radius',12.0)
    c.set_editor_property('use_temperature',True);c.set_temperature(3600.0)
    c.set_editor_property('cast_shadows',True);c.set_editor_property('indirect_lighting_intensity',.65)
    c.set_visibility(True);light.set_actor_hidden_in_game(False)
    assert light.attach_to_actor(lamp,'',u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,False)
if not globals().get('BILLIARD_PREVIEW_ONLY',False):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('BILLIARD_LAMP_READY: 220 lm, 3600 K, soft downward cone onto playing surface; lamp='+lamp.get_actor_label())
