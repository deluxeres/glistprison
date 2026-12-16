"""Fit existing floor slabs to the saved building outline and finish exterior wall faces only.
All original wall meshes/materials and all yard assets remain intact. New mesh copies differ
only in exterior triangle material IDs; interior UVs, vertices and material references survive.
"""
import unreal as u,json,datetime,shutil,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];A=u.EditorAssetLibrary;AT=u.AssetToolsHelpers.get_asset_tools();M=u.MaterialEditingLibrary
E=u.get_editor_subsystem(u.EditorActorSubsystem);LE=u.get_editor_subsystem(u.LevelEditorSubsystem)
BASE='/Game/Prison/BuildingEnvelope'
# Surveyed wall centre lines, in centimetres. Floor edges end under the wall thickness.
FOOTPRINT=[(-3510.,-2200.,2000.,300.),(-3510.,300.,2180.,2200.),(2180.,300.,2640.,1100.),(100.,-3122.,2200.,-2050.)]
def inside(x,y,eps=.02):return any(x>=a-eps and y>=b-eps and x<=c+eps and y<=d+eps for a,b,c,d in FOOTPRINT)
def expr(mat,cls,**kwargs):
 n=M.create_material_expression(mat,cls)
 for k,v in kwargs.items():n.set_editor_property(k,v)
 return n
def link(a,out,b,inp):assert M.connect_material_expressions(a,out,b,inp)
def output(a,out,mat,prop):assert M.connect_material_property(a,out,prop)
def custom(mat,code,kind,inputs):
 n=expr(mat,u.MaterialExpressionCustom,code=code,output_type=kind);ii=[]
 for key in inputs:
  i=u.CustomInput();i.set_editor_property('input_name',key);ii.append(i)
 n.set_editor_property('inputs',ii)
 for key,obj in inputs.items():link(obj,'',n,key)
 return n
def concrete():
 texpath=BASE+'/Textures/T_Exterior_ConcreteDetail'
 if not A.does_asset_exist(texpath):
  tx=A.duplicate_asset('/Game/DerelictCorridor/Assets/Fab/Megascans/Surfaces/Ind_Unf_Wall_Concrete_Fresh_01/T_Ind_Unf_Wall_Concrete_Fresh_01_B',texpath)
  tx.set_editor_property('virtual_texture_streaming',False);assert A.save_loaded_asset(tx)
 path=BASE+'/Materials/M_Exterior_MatteConcrete'
 if A.does_asset_exist(path):return u.load_asset(path)
 mat=AT.create_asset('M_Exterior_MatteConcrete',BASE+'/Materials',u.Material,u.MaterialFactoryNew());assert mat
 mat.set_editor_property('tangent_space_normal',False)
 p=expr(mat,u.MaterialExpressionWorldPosition);n=expr(mat,u.MaterialExpressionVertexNormalWS)
 tex=u.load_asset(texpath);assert tex
 t=expr(mat,u.MaterialExpressionTextureObjectParameter,parameter_name='ConcreteDetail',texture=tex)
 tint=expr(mat,u.MaterialExpressionVectorParameter,parameter_name='ConcreteTint',default_value=u.LinearColor(.245,.241,.216,1))
 common='''float h=abs(N.x)>abs(N.y)?P.y:P.x;
float2 uv=float2(h,-P.z)/240.;
if(abs(N.z)>.7)uv=P.xy/240.;
float3 w=float3(.2126,.7152,.0722);
float l=dot(Texture2DSample(Tex,TexSampler,uv).rgb,w);
// Restrict detail contrast: no black tie holes, dark dot pattern or black chips.
float detail=lerp(.94,1.055,saturate(l*1.7));
float streak=dot(Texture2DSample(Tex,TexSampler,float2(uv.x*.19,.45)).rgb,w);
float age=lerp(.965,1.015,saturate(streak*1.7));
float foot=lerp(.96,1.,smoothstep(0.,95.,P.z));
'''
 c=custom(mat,common+'return float4(Tint*detail*age*foot,.88+.045*saturate(l));',u.CustomMaterialOutputType.CMOT_FLOAT4,{'P':p,'N':n,'Tex':t,'Tint':tint})
 rgb=expr(mat,u.MaterialExpressionComponentMask,r=True,g=True,b=True,a=False);link(c,'',rgb,'');output(rgb,'',mat,u.MaterialProperty.MP_BASE_COLOR)
 rough=expr(mat,u.MaterialExpressionComponentMask,r=False,g=False,b=False,a=True);link(c,'',rough,'');output(rough,'',mat,u.MaterialProperty.MP_ROUGHNESS)
 for prop,value in [(u.MaterialProperty.MP_METALLIC,0.),(u.MaterialProperty.MP_SPECULAR,.23)]:output(expr(mat,u.MaterialExpressionConstant,r=value),'',mat,prop)
 normal=custom(mat,common+'''float2 e=float2(.002,0.);
float du=dot(Texture2DSample(Tex,TexSampler,uv+e).rgb-Texture2DSample(Tex,TexSampler,uv-e).rgb,w);
float dv=dot(Texture2DSample(Tex,TexSampler,uv+e.yx).rgb-Texture2DSample(Tex,TexSampler,uv-e.yx).rgb,w);
float3 H=abs(N.x)>abs(N.y)?float3(0,1,0):float3(1,0,0);
if(abs(N.z)>.7)H=float3(1,0,0);
float3 V=abs(N.z)>.7?float3(0,1,0):float3(0,0,-1);
return normalize(N-(H*du+V*dv)*.16);''',u.CustomMaterialOutputType.CMOT_FLOAT3,{'P':p,'N':n,'Tex':t})
 output(normal,'',mat,u.MaterialProperty.MP_NORMAL);M.recompile_material(mat);assert A.save_loaded_asset(mat)
 return mat
