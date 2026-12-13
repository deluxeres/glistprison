import unreal as u,json
from pathlib import Path
root=Path('D:/glistprison/Saved/hood_material');root.mkdir(exist_ok=True)
p='/Game/Prison/Props/kitchen/Meshy_AI_Industrial_Kitchen_Hood_20261212_texture'
mat=u.load_asset(p+'/Materials/Meshy_AI_Industrial_Kitchen_Hood_20261212_texture_material_0')
rows=[]
instance=mat
while isinstance(mat,u.MaterialInstanceConstant):mat=mat.get_editor_property('parent')
rows.append(dict(instance=str(instance),parent=str(mat),parameters=str(instance.get_editor_property('texture_parameter_values'))))
for path in u.EditorAssetLibrary.list_assets(p+'/Textures'):
 t=u.load_asset(path)
 if not isinstance(t,u.Texture2D):continue
 task=u.AssetExportTask();task.object=t;task.filename=str(root/(t.get_name()+'.tga'));task.automated=True;task.prompt=False;task.replace_identical=True;u.Exporter.run_asset_export_task(task)
for n in u.MaterialEditingLibrary.get_material_expressions(mat):
 d=dict(name=n.get_name(),type=n.get_class().get_name())
 if isinstance(n,u.MaterialExpressionTextureSample):
  t=n.get_editor_property('texture');d['texture']=t.get_path_name() if t else ''
  if t:
   task=u.AssetExportTask();task.object=t;task.filename=str(root/(t.get_name()+'.tga'));task.automated=True;task.prompt=False;task.replace_identical=True;u.Exporter.run_asset_export_task(task)
 rows.append(d)
(root/'graph.json').write_text(json.dumps(rows,indent=2))
