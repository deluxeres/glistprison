"""Balance lounge illumination around the actual ceiling, wall and window fixtures."""
import datetime,json,shutil
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
E=u.get_editor_subsystem(u.EditorActorSubsystem);W=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert W.get_editor_world().get_path_name().startswith('/Game/Maps/PrisonLayout.'),'Open PrisonLayout first.'
assert not W.get_game_world(),'Stop Play first.'
preview=globals().get('LIGHTING_PREVIEW_ONLY',False)
actors=E.get_all_level_actors();by_label={a.get_actor_label():a for a in actors}
def inside(a):
 p=a.get_actor_location();return -2920<p.x<-1480 and -2220<p.y<320
fixtures=[a for a in actors if inside(a) and a.get_actor_label().startswith('Ceiling Lamp [')]
lanterns=[a for a in actors if inside(a) and any(c.static_mesh and 'Rustic_Bulkhead_Lantern' in c.static_mesh.get_name() for c in a.get_components_by_class(u.StaticMeshComponent))]
assert len(fixtures)==2,('Expected two ceiling fixtures',len(fixtures))
assert len(lanterns)==2,('Expected two lounge wall lanterns',len(lanterns))
backup=root/'Saved/Backups'/('lounge_lighting_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
prior=[]
for a in actors:
 if inside(a):
  for c in a.get_components_by_class(u.LightComponent):prior.append({'actor':a.get_actor_label(),'position':str(a.get_actor_location()),'intensity':c.intensity,'visible':c.is_visible()})
(backup/'light_settings.json').write_text(json.dumps(prior,indent=2))
# Local diffuser material: retain visible tubes without huge emissive ceiling bounce.
M=u.MaterialEditingLibrary;A=u.EditorAssetLibrary
path='/Game/Prison/Materials/M_Lounge_CeilingDiffuser'
mat=u.load_asset(path) if A.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset('M_Lounge_CeilingDiffuser','/Game/Prison/Materials',u.Material,u.MaterialFactoryNew())
M.delete_all_material_expressions(mat)
def constant(color):
 n=M.create_material_expression(mat,u.MaterialExpressionConstant3Vector);n.set_editor_property('constant',color);return n
M.connect_material_property(constant(u.LinearColor(.65,.63,.58,1)),'',u.MaterialProperty.MP_BASE_COLOR)
M.connect_material_property(constant(u.LinearColor(3.0,2.85,2.55,1)),'',u.MaterialProperty.MP_EMISSIVE_COLOR)
M.recompile_material(mat)
if not preview:assert A.save_loaded_asset(mat)
def rect(label,p,r,width,height,lumens,temperature,radius):
 a=by_label.get(label)
 if a is None:a=E.spawn_actor_from_class(u.RectLight,p,r)
 assert isinstance(a,u.RectLight),label
 a.modify();a.set_actor_label(label);a.set_folder_path('Prison/Lounge/Lighting')
 a.set_actor_location(p,False,True);a.set_actor_rotation(r,False)
 c=a.rect_light_component;c.set_mobility(u.ComponentMobility.MOVABLE)
 c.set_editor_property('intensity_units',u.LightUnits.LUMENS)
 c.set_intensity(lumens);c.set_attenuation_radius(radius)
 c.set_editor_property('source_width',width);c.set_editor_property('source_height',height)
 c.set_editor_property('use_temperature',True);c.set_temperature(temperature)
 c.set_editor_property('cast_shadows',True);c.set_editor_property('indirect_lighting_intensity',1.0)
 c.set_visibility(True);a.set_actor_hidden_in_game(False)
 return a
with u.ScopedEditorTransaction('Realistic lounge lighting'):
 # Retain disabled originals for easy rollback, including copied unanchored fill lights.
 for a in actors:
  if inside(a) and (a.get_actor_label()=='Warm Ceiling Light' or a.get_actor_label().startswith('Lounge | Lantern warm light | ')):
   for c in a.get_components_by_class(u.LightComponent):c.modify();c.set_visibility(False)
 fixtures.sort(key=lambda a:a.get_actor_location().y)
 for i,f in enumerate(fixtures,1):
  p,e=f.get_actor_bounds(False)
  for c in f.get_components_by_class(u.StaticMeshComponent):c.modify();c.set_material(0,mat)
  # Local X is the emission direction; local Y runs along the existing tube.
  rect(f'Lounge | Ceiling soft area {i:02d}',u.Vector(p.x,p.y,p.z-e.z-2),u.Rotator(pitch=-90),max(e.y*2-8,20),max(e.x*2-4,10),1100,4000,1250)
 for i,x in enumerate((-2450.,-1830.),1):
  rect(f'Lounge | Window daylight {i:02d}',u.Vector(x,-2178,280),u.Rotator(yaw=90),155,170,110,5400,650)
 for lamp in lanterns:
  p,e=lamp.get_actor_bounds(False)
  sides=[(abs(p.x+2900),u.Vector(1,0,0),e.x),(abs(p.x+1500),u.Vector(-1,0,0),e.x),(abs(p.y+2200),u.Vector(0,1,0),e.y),(abs(p.y-300),u.Vector(0,-1,0),e.y)]
  _,n,d=min(sides,key=lambda item:item[0]);position=p+n*(d+30)
  label='Lounge | Balanced wall lantern | '+lamp.get_name()
  light=by_label.get(label)
  if light is None:light=E.spawn_actor_from_class(u.PointLight,position)
  light.modify();light.set_actor_label(label);light.set_folder_path('Prison/Lounge/Lighting');light.set_actor_location(position,False,True)
  c=light.point_light_component;c.set_mobility(u.ComponentMobility.MOVABLE)
  c.set_editor_property('intensity_units',u.LightUnits.LUMENS);c.set_editor_property('use_inverse_squared_falloff',True)
  c.set_intensity(90);c.set_attenuation_radius(440)
  c.set_editor_property('use_temperature',True);c.set_temperature(3100)
  c.set_editor_property('source_radius',8);c.set_editor_property('soft_source_radius',10)
  c.set_editor_property('cast_shadows',True);c.set_editor_property('indirect_lighting_intensity',1.0)
  c.set_visibility(True);light.set_actor_hidden_in_game(False)
  light.attach_to_actor(lamp,'',u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,False)
if not preview:assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
u.log('LOUNGE_REALISTIC_LIGHTING_READY: 2 ceiling area lights, 2 daylight windows, 2 balanced wall lanterns; original fills disabled.')
