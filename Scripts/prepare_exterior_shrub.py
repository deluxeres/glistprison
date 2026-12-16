"""Prepare a CC0 shrub as a practical understory mesh, retaining its original UVs."""
import sys,json
from pathlib import Path
sys.path.insert(0,'D:/CodexTemp/exterior-python')
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1];folder=ROOT/'SourceAssets/Exterior'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(folder/'PolyHaven/shrub_01/shrub_01.gltf'))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in objects:o.select_set(True)
bpy.context.view_layer.objects.active=objects[0];bpy.ops.object.join();o=bpy.context.object
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
o.location=(0,0,0);o.data.transform(Matrix.Translation((0,0,-min(v.co.z for v in o.data.vertices))))
o.data.calc_loop_triangles();count=len(o.data.loop_triangles)
if count>5000:
 m=o.modifiers.new('Understory budget','DECIMATE');m.ratio=5000/count;bpy.ops.object.modifier_apply(modifier=m.name)
o.name='SM_Shrub';bpy.ops.export_scene.gltf(filepath=str(folder/'Prepared/SM_Shrub.glb'),export_format='GLB',use_selection=True,export_apply=True)
print('SHRUB_PREPARED',o.dimensions[:],flush=True)
