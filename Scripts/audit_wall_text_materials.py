import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
M=u.MaterialEditingLibrary;A=u.EditorAssetLibrary
rows=[]
paths=A.list_assets('/Game/Prison/Props/main_cameras/text',recursive=True,include_folder=False)
for path in paths:
 obj=u.load_asset(path)
 if isinstance(obj,u.Material):
  nodes=[]
  for n in M.get_material_expressions(obj):
   d=dict(type=n.get_class().get_name(),name=n.get_name())
   for key in ['texture','parameter_name','code','constant','r','g','b','a','default_value']:
    try:
     v=n.get_editor_property(key);d[key]=v.get_path_name() if isinstance(v,u.Object) else str(v)
    except:pass
   nodes.append(d)
  props={k:str(obj.get_editor_property(k)) for k in ['material_domain','blend_mode','shading_model','two_sided','opacity_mask_clip_value']}
  # Read material-property source nodes through the editing API.
  for k in ['MP_BASE_COLOR','MP_EMISSIVE_COLOR','MP_OPACITY','MP_OPACITY_MASK']:
   try:
    n=M.get_material_property_input_node(obj,getattr(u.MaterialProperty,k));props[k]=n.get_name() if n else None
   except Exception as e:props[k]=str(e)
  rows.append(dict(path=path,properties=props,nodes=nodes))
actors=[]
for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
 for c in a.get_components_by_class(u.DecalComponent):
  mat=c.get_decal_material();p=a.get_actor_location()
  actors.append(dict(name=a.get_name(),label=a.get_actor_label(),location=[p.x,p.y,p.z],material=mat.get_path_name() if mat else None))
(root/'Saved/text_material_audit.json').write_text(json.dumps(dict(materials=rows,decals=actors),indent=2))
