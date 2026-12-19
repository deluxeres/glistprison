"""Replace repeating bands with independent round pools; keep the previous materials for rollback."""
import re
import unreal as u
A,M=u.EditorAssetLibrary,u.MaterialEditingLibrary
folder='/Game/Prison/Materials/LaundryWater/'
for name in ('M_Laundry_WetFloor','M_Laundry_ShallowWater'):
    assert not A.does_asset_exist(folder+name+'_Round'),'Keep existing edited material: '+name
    mat=A.duplicate_asset(folder+name,folder+name+'_Round')
    nodes=[n for n in M.get_material_expressions(mat) if isinstance(n,u.MaterialExpressionCustom) and 'float shore=' in n.get_editor_property('code')]
    assert len(nodes)==1
    custom=nodes[0]
    pins=list(custom.get_editor_property('inputs'))
    for i in range(9):
        pin=u.CustomInput();pin.set_editor_property('input_name','Pool'+str(i));pins.append(pin)
    custom.set_editor_property('inputs',pins)
    for i in range(9):
        param=M.create_material_expression(mat,u.MaterialExpressionVectorParameter)
        param.set_editor_property('parameter_name','Pool'+str(i))
        param.set_editor_property('default_value',u.LinearColor(0,0,1,1))
        assert M.connect_material_expressions(param,'RGBA',custom,'Pool'+str(i))
    code=custom.get_editor_property('code')
    pool_code='''float shore=0;
float4 pools[9]={Pool0,Pool1,Pool2,Pool3,Pool4,Pool5,Pool6,Pool7,Pool8};
for(int i=0;i<9;i++)
{
    float2 q=(P.xy-Center.xy-pools[i].xy)/max(pools[i].zw,1);
    float angle=atan2(q.y,q.x);
    float radius=1+.025*sin(3*angle+i*1.7)+.018*sin(5*angle-i*.8);
    float distance=(radius-length(q))*min(pools[i].z,pools[i].w);
    shore=max(shore,smoothstep(EDGE_MIN,EDGE_MAX,distance));
}
'''.replace('EDGE_MIN','-12' if name.endswith('WetFloor') else '-3').replace('EDGE_MAX','10' if name.endswith('WetFloor') else '4')
    code,count=re.subn(r'float shore=.*?;',pool_code,code,count=1,flags=re.S)
    assert count==1
    code=code.replace('smoothstep(.50,.54,shore)','shore')
    custom.set_editor_property('code',code)
    M.recompile_material(mat)
    assert A.save_loaded_asset(mat)
u.log('ROUND_LAUNDRY_PUDDLES_READY')
