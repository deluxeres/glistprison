"""Remove stale room-size masks and seal only the fixed shower door surround."""
import unreal as u,json,shutil,datetime,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
sys.path.insert(0,str(root/'Scripts'))
import import_layout as m
M=u.MaterialEditingLibrary;A=u.EditorAssetLibrary
backup=root/'Saved/Backups'/('shower_coverage_frame_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
for path in ['Content/Maps/PrisonLayout.umap','Content/Prison/Materials/M_ShowerWalls_OwnerTiles.uasset']:
    shutil.copy2(root/path,backup/Path(path).name)
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
actors={a.get_name():a for a in ed.get_all_level_actors()}
def snapshot():
    result={}
    for a in ed.get_all_level_actors():
        p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
        result[a.get_name()]=[[round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],[(c.get_name(),c.static_mesh.get_path_name() if c.static_mesh else None) for c in a.get_components_by_class(u.StaticMeshComponent)]]
    return result
before=snapshot()
mat=u.load_asset('/Game/Prison/Materials/M_ShowerWalls_OwnerTiles');assert mat
old='''float shower=step(1599,P.x)*step(P.x,2415)*step(285,P.y)*step(P.y,1115);
if(P.x<1620) shower*=step(-.1,N.x);
if(P.x>2380) shower*=step(N.x,.1);
if(P.y<320) shower*=step(-.1,N.y);
if(P.y>1080) shower*=step(N.y,.1);'''
nodes=[n for n in M.get_material_expressions(mat) if isinstance(n,u.MaterialExpressionCustom) and old in n.get_editor_property('code')]
assert len(nodes)==2,len(nodes)
param=m.expr(mat,u.MaterialExpressionVectorParameter,parameter_name='ShowerInteriorNormal',default_value=u.LinearColor(1,0,0,0))
for n in nodes:
    inputs=list(n.get_editor_property('inputs'))
    item=u.CustomInput();item.set_editor_property('input_name','ShowerFacing');inputs.append(item)
    n.set_editor_property('inputs',inputs);m.link(param,'',n,'ShowerFacing')
    n.set_editor_property('code',n.get_editor_property('code').replace(old,'// Selected wall faces, independent of room dimensions and wall positions.\nfloat shower=step(-.1,dot(N,ShowerFacing.xyz));'))
M.recompile_material(mat);assert A.save_loaded_asset(mat)
instances={}
for name,direction in [('West',(1,0,0)),('East',(-1,0,0)),('North',(0,-1,0)),('South',(0,1,0))]:
    path='/Game/Prison/Materials/MI_ShowerWalls_'+name
    mi=u.load_asset(path) if A.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset('MI_ShowerWalls_'+name,'/Game/Prison/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    assert mi
    M.set_material_instance_parent(mi,mat)
    M.set_material_instance_vector_parameter_value(mi,'ShowerInteriorNormal',u.LinearColor(*direction,0))
    M.update_material_instance(mi);assert A.save_loaded_asset(mi);instances[name]=mi
coverage=[]
for a in ed.get_all_level_actors():
    for c in a.get_components_by_class(u.StaticMeshComponent):
        for i in range(c.get_num_materials()):
            if c.get_material(i)!=mat:continue
            p,e=a.get_actor_bounds(False)
            side=('West' if p.x<2100 else 'East') if e.x<e.y else ('South' if p.y<700 else 'North')
            c.modify();c.set_material(i,instances[side]);coverage.append([a.get_name(),a.get_actor_label(),side])
assert len(coverage)==13,len(coverage)
# Cover the gaps between the old 120x242 frame and the 130x250 concrete opening.
# Extend outward only: the original walkable width/head clearance are preserved.
left=next(a for a in actors.values() if a.get_actor_label()=='Room Door Reveal | StaticMeshActor_1151 | Left')
right=next(a for a in actors.values() if a.get_actor_label()=='Room Door Reveal | StaticMeshActor_1151 | Right')
head=next(a for a in actors.values() if a.get_actor_label()=='Room Door Reveal | StaticMeshActor_1151 | Head')
lp,le=left.get_actor_bounds(False);rp,re=right.get_actor_bounds(False);hp,he=head.get_actor_bounds(False)
wp,we=actors['StaticMeshActor_1528'].get_actor_bounds(False);xp,xe=actors['StaticMeshActor_1190'].get_actor_bounds(False);tp,te=actors['StaticMeshActor_749'].get_actor_bounds(False)
left_min=wp.y+we.y-2;left_max=lp.y+le.y
right_min=rp.y-re.y;right_max=xp.y-xe.y+2
head_min=hp.z-he.z;head_max=tp.z-te.z+2
assert left_min<left_max<right_min<right_max
assert head_max>head_min
for a,loc,size in [(left,(lp.x,(left_min+left_max)/2,lp.z),(le.x*2,left_max-left_min,le.z*2)),(right,(rp.x,(right_min+right_max)/2,rp.z),(re.x*2,right_max-right_min,re.z*2)),(head,(hp.x,(left_min+right_max)/2,(head_min+head_max)/2),(he.x*2,right_max-left_min,head_max-head_min))]:
    a.modify();a.set_actor_location(u.Vector(*loc),False,False);a.set_actor_scale3d(u.Vector(*(v/100 for v in size)))
after=snapshot();allowed={left.get_name(),right.get_name(),head.get_name()}
assert set(before)==set(after),'Object inventory changed'
assert all(after[n]==state for n,state in before.items() if n not in allowed),'Unrelated objects changed'
assert all(after[n][1]==before[n][1] for n in allowed),'Reveal meshes changed'
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(root/'Saved/shower_coverage_frame_report.json').write_text(json.dumps(dict(backup=str(backup),coverage=coverage,frames_modified=list(allowed),actors_preserved=len(before),clear_width_before=rp.y-re.y-lp.y-le.y,clear_width_after=right_min-left_max,head_clearance_before=head_min,head_clearance_after=head_min),ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_SHOWER_COVERAGE_FRAME_READY')
