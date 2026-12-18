"""Install one clock manager, leaving all existing objects and lighting values unchanged."""
import unreal as u,json,datetime,shutil,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];E=u.get_editor_subsystem(u.EditorActorSubsystem)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors=list(E.get_all_level_actors())
assert not any(isinstance(a,u.DayNightCycleManager) for a in actors),'Manager already installed'
def snap(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=a.get_actor_rotation().export_text(),scale=list(a.get_actor_scale3d().to_tuple()),tags=[str(t) for t in a.tags],hidden=a.get_editor_property('hidden'),meshes=[dict(mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
def light_snapshot(a):
 vals={}
 for c in a.get_components_by_class(u.ActorComponent):
  for prop in ['intensity','light_color','fog_density','fog_height_falloff','volumetric_fog_extinction_scale','fog_inscattering_luminance','sky_luminance_factor','real_time_capture']:
   try:
    v=c.get_editor_property(prop);vals[c.get_name()+'.'+prop]=v.export_text() if hasattr(v,'export_text') else v
   except:pass
 if isinstance(a,u.PostProcessVolume):vals['settings']=a.get_editor_property('settings').export_text()
 return vals
before={a.get_path_name():snap(a) for a in actors};lighting={a.get_path_name():light_snapshot(a) for a in actors if isinstance(a,(u.Light,u.SkyAtmosphere,u.SkyLight,u.ExponentialHeightFog,u.PostProcessVolume))}
backup=R/'Saved/Backups'/('DayNightCycle_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
for name in ['PrisonLayout','PrisonExterior']:shutil.copy2(R/('Content/Maps/'+name+'.umap'),backup/(name+'.umap'))
(backup/'actors.json').write_text(json.dumps(before,ensure_ascii=False,indent=2),encoding='utf-8');(backup/'lighting.json').write_text(json.dumps(lighting,ensure_ascii=False,indent=2),encoding='utf-8')
sun=next(a for a in actors if isinstance(a,u.DirectionalLight) and a.get_actor_label()=='Exterior Evening Sun')
fills=sorted([a for a in actors if isinstance(a,u.DirectionalLight) and a.get_path_name().startswith('/Game/Maps/PrisonExterior.')],key=lambda a:a.get_path_name());assert len(fills)==3
sky=next(a for a in actors if isinstance(a,u.SkyLight));atmo=next(a for a in actors if isinstance(a,u.SkyAtmosphere));fog=next(a for a in actors if isinstance(a,u.ExponentialHeightFog));pp=next(a for a in actors if isinstance(a,u.PostProcessVolume))
m=E.spawn_actor_from_class(u.DayNightCycleManager,u.Vector(0,0,800));m.set_actor_label('DayNightCycleManager | Authored morning');m.set_folder_path('Gameplay/Time')
def references():
 for name,a in [('sun',sun),('sky_light',sky),('sky_atmosphere',atmo),('height_fog',fog),('post_process',pp)]:m.set_editor_property(name,a)
 m.set_editor_property('exterior_fill_lights',fills)
references()
for a in actors:
 assert snap(a)==before[a.get_path_name()],a.get_path_name()
 if a.get_path_name() in lighting:assert light_snapshot(a)==lighting[a.get_path_name()],('Lighting changed',a.get_path_name())
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout')
assert hashlib.sha256((R/'Content/Maps/PrisonExterior.umap').read_bytes()).digest()==hashlib.sha256((backup/'PrisonExterior.umap').read_bytes()).digest()
report=dict(backup=str(backup),manager=m.get_path_name(),preserved_existing_actors=len(actors),environment_actors=list(lighting),fills=[a.get_path_name() for a in fills],duration=1200,original_lighting_preserved=True)
(R/'Saved/DayNightResearch/installed.json').write_text(json.dumps(report,indent=2));u.log('DAY_NIGHT_INSTALLED '+json.dumps(report))
# Distinct validation copy. Do not save the source world again after adding the probe.
E.spawn_actor_from_class(u.DayNightCycleTestProbe,u.Vector(0,0,20))
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Tests/DayNightValidation')
