import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'Saved/TextMaterials';out.mkdir(parents=True,exist_ok=True)
rows=[]
for path in u.EditorAssetLibrary.list_assets('/Game/Prison/Props/main_cameras/text',True,False):
 obj=u.load_asset(path)
 if isinstance(obj,u.MaterialInstanceConstant):
  rows.append(dict(path=path,parent=obj.parent.get_path_name() if obj.parent else None,textures=[dict(name=str(v.parameter_info.name),value=v.parameter_value.get_path_name() if v.parameter_value else None) for v in obj.texture_parameter_values],scalars=[str(v) for v in obj.scalar_parameter_values]))
 elif isinstance(obj,u.Texture2D):
  task=u.AssetExportTask();task.object=obj;task.filename=str(out/(obj.get_name()+'.tga'));task.automated=True;task.prompt=False;task.replace_identical=True;task.exporter=u.TextureExporterTGA();u.Exporter.run_asset_export_task(task)
(out/'instances.json').write_text(json.dumps(rows,indent=2))
