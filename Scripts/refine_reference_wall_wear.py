"""Refine only the new wall material's paint wear in the open editor."""
import unreal as u,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wall_finish import noise
mat=u.load_asset('/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded')
for n in u.MaterialEditingLibrary.get_material_expressions(mat):
    if not isinstance(n,u.MaterialExpressionCustom):continue
    code=n.get_editor_property('code')
    if 'float3 charcoal=' not in code:continue
    code=code.replace('uv/1.6','uv/5.5').replace('float3(.052,.058,.061)','float3(.065,.071,.074)').replace('smoothstep(.58,.82,chips)*lerp(.28,.65,macro)','smoothstep(.68,.88,chips)*lerp(.25,.68,macro)').replace('float3(.43,.265,.042)','float3(.34,.205,.032)')
    code=code.replace('float paintLoss=saturate(smoothstep(.57,.84,chips)*.85+smoothstep(.80,.96,grain)*.35);',noise('paintchip','uv/1.0')+'float paintLoss=saturate(smoothstep(.65,.71,paintchip+grain*.10)*.92);')
    code=code.replace('smoothstep(.68,.88,chips)*lerp(.25,.68,macro)','smoothstep(.64,.67,chips+grain*.12)*smoothstep(.48,.65,macro)*.85')
    n.set_editor_property('code',code)
u.MaterialEditingLibrary.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat)
u.log('GLIST_REFERENCE_WEAR_REFINED')
