"""Generate ordinary runtime Blueprints. Python is only an editor build tool."""
import json
from pathlib import Path
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
DEST='/Game/Prison/Characters/Inmate'
L=u.BlueprintEditorLibrary
A=u.EditorAssetLibrary
T=u.AssetToolsHelpers.get_asset_tools()

def asset(name):
    obj=u.load_asset(DEST+'/'+name)
    assert obj,name
    return obj

def blueprint(name,parent):
    return u.load_asset(DEST+'/'+name) if A.does_asset_exist(DEST+'/'+name) else L.create_blueprint_asset_with_parent(DEST+'/'+name,parent)

class Graph:
    def __init__(self,bp):
        self.bp=bp
        self.g=u.BlueprintGraphEditor.get_graph_editor_by_name(bp,'EventGraph')
        self.i=0
        self.pending=[]

    def position(self,node):
        assert node, 'Missing node'
        node.set_node_pos(u.IntPoint((self.i%8)*330,(self.i//8)*230))
        self.i+=1
        return node

    def call(self,path,**defaults):
        node=self.position(self.g.add_call_function_node('/Script/Engine.'+path))
        for key,value in defaults.items():
            self.value(node,key,value)
        return node

    def get(self,name,cls=''):
        return self.position(self.g.add_get_member_variable_node(name,cls))

    def set(self,name,cls=''):
        return self.position(self.g.add_set_member_variable_node(name,cls))

    def inp(self,node,name):
        pin=node.find_input_pin(name)
        assert pin.is_valid(), ('Missing input',node.get_node_title(),name,[str(p.get_pin_name()) for p in node.list_all_pins()])
        return pin

    def out(self,node,name='ReturnValue'):
        pin=node.find_output_pin(name)
        assert pin.is_valid(), ('Missing output',node.get_node_title(),name,[str(p.get_pin_name()) for p in node.list_all_pins()])
        return pin

    def value(self,node,name,value):
        if not self.inp(node,name).set_pin_value(str(value)):
            self.pending.append((node,name,value))

    def link(self,a,b,name,out='ReturnValue'):
        assert self.out(a,out).try_create_connection(self.inp(b,name)),(a.get_node_title(),out,b.get_node_title(),name)

    def chain(self,a,b,out='then'):
        self.link(a,b,'execute',out)
        return b

    def target(self,ref,node,out=None):
        self.link(ref,node,'self',out or str(ref.find_result_pin().get_pin_name()))

def components(bp):
    sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
    lib=u.SubobjectDataBlueprintFunctionLibrary
    handles=sub.k2_gather_subobject_data_for_blueprint(bp)
    found={str(lib.get_variable_name(lib.get_data(h))):h for h in handles}
    capsule=next(h for h in handles if isinstance(lib.get_object(lib.get_data(h)),u.CapsuleComponent))
    def add(name,cls,parent):
        if name in found:
            h=found[name]
        else:
            h,error=sub.add_new_subobject(u.AddNewSubobjectParams(parent_handle=parent,new_class=cls,blueprint_context=bp))
            assert lib.is_handle_valid(h),str(error)
            sub.rename_subobject(h,name)
            sub.rename_subobject_member_variable(bp,h,name)
        obj=lib.get_object_for_blueprint(lib.get_data(h),bp)
        assert obj,name
        return h,obj
    armh,arm=add('ThirdPersonBoom',u.SpringArmComponent,capsule)
    _,first=add('FirstPersonCamera',u.CameraComponent,capsule)
    _,third=add('ThirdPersonCamera',u.CameraComponent,armh)
    arm.set_editor_property('relative_location',u.Vector(0,0,55))
    arm.set_editor_property('target_arm_length',300.0)
    arm.set_editor_property('use_pawn_control_rotation',True)
    arm.set_editor_property('do_collision_test',True)
    arm.set_editor_property('probe_size',12.0)
    first.set_editor_property('relative_location',u.Vector(0,0,65))
    first.set_editor_property('use_pawn_control_rotation',True)
    first.set_editor_property('field_of_view',90.0)
    first.set_editor_property('auto_activate',True)
    third.set_editor_property('relative_location',u.Vector(0,0,0))
    third.set_editor_property('use_pawn_control_rotation',False)
    third.set_editor_property('field_of_view',85.0)
    third.set_editor_property('auto_activate',False)
    L.compile_blueprint(bp)

def run():
    material=asset('M_Inmate')
    material.set_editor_property('used_with_skeletal_mesh',True)
    u.MaterialEditingLibrary.recompile_material(material)
    A.save_loaded_asset(material)
    mesh=asset('SK_InmateMixamo')
    abp=asset('ABP_InmateLocomotion')
    bp=blueprint('BP_InmateCharacter',u.Character)
    components(bp)
    graph=Graph(bp)
    graph.g.remove_nodes(graph.g.list_all_nodes())
    # These are editable Blueprint defaults, shared by every spawned character.
    for name,value,typ in [('FirstPerson','true','bool'),('WalkSpeed','220','real'),('RunSpeed','450','real')]:
        if name not in [str(n) for n in L.list_member_variable_names(bp,False)]:
            assert graph.g.add_member_variable(name,L.get_basic_type_by_name(typ),value)
    L.compile_blueprint(bp)
    begin=graph.position(L.add_event_override(bp,'ReceiveBeginPlay',u.IntPoint(0,0)))
    tick=graph.position(L.add_event_override(bp,'ReceiveTick',u.IntPoint(0,250)))
    body=graph.get('Mesh','/Script/Engine.Character')
    movement=graph.get('CharacterMovement','/Script/Engine.Character')
    fp=graph.get('FirstPersonCamera')
    tp=graph.get('ThirdPersonCamera')
    first=graph.get('FirstPerson')
    notfirst=graph.call('KismetMathLibrary.Not_PreBool')
    graph.link(first,notfirst,'A','FirstPerson')
    hide=graph.call('PrimitiveComponent.SetOwnerNoSee',bNewOwnerNoSee='true')
    graph.target(body,hide,'Mesh')
    graph.chain(begin,hide)
    forward=graph.call('Actor.GetActorForwardVector')
    right=graph.call('Actor.GetActorRightVector')
    # Obtain this pawn's local viewing controller; ignore non-local pawns.
    pc=graph.call('Pawn.GetLocalViewingPlayerController')
    valid=graph.call('KismetSystemLibrary.IsValid')
    graph.link(pc,valid,'Object')
    local=graph.call('Pawn.IsLocallyControlled')
    both=graph.call('KismetMathLibrary.BooleanAND')
    graph.link(valid,both,'A')
    graph.link(local,both,'B')
    branch=graph.position(graph.g.add_branch_node())
    graph.chain(tick,branch)
    graph.link(both,branch,'Condition')
    def key(name,just=False):
        n=graph.call('PlayerController.'+('WasInputKeyJustPressed' if just else 'IsInputKeyDown'),Key=name)
        graph.target(pc,n)
        return n
    def axis(positive,negative):
        vals=[]
        for k in (positive,negative):
            n=graph.call('KismetMathLibrary.SelectFloat',A='1',B='0')
            graph.link(key(k),n,'bPickA')
            vals.append(n)
        n=graph.call('KismetMathLibrary.Subtract_DoubleDouble')
        graph.link(vals[0],n,'A')
        graph.link(vals[1],n,'B')
        return n
    fb=axis('W','S')
    lr=axis('D','A')
    move=graph.call('Pawn.AddMovementInput')
    graph.link(forward,move,'WorldDirection')
    graph.link(fb,move,'ScaleValue')
    graph.chain(branch,move)
    strafe=graph.call('Pawn.AddMovementInput')
    graph.link(right,strafe,'WorldDirection')
    graph.link(lr,strafe,'ScaleValue')
    graph.chain(move,strafe)
    mouse=graph.call('PlayerController.GetInputMouseDelta')
    graph.target(pc,mouse)
    turn=graph.call('KismetMathLibrary.Multiply_DoubleDouble',B='.6')
    graph.link(mouse,turn,'A','DeltaX')
    look=graph.call('KismetMathLibrary.Multiply_DoubleDouble',B='-.6')
    graph.link(mouse,look,'A','DeltaY')
    yaw=graph.call('Pawn.AddControllerYawInput')
    graph.link(turn,yaw,'Val')
    graph.chain(strafe,yaw)
    pitch=graph.call('Pawn.AddControllerPitchInput')
    graph.link(look,pitch,'Val')
    graph.chain(yaw,pitch)
    sprint=graph.call('KismetMathLibrary.SelectFloat')
    graph.link(key('LeftShift'),sprint,'bPickA')
    graph.link(graph.get('RunSpeed'),sprint,'A','RunSpeed')
    graph.link(graph.get('WalkSpeed'),sprint,'B','WalkSpeed')
    maxspeed=graph.set('MaxWalkSpeed','/Script/Engine.CharacterMovementComponent')
    graph.target(movement,maxspeed,'CharacterMovement')
    graph.link(sprint,maxspeed,'MaxWalkSpeed')
    graph.chain(pitch,maxspeed)
    toggle=graph.position(graph.g.add_branch_node())
    graph.link(key('V',True),toggle,'Condition')
    graph.chain(maxspeed,toggle)
    newfirst=graph.set('FirstPerson')
    graph.link(notfirst,newfirst,'FirstPerson')
    graph.chain(toggle,newfirst)
    active1=graph.call('ActorComponent.SetActive')
    graph.target(fp,active1,'FirstPersonCamera')
    graph.link(first,active1,'bNewActive','FirstPerson')
    graph.chain(newfirst,active1)
    active3=graph.call('ActorComponent.SetActive')
    graph.target(tp,active3,'ThirdPersonCamera')
    graph.link(notfirst,active3,'bNewActive')
    graph.chain(active1,active3)
    visible=graph.call('PrimitiveComponent.SetOwnerNoSee')
    graph.target(body,visible,'Mesh')
    graph.link(first,visible,'bNewOwnerNoSee','FirstPerson')
    graph.chain(active3,visible)
    for node,name,value in graph.pending:
        assert graph.inp(node,name).set_pin_value(str(value)),(node.get_node_title(),name,value,graph.inp(node,name).get_pin_type_as_json_schema())
    L.compile_blueprint(bp)
    assert not graph.g.list_nodes_with_errors(),str(graph.g.list_nodes_with_errors())
    cdo=u.get_default_object(bp.generated_class())
    cdo.modify()
    cdo.set_editor_property('use_controller_rotation_yaw',True)
    cdo.set_editor_property('base_eye_height',65.0)
    cdo.capsule_component.set_capsule_size(34,90,False)
    cdo.character_movement.set_editor_property('max_walk_speed',220.0)
    cdo.character_movement.set_editor_property('orient_rotation_to_movement',False)
    cdo.character_movement.set_editor_property('braking_deceleration_walking',1800.0)
    cdo.mesh.set_skeletal_mesh_asset(mesh)
    cdo.mesh.set_anim_instance_class(abp.generated_class())
    cdo.mesh.set_editor_property('relative_location',u.Vector(0,0,-90))
    cdo.mesh.set_editor_property('relative_rotation',u.Rotator(pitch=0,yaw=-90,roll=0))
    cdo.mesh.set_editor_property('owner_no_see',True)
    cdo.mesh.set_editor_property('cast_hidden_shadow',True)
    cdo.mesh.set_collision_profile_name('NoCollision')
    cdo.mesh.set_editor_property('visibility_based_anim_tick_option',u.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    A.save_loaded_asset(bp)
    gm=blueprint('BP_GlistGameMode',u.GameModeBase)
    L.compile_blueprint(gm)
    gmdefault=u.get_default_object(gm.generated_class())
    gmdefault.modify()
    gmdefault.set_editor_property('default_pawn_class',bp.generated_class())
    A.save_loaded_asset(gm)
    (ROOT/'Saved/inmate_build_report.json').write_text(json.dumps({'blueprint':bp.get_path_name(),'status':str(bp.get_editor_property('status')),'nodes':len(graph.g.list_all_nodes()),'errors':[str(n) for n in graph.g.list_nodes_with_errors()],'warnings':[n.get_node_title() for n in graph.g.list_nodes_with_warnings()],'animation_blueprint':abp.get_path_name()},indent=2))
    u.log('INMATE_CHARACTER_BUILD_SUCCESS')

if __name__=='__main__':
    run()
