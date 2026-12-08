"""Legacy authoring helper. Current gameplay is owned by GlistCellDoorControl."""
import math
import unreal as u

SWITCH = 'CellRelease.Switch'
PART = 'CellRelease.Moving'
INDICATOR = 'CellRelease.Indicator'
BUTTON = 'CellRelease.Button'
STATUS = 'CellRelease.Status'
HELP = 'CellRelease.Help'
COLLISION = 'CellRelease.Collision'
INTERACT_KEY = 'E'
DURATION = 1.65
TRAVEL = -116.0
_state = None
_handle = None

def actors(world, tag):
    return u.GameplayStatics.get_all_actors_with_tag(world, tag)

def caption(is_open):
    action = 'CLOSE' if is_open else 'OPEN'
    return f'{INTERACT_KEY}   {action} ALL CELLS'

def interaction_key():
    key = u.Key()
    key.import_text(INTERACT_KEY)
    return key

def install():
    global _handle
    if _handle is None:
        _handle = u.register_slate_post_tick_callback(tick)

def uninstall():
    global _handle, _state
    if _handle is not None:
        u.unregister_slate_post_tick_callback(_handle)
        _handle = None
    _state = None

def make_state(world):
    if hasattr(u,'GlistCellDoorControl') and u.GameplayStatics.get_all_actors_of_class(world,u.GlistCellDoorControl):
        return None
    switches = actors(world, SWITCH)
    parts = actors(world, PART)
    collision = actors(world, COLLISION)
    if len(switches) != 1 or len(parts) != 84 or len(collision) != 6:
        return None
    prompts = actors(world, HELP)
    for prompt in prompts:
        prompt.text_render.set_text(caption(False))
    u.log('CELL_RELEASE_BINDING: '+INTERACT_KEY)
    return {
        'world': world, 'switch': switches[0], 'parts': [(part,part.get_actor_location()) for part in parts],
        'indicator': actors(world, INDICATOR), 'button': actors(world, BUTTON),
        'status': actors(world, STATUS), 'help': prompts,
        'entrances': [actor.get_actor_location() for actor in collision],
        'time': 0.0, 'direction': 0, 'open': False,
        'red': u.load_asset('/Game/Prison/Materials/M_CellRelease_Red'),
        'green': u.load_asset('/Game/Prison/Materials/M_CellRelease_Green'),
        'pressed': False, 'key': interaction_key(),
    }

def in_reach(state, controller, world):
    camera = u.GameplayStatics.get_player_camera_manager(world, 0)
    if not camera:
        return False
    eye = camera.get_camera_location()
    target = state['switch'].get_actor_location()
    dx,dy,dz = target.x-eye.x,target.y-eye.y,target.z-eye.z
    distance = math.sqrt(dx*dx+dy*dy+dz*dz)
    if eye.x < 1514 or not -2786 < eye.y < -2064 or not 1 < distance < 235:
        return False
    rotation=controller.get_control_rotation()
    yaw,pitch=math.radians(rotation.yaw),math.radians(rotation.pitch)
    return (dx*math.cos(yaw)*math.cos(pitch)+dy*math.sin(yaw)*math.cos(pitch)+dz*math.sin(pitch))/distance > .48

def passage_occupied(state):
    pawn = u.GameplayStatics.get_player_pawn(state['world'], 0)
    if not pawn:
        return False
    center, extent = pawn.get_actor_bounds(True)
    return any(abs(center.x-door.x) < extent.x+9 and abs(center.y-door.y) < extent.y+60
               and center.z-extent.z < 248 and center.z+extent.z > 0
               for door in state['entrances'])

def set_status(state,label,green=False):
    for led in state['indicator']:
        led.static_mesh_component.set_material(0,state['green'] if green else state['red'])
    for item in state['status']:
        item.text_render.set_text(label)
        item.text_render.set_text_render_color(u.Color(111,245,143,255) if green else u.Color(243,113,91,255))

def toggle(state):
    if state['direction']:
        return
    if state['open'] and passage_occupied(state):
        set_status(state,'KEEP CLEAR',True)
        return
    state['direction'] = -1 if state['open'] else 1
    for button in state['button']:
        pos=button.get_actor_location()
        button.set_actor_location(u.Vector(pos.x,pos.y,pos.z + (.65 if state['open'] else -.65)),False,True)
    set_status(state,'CLOSING' if state['open'] else 'OPENING')
    u.log('CELL_RELEASE_CLOSING' if state['open'] else 'CELL_RELEASE_OPENING')

def advance(state, dt):
    direction=state['direction']
    if not direction:
        return
    if direction < 0 and passage_occupied(state):
        direction=state['direction']=1
        for button in state['button']:
            pos=button.get_actor_location()
            button.set_actor_location(u.Vector(pos.x,pos.y,pos.z-.65),False,True)
        set_status(state,'KEEP CLEAR',True)
    state['time'] = max(0.0,min(DURATION,state['time']+direction*dt))
    t = state['time']/DURATION
    eased = t*t*(3-2*t)
    for door_part,pos in state['parts']:
        door_part.set_actor_location(u.Vector(pos.x,pos.y+TRAVEL*eased,pos.z),False,True)
    if t >= 1 or t <= 0:
        state['direction']=0
        state['open']=t>=1
        set_status(state,'CELLS OPEN' if state['open'] else 'LOCKED',state['open'])
        for label in state['help']:
            label.text_render.set_text(caption(state['open']))
        u.log('CELL_RELEASE_ALL_SIX_OPEN' if state['open'] else 'CELL_RELEASE_ALL_SIX_CLOSED')

def tick(dt):
    global _state
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
    if not world or not world.get_name().endswith('PrisonLayout'):
        _state=None
        return
    if _state is None or _state['world'] != world:
        _state=make_state(world)
    if _state is None:
        return
    controller=u.GameplayStatics.get_player_controller(world,0)
    if controller:
        pressed=controller.is_input_key_down(_state['key'])
        if pressed and not _state['pressed'] and in_reach(_state,controller,world):
            toggle(_state)
        _state['pressed']=pressed
    advance(_state,dt)
