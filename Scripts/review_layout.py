"""Open the map, validate source placement and collisions, then render a real viewport."""
import unreal as u,json,math,traceback,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
try:
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    # Inspect the already-open map; never reload over a user's unsaved changes.
    current=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert current.get_path_name().startswith('/Game/Maps/PrisonLayout.'),current.get_path_name()
    actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    meshes=[a for a in actors if isinstance(a,u.StaticMeshActor)]
    source=json.loads((ROOT/'SourceAssets/layout.json').read_text())
    source['actors']=[a for a in source['actors'] if not re.search(r'/LOD[1-9]/',a['path'])]
    assert len(meshes)==len(source['actors']),(len(meshes),len(source['actors']))
    missing=[a.get_actor_label() for a in meshes if not a.static_mesh_component.static_mesh]
    assert not missing,missing
    by_label={a.get_actor_label():a for a in meshes}
    largest_error=0
    for i,a in enumerate(source['actors']):
        imported=by_label[a['name']+' [%04d]'%i]
        p=imported.get_actor_location();q=a['position']
        largest_error=max(largest_error,max(abs(v-w) for v,w in zip([p.x,p.y,p.z],q)))
        assert imported.static_mesh_component.get_collision_profile_name()==('BlockAll' if a['collision'] else 'NoCollision')
    assert largest_error<.1,largest_error
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    hits=[]
    for x,y in [(1050,-2100),(1700,-1830),(-500,500),(450,1400)]:
        hit=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,200),u.Vector(x,y,-150),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
        hits.append(hit is not None)
    assert all(hits),('Floor collision trace missed',hits)
    (ROOT/'SourceAssets/validation_report.json').write_text(json.dumps({'mesh_actors':len(meshes),'missing_meshes':len(missing),'max_position_error_cm':largest_error,'collision_profiles_match':True,'floor_trace_results':hits},indent=2))
    u.EditorLevelLibrary.set_level_viewport_camera_info(u.Vector(1050,-2380,175),u.Rotator(pitch=0,yaw=90,roll=0))
    u.EditorLevelLibrary.editor_set_game_view(True)
    u.SystemLibrary.execute_console_command(world,'r.ScreenPercentage 100')
    u.SystemLibrary.execute_console_command(world,'r.Lumen.DiffuseIndirect.Allow 1')
    frames=0
    handle=None
    def tick(dt):
        global frames,handle
        frames+=1
        if frames==240:
            u.AutomationLibrary.take_high_res_screenshot(1600,1000,str(ROOT/'Saved/PrisonLayout_Unreal.png'))
            u.log('GLIST_REVIEW_SCREENSHOT_REQUESTED')
        if frames>270:
            u.unregister_slate_post_tick_callback(handle)
    handle=u.register_slate_post_tick_callback(tick)
    u.log('GLIST_LAYOUT_VALIDATION_PASSED')
except Exception:
    (ROOT/'SourceAssets/review_error.txt').write_text(traceback.format_exc())
    raise
