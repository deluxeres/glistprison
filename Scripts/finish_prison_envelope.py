"""Finalize only the new envelope assets; includes exposed underside faces of wall meshes."""
import unreal as u,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'Saved/EnvelopeResearch';r=json.loads((DEST/'applied.json').read_text());before=json.loads((Path(r['backup'])/'actors.json').read_text());A=u.EditorAssetLibrary
texpath='/Game/Prison/BuildingEnvelope/Textures/T_Exterior_ConcreteDetail'
if not A.does_asset_exist(texpath):
 t=A.duplicate_asset('/Game/DerelictCorridor/Assets/Fab/Megascans/Surfaces/Ind_Unf_Wall_Concrete_Fresh_01/T_Ind_Unf_Wall_Concrete_Fresh_01_B',texpath);t.set_editor_property('virtual_texture_streaming',False);assert A.save_loaded_asset(t)
mat=u.load_asset(r['material']);tex=u.load_asset(texpath)
for n in u.MaterialEditingLibrary.get_material_expressions(mat):
 if isinstance(n,u.MaterialExpressionTextureObjectParameter):n.set_editor_property('texture',tex)
u.MaterialEditingLibrary.recompile_material(mat);assert A.save_loaded_asset(mat)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/PrisonLayout')
actors={a.get_name():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors() if a.get_path_name().startswith('/Game/Maps/PrisonLayout.PrisonLayout:PersistentLevel.')}
def inside(x,y):return any(a-.02<=x<=c+.02 and b-.02<=y<=d+.02 for a,b,c,d in r['footprint'])
for row in r['walls']:
 a=actors[row['actor']];c=a.get_component_by_class(u.StaticMeshComponent);source=u.load_asset(before[a.get_path_name()]['components'][0]['mesh']);dm=u.DynamicMesh();dm,out=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(source,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 count=0;slot=len(row['original_materials']);u.GeometryScript_Materials.enable_material_i_ds(dm)
 for tid in range(u.GeometryScript_MeshQueries.get_num_triangle_i_ds(dm)):
  valid,*vs=u.GeometryScript_MeshQueries.get_triangle_positions(dm,tid)
  if not valid:continue
  p=u.MathLibrary.transform_location(c.get_world_transform(),(vs[0]+vs[1]+vs[2])/3.)
  if not inside(p.x,p.y):u.GeometryScript_Materials.set_triangle_material_id(dm,tid,slot,True);count+=1
 opts=u.GeometryScriptCopyMeshToAssetOptions();opts.set_editor_property('replace_materials',True);opts.set_editor_property('new_materials',[u.load_asset(p) if p else None for p in row['original_materials']]+[mat]);opts.set_editor_property('enable_recompute_tangents',False)
 _,out=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,c.static_mesh,opts,u.GeometryScriptMeshWriteLOD());assert out==u.GeometryScriptOutcomePins.SUCCESS
 assert A.save_loaded_asset(c.static_mesh);row['exterior_triangles']=count
(DEST/'applied.json').write_text(json.dumps(r,indent=2));u.log('ENVELOPE_FINISH_FINALIZED')
