"""Build a runtime animation blueprint with explicit looping pose players."""
import sys,json
from pathlib import Path
import unreal as u
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
from build_inmate_character import Graph,asset,DEST,A,L,T

def run():
    bp=asset('ABP_InmateLocomotion')
    event=Graph(bp)
    event.g.remove_nodes(event.g.list_all_nodes())
    for name in ('Speed','ForwardSpeed'):
        if name not in [str(n) for n in L.list_member_variable_names(bp,False)]:
            assert event.g.add_member_variable(name,L.get_basic_type_by_name('real'),'0')
    L.compile_blueprint(bp)
    tick=event.position(L.add_event_override(bp,'BlueprintUpdateAnimation',u.IntPoint(0,0)))
    owner=event.call('AnimInstance.TryGetPawnOwner')
    valid=event.call('KismetSystemLibrary.IsValid')
    event.link(owner,valid,'Object')
    branch=event.position(event.g.add_branch_node())
    event.link(valid,branch,'Condition')
    event.chain(tick,branch)
    vel=event.call('Actor.GetVelocity')
    event.target(owner,vel)
    speed=event.call('KismetMathLibrary.VSizeXY')
    event.link(vel,speed,'A')
    interp=event.call('KismetMathLibrary.FInterpTo',InterpSpeed='10')
    event.link(event.get('Speed'),interp,'Current','Speed')
    event.link(speed,interp,'Target')
    event.link(tick,interp,'DeltaTime','DeltaTimeX')
    setSpeed=event.set('Speed')
    event.link(interp,setSpeed,'Speed')
    event.chain(branch,setSpeed)
    fwd=event.call('Actor.GetActorForwardVector')
    event.target(owner,fwd)
    dot=event.call('KismetMathLibrary.Dot_VectorVector')
    event.link(vel,dot,'A')
    event.link(fwd,dot,'B')
    setFwd=event.set('ForwardSpeed')
    event.link(dot,setFwd,'ForwardSpeed')
    event.chain(setSpeed,setFwd)
    anim=Graph(bp)
    anim.g=u.BlueprintGraphEditor.get_graph_editor_by_name(bp,'AnimGraph')
    roots=[n for n in anim.g.list_all_nodes() if n.get_class().get_name()=='AnimGraphNode_Root']
    anim.g.remove_nodes([n for n in anim.g.list_all_nodes() if n not in roots])
    root=roots[0]
    catalog=list(anim.g.list_available_nodes([]))
    def player(clip):
        names=[n for n in catalog if n.endswith("'SK_InmateMixamo_Anim_"+clip+"'") and ('Воспроизвести' in n or '|Play' in n)]
        assert len(names)==1,names
        node=anim.position(anim.g.create_node_from_name(names[0],u.Vector2D(0,0),[]))
        assert node.get_class().get_name()=='AnimGraphNode_SequencePlayer'
        return node
    def alpha(variable,lo,hi):
        n=anim.call('KismetMathLibrary.MapRangeClamped',InRangeA=lo,InRangeB=hi,OutRangeA='0',OutRangeB='1')
        anim.link(anim.get(variable),n,'Value',variable)
        return n
    blendname=next(n for n in catalog if n.endswith('Смешиваниевдвестороны') or n.endswith('TwoWayBlend') or n.endswith('TwoWay Blend'))
    def blend(a,b,weight):
        n=anim.position(anim.g.create_node_from_name(blendname,u.Vector2D(0,0),[]))
        anim.link(a,n,'A','Pose')
        anim.link(b,n,'B','Pose')
        anim.link(weight,n,'Alpha')
        return n
    forward=blend(player('Walking'),player('Running'),alpha('Speed','240','420'))
    direction=blend(forward,player('Walk_Backward'),alpha('ForwardSpeed','0','-60'))
    output=blend(player('Idle_11'),direction,alpha('Speed','0','35'))
    anim.link(output,root,'Result','Pose')
    for g in (event,anim):
        for node,name,value in g.pending:
            assert g.inp(node,name).set_pin_value(str(value)),(name,value)
    L.compile_blueprint(bp)
    assert not event.g.list_nodes_with_errors(),str(event.g.list_nodes_with_errors())
    assert not anim.g.list_nodes_with_errors(),str(anim.g.list_nodes_with_errors())
    A.save_loaded_asset(bp)
    (ROOT/'Saved/inmate_anim_build.json').write_text(json.dumps({'status':str(bp.get_editor_property('status')),'event_nodes':len(event.g.list_all_nodes()),'pose_nodes':len(anim.g.list_all_nodes()),'warnings':[n.get_node_title() for g in (event,anim) for n in g.g.list_nodes_with_warnings()]},indent=2))
    u.log('INMATE_ANIM_BUILD_SUCCESS')

if __name__=='__main__':
    run()
