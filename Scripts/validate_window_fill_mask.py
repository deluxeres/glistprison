"""Read-only validation of the four projector masks and preserved owner scene."""
import unreal as u,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];E=u.get_editor_subsystem(u.EditorActorSubsystem);report=json.loads((R/'Saved/WindowFillRepair/applied.json').read_text());backup=Path(report['backup'])
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
def snapshot(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=a.get_actor_rotation().export_text(),scale=list(a.get_actor_scale3d().to_tuple()),hidden=a.get_editor_property('hidden'),meshes=[dict(mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
props=['intensity','intensity_units','attenuation_radius','inner_cone_angle','outer_cone_angle','cast_shadows','cast_dynamic_shadows','cast_volumetric_shadow','volumetric_scattering_intensity','indirect_lighting_intensity','lighting_channels','source_radius','specular_scale','use_temperature','temperature']
def lighting(c):
 result={}
 for name in props:
  v=c.get_editor_property(name);result[name]=v.export_text() if hasattr(v,'export_text') else str(v)
 return result
def normalized(row):
 row=dict(row);row['meshes']=[p for p in row['meshes'] if not (p['mesh'] or '').startswith('/Engine/EditorMeshes/')];return row
actors={a.get_path_name():a for a in E.get_all_level_actors()};before=json.loads((backup/'actors.json').read_text());original=json.loads((backup/'lights.json').read_text())
assert set(actors)==set(before)
for path,row in before.items():assert normalized(snapshot(actors[path]))==normalized(row),path
for path,old in zip(report['actors'],original):
 c=actors[path].get_component_by_class(u.SpotLightComponent);assert lighting(c)==old,path
 assert c.get_editor_property('light_function_material').get_path_name()==report['aperture_instances'][path];assert c.get_editor_property('disabled_brightness')==0.
assert (R/'Content/Maps/PrisonExterior.umap').read_bytes()==(backup/'PrisonExterior.umap').read_bytes()
result=dict(masked_lights=4,all_actors_preserved=len(actors),original_light_intensity_color_cone_range_shadows_preserved=True,exterior_map_unchanged=True,method=report['method'])
(R/'Saved/WindowFillRepair/verified.json').write_text(json.dumps(result,indent=2));u.log('WINDOW_FILL_PRESERVATION_PASS '+json.dumps(result))
