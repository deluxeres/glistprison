"""Read-only map validation for a cloned checkout; no viewport or map rewrite."""
import unreal as u,json,re,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
assert world,'PrisonLayout did not load'
source=json.loads((root/'SourceAssets/layout.json').read_text(encoding='utf-8-sig'))
expected=[a for a in source['actors'] if not re.search(r'/LOD[1-9]/',a['path'])]
actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
meshes=[a for a in actors if isinstance(a,u.StaticMeshActor)]
assert len(meshes)==len(expected),(len(meshes),len(expected))
by_label={a.get_actor_label():a for a in meshes}
max_error=0
for i,src in enumerate(expected):
    a=by_label[src['name']+' [%04d]'%i]
    c=a.static_mesh_component
    assert c.static_mesh,(a.get_actor_label(),'missing mesh')
    assert c.get_collision_profile_name()==('BlockAll' if src['collision'] else 'NoCollision')
    for slot in range(len(src['materials'])):
        if src['materials'][slot]>=0:assert c.get_material(slot),(a.get_actor_label(),'missing material')
    p=a.get_actor_location()
    max_error=max(max_error,max(abs(v-w) for v,w in zip([p.x,p.y,p.z],src['position'])))
assert max_error<.1,max_error
starts=[a for a in actors if isinstance(a,u.PlayerStart)]
assert len(starts)==1
assert starts[0].get_actor_forward_vector().x<-.99,'Spawn must face the cell exit'
spots=[a for a in actors if isinstance(a,u.SpotLight)]
for a in spots:
    p=a.get_actor_location()
    src=min((l for l in source['lights'] if l['type']=='Spot'),key=lambda l:sum((v-w)**2 for v,w in zip(l['position'],[p.x,p.y,p.z])))
    target=src['direction'];length=math.sqrt(sum(v*v for v in target));forward=a.get_actor_forward_vector()
    dot=sum(v*w/length for v,w in zip([forward.x,forward.y,forward.z],target))
    assert dot>.999,(a.get_actor_label(),dot)
assert u.SystemLibrary.get_console_variable_int_value('r.DynamicGlobalIlluminationMethod')==1
assert u.SystemLibrary.get_console_variable_int_value('r.ReflectionMethod')==1
assert u.SystemLibrary.get_console_variable_int_value('r.Shadow.Virtual.Enable')==1
assert u.SystemLibrary.get_console_variable_int_value('r.AntiAliasingMethod')==4
assert u.SystemLibrary.get_console_variable_int_value('r.GenerateMeshDistanceFields')==1
for cls in [u.SkyLight,u.DirectionalLight,u.SkyAtmosphere,u.ExponentialHeightFog,u.PostProcessVolume]:
    assert any(isinstance(a,cls) for a in actors),cls
volumes=[a for a in actors if isinstance(a,u.PostProcessVolume)]
assert any(a.get_editor_property('unbound') for a in volumes)
assert any(a.component.get_editor_property('enable_volumetric_fog') for a in actors if isinstance(a,u.ExponentialHeightFog))
rects=[a for a in actors if isinstance(a,u.RectLight) and a.get_actor_label().startswith('Wall Area Light ')]
assert len(rects)==6,('Wall area lights missing',len(rects))
assert not any(isinstance(a,u.PointLight) and a.get_actor_label()=='Wall Warm Point' for a in actors)
for a in rects:
    p=a.get_actor_location();f=a.get_actor_forward_vector()
    assert f.x*(1 if p.x<1050 else -1)>.9,('Rect Light must face the hall',a.get_actor_label())
    c=a.light_component
    assert c.get_editor_property('cast_shadows')
    assert abs(c.get_editor_property('source_width')-69)<.1
    assert abs(c.get_editor_property('source_height')-8)<.1
niche_fills=[a for a in actors if isinstance(a,u.RectLight) and a.get_actor_label().startswith('Upper Niche Soft Fill ')]
assert len(niche_fills)==8,('Upper niche fills missing',len(niche_fills))
for a in niche_fills:
    c=a.light_component
    assert a.get_actor_forward_vector().z>.4
    assert c.get_editor_property('cast_shadows')
    assert c.get_editor_property('attenuation_radius')<a.get_actor_location().z
report={'mesh_actors':len(meshes),'missing_meshes':0,'max_position_error_cm':max_error,'collision_profiles_match':True,'materials_resolve':True,'spotlight_directions_verified':len(spots),'spawn_faces_exit':True,'lumen_gi':True,'lumen_reflections':True,'virtual_shadow_maps':True,'tsr':True,'mesh_distance_fields':True,'unbound_post_process':True,'volumetric_fog':True,'wall_rect_lights':len(rects),'upper_niche_fills':len(niche_fills)}
(root/'SourceAssets/checkout_validation.json').write_text(json.dumps(report,indent=2))
u.log('GLIST_CHECKOUT_VALIDATED '+json.dumps(report))