def fingerprint(a):
 return dict(label=a.get_actor_label(),cls=a.get_class().get_name(),location=list(a.get_actor_location().to_tuple()),rotation=list(a.get_actor_rotation().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple()),hidden=bool(a.get_editor_property('hidden')),components=[dict(name=c.get_name(),mesh=c.static_mesh.get_path_name() if c.static_mesh else None,materials=[m.get_path_name() if m else None for m in c.get_materials()]) for c in a.get_components_by_class(u.StaticMeshComponent)])
def fit_rect(rect):
 # Exact rectangle/orthogonal-footprint intersection; merge adjacent equal-width bands.
 x0,y0,x1,y1=rect;cuts=sorted({y0,y1}|{q for r in FOOTPRINT for q in (r[1],r[3]) if y0<q<y1});out=[]
 for ya,yb in zip(cuts,cuts[1:]):
  mid=(ya+yb)*.5;intervals=sorted((max(x0,a),min(x1,c)) for a,b,c,d in FOOTPRINT if b-.001<=mid<=d+.001 and min(x1,c)>max(x0,a)+.001)
  merged=[]
  for l,r in intervals:
   if merged and l<=merged[-1][1]+.01:merged[-1]=(merged[-1][0],max(r,merged[-1][1]))
   else:merged.append((l,r))
  for l,r in merged:
   prev=next((v for v in out if abs(v[0]-l)<.01 and abs(v[2]-r)<.01 and abs(v[3]-ya)<.01),None)
   if prev:prev[3]=yb
   else:out.append([l,ya,r,yb])
 return out
