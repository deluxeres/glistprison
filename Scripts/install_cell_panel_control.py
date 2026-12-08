"""Bind the owner's existing panel; preserve every existing actor's world transform/mesh/material."""
import json
from pathlib import Path
import unreal as u

assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
root=Path(__file__).resolve().parents[1]
assert (root/'Saved/Backups/cell_control_fix/PrisonLayout_before.umap').is_file()
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
assert world
editor=u.get_editor_subsystem(u.EditorActorSubsystem)
A=u.EditorAssetLibrary
M=u.MaterialEditingLibrary
def snapshot():
    result={}
    for a in editor.get_all_level_actors():
        if isinstance(a,u.GlistCellDoorControl): continue
        p=a.get_actor_location(); r=a.get_actor_rotation(); s=a.get_actor_scale3d()
        meshes=[]
        for c in a.get_components_by_class(u.StaticMeshComponent):
            mesh=c.get_editor_property('static_mesh')
            meshes.append((mesh.get_path_name() if mesh else None,[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]))
        result[a.get_name()]={'transform':[round(float(v),4) for v in [p.x,p.y,p.z,r.pitch,r.yaw,r.roll,s.x,s.y,s.z]],'meshes':meshes}
    return result
before=snapshot()
all_actors=editor.get_all_level_actors()
panels=[a for a in all_actors if any(c.get_editor_property('static_mesh') and 'Industrial_Control_Panel_20260324' in c.get_editor_property('static_mesh').get_path_name() for c in a.get_components_by_class(u.StaticMeshComponent))]
assert len(panels)==1, [a.get_actor_label() for a in panels]
panel=panels[0]
path='/Game/Prison/Materials/M_CellPanel_Indicator'
material=u.load_asset(path) if A.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset('M_CellPanel_Indicator','/Game/Prison/Materials',u.Material,u.MaterialFactoryNew())
if not M.get_num_material_expressions(material):
    tint=M.create_material_expression(material,u.MaterialExpressionVectorParameter,-500,-100)
    tint.set_editor_property('parameter_name','Tint'); tint.set_editor_property('default_value',u.LinearColor(.015,.8,.055,1))
    glow=M.create_material_expression(material,u.MaterialExpressionScalarParameter,-500,100)
    glow.set_editor_property('parameter_name','Glow'); glow.set_editor_property('default_value',.025)
    emit=M.create_material_expression(material,u.MaterialExpressionMultiply,-200,50)
    M.connect_material_expressions(tint,'',emit,'A'); M.connect_material_expressions(glow,'',emit,'B')
    M.connect_material_property(emit,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    base=M.create_material_expression(material,u.MaterialExpressionMultiply,-200,-150); base.set_editor_property('const_b',.08)
    M.connect_material_expressions(tint,'',base,'A'); M.connect_material_property(base,'',u.MaterialProperty.MP_BASE_COLOR)
    rough=M.create_material_expression(material,u.MaterialExpressionConstant,-200,250); rough.set_editor_property('r',.22)
    M.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    M.recompile_material(material)
    assert A.save_loaded_asset(material)
control=next((a for a in all_actors if isinstance(a,u.GlistCellDoorControl)),None)
if not control:
    control=editor.spawn_actor_from_class(u.GlistCellDoorControl,panel.get_actor_location(),panel.get_actor_rotation())
    control.set_actor_label('Cell Doors | Electrical Panel Control')
    control.set_folder_path('Gameplay/Guard cell release')
control.modify()
control.set_editor_property('panel',panel)
control.set_editor_property('indicator_material',material)
control.set_actor_location(panel.get_actor_location(),False,True)
control.set_actor_rotation(panel.get_actor_rotation(),False)
control.set_actor_scale3d(u.Vector(1,1,1))
assert control.attach_to_actor(panel,'',u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,False)
center,extent=panel.get_actor_bounds(False)
frame=control.get_actor_transform()
red=frame.inverse_transform_location(u.Vector(center.x-extent.x*.285,center.y+extent.y+.25,center.z+extent.z*.585))
green=frame.inverse_transform_location(u.Vector(center.x-extent.x*.035,center.y+extent.y+.25,center.z+extent.z*.585))
red_lamp=control.get_editor_property('RedLamp')
green_lamp=control.get_editor_property('GreenLamp')
red_lamp.set_relative_location(red,False,True)
green_lamp.set_relative_location(green,False,True)
for lamp,name,color in [(red_lamp,'MI_CellPanel_Red',u.LinearColor(1,.012,.004,1)),(green_lamp,'MI_CellPanel_Green',u.LinearColor(.015,.8,.055,1))]:
    full='/Game/Prison/Materials/'+name
    instance=u.load_asset(full) if A.does_asset_exist(full) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,'/Game/Prison/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(instance,material)
    M.set_material_instance_vector_parameter_value(instance,'Tint',color)
    M.set_material_instance_scalar_parameter_value(instance,'Glow',.025)
    assert A.save_loaded_asset(instance)
    lamp.set_material(0,instance)
panel.modify()
panel.tags=list(set([str(t) for t in panel.tags]+['CellRelease.Switch']))
for a in all_actors:
    tags=[str(t) for t in a.tags]
    if 'CellRelease.Help' in tags or 'CellRelease.Status' in tags:
        a.modify()
        a.attach_to_actor(panel,'',u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,False)
        a.text_render.set_text('E  OPEN ALL CELLS' if 'CellRelease.Help' in tags else 'LOCKED')
after=snapshot()
assert before==after,'Existing transforms, meshes or materials changed'
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Maps/PrisonLayout')
report={'panel':panel.get_actor_label(),'controller':control.get_actor_label(),'preserved_existing_actors':len(before),'existing_transforms_meshes_materials_equal':True,'red_lamp':str(red),'green_lamp':str(green)}
(root/'Saved/cell_panel_install_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_CELL_PANEL_INSTALLED '+json.dumps(report,ensure_ascii=False))
# A distinct validation copy with a native functional test; source map is not saved again.
editor.spawn_actor_from_class(u.GlistCellDoorTestProbe,u.Vector(0,0,20))
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Tests/CellDoorValidation')
