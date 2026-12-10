"""Import cut Meshy door and fit six existing full-height room door leaves."""
import unreal as u,json,math,shutil,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'SourceAssets/RoomDoor';DEST='/Game/Prison/Props/RoomDoor'
A=u.EditorAssetLibrary;TOOLS=u.AssetToolsHelpers.get_asset_tools();M=u.MaterialEditingLibrary
assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
backup=ROOT/'Saved/Backups'/('room_doors_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True);shutil.copy2(ROOT/'Content/Maps/PrisonLayout.umap',backup/'PrisonLayout.umap')
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
ed=u.get_editor_subsystem(u.EditorActorSubsystem)
allactors=ed.get_all_level_actors()
targets=[]
for a in allactors:
    p,e=a.get_actor_bounds(False)
    if a.get_actor_label().startswith(('Guard Door Leaf','Washroom Solid Steel Leaf')) and e.z>110:targets.append(a)
assert len(targets)==6,[a.get_actor_label() for a in targets]
def snapshot(a):
    p=a.get_actor_location();r=a.get_actor_rotation();s=a.get_actor_scale3d()
    return dict(transform=[round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],meshes=[c.static_mesh.get_path_name() if c.static_mesh else None for c in a.get_components_by_class(u.StaticMeshComponent)])
before={a.get_name():snapshot(a) for a in allactors}
meshpath=DEST+'/SM_RoomDoor_OpenGrille_FixedHinges'
if not A.does_asset_exist(meshpath):
    task=u.AssetImportTask();task.filename=str(SRC/'SM_RoomDoor_OpenGrille.obj');task.destination_path=DEST;task.destination_name='SM_RoomDoor_OpenGrille_FixedHinges';task.automated=True;task.save=True
    opts=u.FbxImportUI();opts.import_mesh=True;opts.import_materials=False;opts.import_textures=False;opts.automated_import_should_detect_type=False;opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    opts.static_mesh_import_data.set_editor_property('convert_scene',False)
    opts.static_mesh_import_data.set_editor_property('convert_scene_unit',False)
    opts.static_mesh_import_data.set_editor_property('combine_meshes',True)
    opts.static_mesh_import_data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task.options=opts;task.factory=u.FbxFactory();TOOLS.import_asset_tasks([task])
mesh=u.load_asset(meshpath);assert mesh
body=mesh.get_editor_property('body_setup');body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
textures={}
for name in ['BaseColor','MetallicRoughness','Normal']:
    file=next(SRC.glob(name+'.*'));path=DEST+'/T_RoomDoor_'+name
    if not A.does_asset_exist(path):
        task=u.AssetImportTask();task.filename=str(file);task.destination_path=DEST;task.destination_name='T_RoomDoor_'+name;task.automated=True;task.save=True;TOOLS.import_asset_tasks([task])
    t=u.load_asset(path);assert t
    t.set_editor_property('srgb',name=='BaseColor')
    if name=='Normal':t.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_NORMALMAP);t.set_editor_property('flip_green_channel',True)
    elif name=='MetallicRoughness':t.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_MASKS)
    assert A.save_loaded_asset(t);textures[name]=t
matpath=DEST+'/M_RoomDoor_OriginalPBR'
mat=u.load_asset(matpath) if A.does_asset_exist(matpath) else TOOLS.create_asset('M_RoomDoor_OriginalPBR',DEST,u.Material,u.MaterialFactoryNew())
M.delete_all_material_expressions(mat)
samples={}
for name,t in textures.items():
    n=M.create_material_expression(mat,u.MaterialExpressionTextureSample);n.set_editor_property('texture',t)
    n.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_NORMAL if name=='Normal' else (u.MaterialSamplerType.SAMPLERTYPE_COLOR if name=='BaseColor' else u.MaterialSamplerType.SAMPLERTYPE_MASKS))
    samples[name]=n
M.connect_material_property(samples['BaseColor'],'RGB',u.MaterialProperty.MP_BASE_COLOR)
M.connect_material_property(samples['MetallicRoughness'],'G',u.MaterialProperty.MP_ROUGHNESS)
M.connect_material_property(samples['MetallicRoughness'],'B',u.MaterialProperty.MP_METALLIC)
M.connect_material_property(samples['Normal'],'RGB',u.MaterialProperty.MP_NORMAL)
M.recompile_material(mat);assert A.save_loaded_asset(mat)
mesh.set_material(0,mat);assert A.save_loaded_asset(mesh)
b=mesh.get_bounds();center=b.origin;e=b.box_extent
replaced=[];hidden=[]
for a in targets:
    p,oldext=a.get_actor_bounds(False);r=a.get_actor_rotation();yaw=math.radians(r.yaw);cs=math.cos(yaw);sn=math.sin(yaw)
    width=2*(oldext.y if abs(cs)>.5 else oldext.x)
    height=oldext.z*2
    # Keep the existing opening and facing; retain a realistic door/handle depth.
    scale=u.Vector(14/(2*e.x),width/(2*e.y),height/(2*e.z))
    offset=u.Vector(center.x*scale.x,center.y*scale.y,center.z*scale.z)
    loc=u.Vector(p.x-cs*offset.x+sn*offset.y,p.y-sn*offset.x-cs*offset.y,p.z-offset.z)
    for other in allactors:
        if other in targets:continue
        label=other.get_actor_label()
        comps=other.get_components_by_class(u.StaticMeshComponent)
        paintframe=label.startswith('Door frame') and any(c.get_material(i) and 'WashroomPaint' in c.get_material(i).get_path_name() for c in comps for i in range(c.get_num_materials()))
        if not (label.startswith(('Washroom ','Guard Door Handle')) or paintframe):continue
        q,_=other.get_actor_bounds(False);dx=q.x-p.x;dy=q.y-p.y
        localx=cs*dx+sn*dy;localy=-sn*dx+cs*dy
        if abs(localx)>18 or abs(localy)>width/2+9 or abs(q.z-p.z)>height/2+5:continue
        for c in comps:
            c.modify();c.set_visibility(False);c.set_hidden_in_game(True);c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        hidden.append(dict(name=other.get_name(),label=label))
    c=a.get_component_by_class(u.StaticMeshComponent);c.modify();c.set_static_mesh(mesh);c.set_editor_property('override_materials',[]);c.set_material(0,mat)
    c.set_collision_profile_name('BlockAll')
    a.set_actor_scale3d(scale);a.set_actor_location(loc,False,True)
    replaced.append(dict(name=a.get_name(),label=a.get_actor_label(),center=[p.x,p.y,p.z],opening_cm=[width,height],new_scale=[scale.x,scale.y,scale.z],yaw=r.yaw))
targetnames={a.get_name() for a in targets}
for a in allactors:
    if a.get_name() not in targetnames:assert snapshot(a)==before[a.get_name()],a.get_actor_label()
assert len(ed.get_all_level_actors())==len(allactors)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
(ROOT/'Saved/room_door_install_report.json').write_text(json.dumps(dict(backup=str(backup),replaced=replaced,hidden_old_door_details=hidden,actors_preserved=len(allactors)),ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_ROOM_DOORS_INSTALLED '+str(len(replaced)))