assert LE.load_level('/Game/Maps/PrisonLayout')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors=list(E.get_all_level_actors());before={a.get_path_name():fingerprint(a) for a in actors}
backup=ROOT/'Saved/Backups'/('EnvelopeApply_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));backup.mkdir(parents=True)
shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap');(backup/'actors.json').write_text(json.dumps(before,indent=2),encoding='utf-8')
report=dict(backup=str(backup),footprint=FOOTPRINT,floors=[],walls=[],untouched_objects=0)
mat=concrete();allowed={};created=[]
for a in actors:
 if not (a.get_actor_label().startswith('Floor') or 'Northwest room | Floor' in a.get_actor_label()):continue
 c=a.get_component_by_class(u.StaticMeshComponent)
 if not c or not c.static_mesh:continue
 p,e,_=u.SystemLibrary.get_component_bounds(c);r=a.get_actor_rotation();assert abs(r.pitch)+abs(r.yaw)+abs(r.roll)<.01
 rect=[p.x-e.x,p.y-e.y,p.x+e.x,p.y+e.y];parts=fit_rect(rect)
 area=(2*e.x)*(2*e.y);newarea=sum((r[2]-r[0])*(r[3]-r[1]) for r in parts)
 assert parts and newarea<=area+1.,(a.get_name(),parts)
 if abs(area-newarea)<1.:continue
 oldscale=a.get_actor_scale3d();oldloc=a.get_actor_location();mats=list(c.get_materials());mesh=c.static_mesh;label=a.get_actor_label()
 parts.sort(key=lambda q:(q[2]-q[0])*(q[3]-q[1]),reverse=True)
 for i,(l,b,rr,t) in enumerate(parts):
  target=a if i==0 else E.spawn_actor_from_class(u.StaticMeshActor,oldloc,r)
  assert target
  if i:
   created.append(target.get_path_name());target.set_actor_label(label+' | Fitted slab '+str(i+1))
   target.set_folder_path(a.get_folder_path());target.tags=list(a.tags)
   tc=target.get_component_by_class(u.StaticMeshComponent);tc.set_static_mesh(mesh);tc.set_mobility(c.mobility);tc.set_collision_profile_name(c.get_collision_profile_name())
   tc.set_editor_property('lighting_channels',c.get_editor_property('lighting_channels'))
   for mi,m in enumerate(mats):tc.set_material(mi,m)
  target.modify();target.set_actor_location(u.Vector(oldloc.x+(l+rr)/2-p.x,oldloc.y+(b+t)/2-p.y,oldloc.z),False,True)
  target.set_actor_scale3d(u.Vector(oldscale.x*(rr-l)/(2*e.x),oldscale.y*(t-b)/(2*e.y),oldscale.z))
  assert target.get_component_by_class(u.StaticMeshComponent).static_mesh==mesh
 allowed[a.get_path_name()]='floor'
 report['floors'].append(dict(actor=a.get_name(),old_rect=rect,parts=parts,removed_m2=(area-newarea)/10000))
 u.log('ENVELOPE_FLOOR_FIT '+a.get_name())
for a in actors:
 label=a.get_actor_label()
 masonry=(label.startswith('Bare Wall') or label.startswith('Window reveal concrete') or label.startswith('Solitary Concrete Cap') or ('Northwest room |' in label and any(s in label.lower() for s in ['wall','pier','sill','header'])))
 if not masonry:continue
 c=a.get_component_by_class(u.StaticMeshComponent)
 if not c or not c.static_mesh:continue
 p,e,_=u.SystemLibrary.get_component_bounds(c)
 if all(inside(x,y) for x in [p.x-e.x+.05,p.x+e.x-.05] for y in [p.y-e.y+.05,p.y+e.y-.05]):continue
 dm=u.DynamicMesh();dm,result=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(c.static_mesh,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());assert result==u.GeometryScriptOutcomePins.SUCCESS
 count=u.GeometryScript_MeshQueries.get_num_triangle_i_ds(dm);materials=list(c.get_materials());slot=len(materials);changed=[];transform=c.get_world_transform()
 u.GeometryScript_Materials.enable_material_i_ds(dm)
 for tid in range(count):
  valid,v1,v2,v3=u.GeometryScript_MeshQueries.get_triangle_positions(dm,tid)
  if not valid:continue
  center=u.MathLibrary.transform_location(transform,(v1+v2+v3)/3.)
  if inside(center.x,center.y):continue
  _,valid=u.GeometryScript_Materials.set_triangle_material_id(dm,tid,slot,True);assert valid;changed.append(tid)
 if not changed:continue
 u.log('ENVELOPE_WALL_COPY '+a.get_name())
 path=BASE+'/Meshes/SM_Envelope_'+a.get_name();assert not A.does_asset_exist(path),'Already applied: '+path
 newmesh=A.duplicate_asset(c.static_mesh.get_path_name(),path);assert newmesh
 options=u.GeometryScriptCopyMeshToAssetOptions();options.set_editor_property('replace_materials',True);options.set_editor_property('new_materials',materials+[mat]);options.set_editor_property('enable_recompute_tangents',False)
 _,result=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,newmesh,options,u.GeometryScriptMeshWriteLOD());assert result==u.GeometryScriptOutcomePins.SUCCESS
 assert A.save_loaded_asset(newmesh)
 c.modify();c.set_static_mesh(newmesh)
 for i,m in enumerate(materials+[mat]):c.set_material(i,m)
 allowed[a.get_path_name()]='wall'
 report['walls'].append(dict(actor=a.get_name(),label=label,exterior_triangles=len(changed),total_triangles=count,original_materials=[m.get_path_name() if m else None for m in materials],mesh=path))
assert len(report['floors'])==3,report['floors']
assert len(report['walls'])>30,len(report['walls'])
after={a.get_path_name():fingerprint(a) for a in E.get_all_level_actors()}
assert all(p in after for p in before),'An original actor was deleted'
for p,snap in before.items():
 if p not in allowed:
  assert snap==after[p],('Unrelated actor changed',p);report['untouched_objects']+=1
 elif allowed[p]=='wall':
  for key in ['location','rotation','scale','label','hidden']:assert snap[key]==after[p][key],(p,key)
report.update(created_floor_parts=created,total_original_actors=len(before),material=mat.get_path_name())
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout')
dest=ROOT/'Saved/EnvelopeResearch';dest.mkdir(parents=True,exist_ok=True);(dest/'applied.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('ENVELOPE_FIXED '+json.dumps(dict(walls=len(report['walls']),floors=len(report['floors']),preserved=report['untouched_objects'],new_floor_parts=len(created))))
