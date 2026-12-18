"""Shared, read-only fingerprints for the four window fill sources."""
import unreal as u
LIGHT_PROPERTIES=['intensity','intensity_units','attenuation_radius','inner_cone_angle','outer_cone_angle','cast_shadows','cast_dynamic_shadows','cast_volumetric_shadow','volumetric_scattering_intensity','indirect_lighting_intensity','lighting_channels','source_radius','specular_scale','use_temperature','temperature']
def snapshot(a):
 return dict(label=a.get_actor_label(),location=list(a.get_actor_location().to_tuple()),rotation=a.get_actor_rotation().export_text(),scale=list(a.get_actor_scale3d().to_tuple()),hidden=a.get_editor_property('hidden'),meshes=[dict(mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
def light_settings(c):
 result={}
 for name in LIGHT_PROPERTIES:
  v=c.get_editor_property(name);result[name]=v.export_text() if hasattr(v,'export_text') else str(v)
 return result
def normalized(row):
 row=dict(row);row['meshes']=[p for p in row['meshes'] if not (p['mesh'] or '').startswith('/Engine/EditorMeshes/')];return row
