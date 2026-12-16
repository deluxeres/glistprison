"""Prepare practical forest mesh LOD0 sources from Poly Haven's authored low-detail variants.
Run with bpy 4.2 installed in D:/CodexTemp/exterior-python. Original sources remain intact.
"""
import sys,math,random,json
from pathlib import Path
sys.path.insert(0,'D:/CodexTemp/exterior-python')
import bpy
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/'SourceAssets/Exterior/PolyHaven';OUT=ROOT/'SourceAssets/Exterior/Prepared';OUT.mkdir(parents=True,exist_ok=True)
manifest=[]
def reset():bpy.ops.wm.read_factory_settings(use_empty=True)
def material(name,folder):
 m=bpy.data.materials.new(name+'_Game');m.use_nodes=True;m.diffuse_color=(.08,.12,.04,1)
 n=m.node_tree.nodes;n.clear();out=n.new('ShaderNodeOutputMaterial');p=n.new('ShaderNodeBsdfPrincipled');m.node_tree.links.new(p.outputs['BSDF'],out.inputs['Surface']);p.inputs['Roughness'].default_value=.82
 stem=name
 if 'dead_branch' in stem:stem=folder.name+'_bark'
 paths=list((folder/'textures').glob(stem+'_diff_1k.*'))
 if not paths:paths=list((folder/'textures').glob(folder.name+'_bark_diff_1k.*'))
 if paths:
  t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(paths[0]),check_existing=True);m.node_tree.links.new(t.outputs['Color'],p.inputs['Base Color'])
 for suffix,socket in [('nor_gl','Normal'),('alpha','Alpha')]:
  paths=list((folder/'textures').glob(stem+'_'+suffix+'_1k.*'))
  if paths:
   t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(paths[0]),check_existing=True);t.image.colorspace_settings.name='Non-Color'
   if suffix=='nor_gl':
    norm=n.new('ShaderNodeNormalMap');m.node_tree.links.new(t.outputs['Color'],norm.inputs['Color']);m.node_tree.links.new(norm.outputs['Normal'],p.inputs['Normal'])
   else:m.node_tree.links.new(t.outputs['Color'],p.inputs['Alpha']);m.blend_method='CLIP';m.alpha_threshold=.45;m.use_backface_culling=False
 return m

def export(obj,name,target):
 if (OUT/(name+'.glb')).exists():
  manifest.append(dict(name=name,triangles=target,height_m=obj.dimensions.z,width_m=max(obj.dimensions.x,obj.dimensions.y)));return
 bpy.ops.object.select_all(action='DESELECT');obj.hide_set(False);obj.hide_viewport=False;obj.hide_render=False;obj.select_set(True);bpy.context.view_layer.objects.active=obj
 # Strip source presentation offsets without changing the authored mesh shape.
 obj.location=(0,0,0);bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
 low=min(v.co.z for v in obj.data.vertices)
 obj.data.transform(Matrix.Translation((0,0,-low)))
 obj.data.calc_loop_triangles();count=len(obj.data.loop_triangles)
 if count>target:
  mod=obj.modifiers.new('Game mesh budget','DECIMATE');mod.ratio=target/count;bpy.ops.object.modifier_apply(modifier=mod.name)
 obj.name=name;obj.data.name=name;obj.data.calc_loop_triangles();count=len(obj.data.loop_triangles)
 bpy.ops.export_scene.gltf(filepath=str(OUT/(name+'.glb')),export_format='GLB',use_selection=True,export_apply=True,export_materials='EXPORT',export_image_format='AUTO')
 manifest.append(dict(name=name,triangles=count,height_m=obj.dimensions.z,width_m=max(obj.dimensions.x,obj.dimensions.y)));print('PREPARED',name,count,flush=True)
 obj.select_set(False)

for asset,target in [('pine_tree_01',24000),('fir_tree_01',18000)]:
 reset();folder=SRC/asset;bpy.ops.wm.open_mainfile(filepath=str(folder/(asset+'.blend')))
 trees=[bpy.data.objects.get(asset+'_'+s+'_LOD2') for s in 'abc']
 for i,source in enumerate(trees):
  obj=source.copy();obj.data=source.data.copy();bpy.context.scene.collection.objects.link(obj)
  for slot in obj.material_slots:
   if slot.material:slot.material=material(slot.material.name,folder)
  export(obj,('SM_Pine_' if asset.startswith('pine') else 'SM_Spruce_')+str(i+1),target)
for asset,target in [('fir_sapling',7000),('fern_02',2500),('dry_branches_medium_01',2000)]:
 reset();bpy.ops.import_scene.gltf(filepath=str(SRC/asset/(asset+'.gltf')))
 objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
 for i,obj in enumerate(objects[:3]):export(obj,'SM_'+asset+'_'+str(i+1),target)
reset();rng=random.Random(938)
for i in range(3):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1)
 o=bpy.context.object
 for v in o.data.vertices:
  v.co*=rng.uniform(.82,1.15);v.co.x*=rng.uniform(.7,1.3);v.co.y*=.82;v.co.z*=.65
 m=bpy.data.materials.new('Rock');m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.9
 t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(next((SRC/'mossy_rock').rglob('*_diff*'))));m.node_tree.links.new(t.outputs['Color'],p.inputs['Base Color']);o.data.materials.append(m)
 export(o,'SM_MossRock_'+str(i+1),800)
for i in range(3):
 v=[];f=[]
 for b in range(70):
  angle=rng.random()*math.tau;r=rng.random()**.5*.55;x,y=math.cos(angle)*r,math.sin(angle)*r;h=rng.uniform(.14,.43);w=rng.uniform(.008,.018);bend=rng.uniform(.04,.12)
  a=len(v);v.extend([(x-w,y,0),(x+w,y,0),(x+w+bend,y,h*.65),(x-w+bend,y,h*.65),(x+bend*1.6,y,h)])
  f.extend([(a,a+1,a+2,a+3),(a+3,a+2,a+4)])
 mesh=bpy.data.meshes.new('Grass');mesh.from_pydata(v,[],f);mesh.update();o=bpy.data.objects.new('Grass',mesh);bpy.context.scene.collection.objects.link(o)
 m=bpy.data.materials.new('GrassGreen');m.diffuse_color=(.055+i*.009,.095+i*.009,.026,1);m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=m.diffuse_color;m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.92;mesh.materials.append(m)
 export(o,'SM_GrassClump_'+str(i+1),700)
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2));print('DONE',len(manifest),flush=True)
