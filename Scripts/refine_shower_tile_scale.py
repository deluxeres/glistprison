"""Material-only live adjustment; never save or reload the owner's map."""
import unreal as u,shutil,datetime,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
backup=root/'Saved/Backups'/('shower_tile_scale_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(root/'Content/Prison/Materials/M_ShowerWalls_OwnerTiles.uasset',backup/'M_ShowerWalls_OwnerTiles.uasset')
mat=u.load_asset('/Game/Prison/Materials/M_ShowerWalls_OwnerTiles');assert mat
old='''float2 tileUV=float2((abs(N.x)>abs(N.y)?P.y:P.x)/516.0,1.0-P.z/258.0);
// Continue only plain upper rows above the source photograph; no repeated yellow bands.
if(tileUV.y<.06) tileUV.y=.06+frac((tileUV.y-.06)/.406)*.406;
if(abs(N.z)>.5) tileUV=float2(P.x/516.0,.06+frac(P.y/258.0)*.406);'''
new='''// One complete image over the room's 456 cm wall height, preserving square tiles.
float2 tileUV=float2((abs(N.x)>abs(N.y)?P.y:P.x)/912.0,1.0-P.z/456.0);
if(abs(N.z)>.5) tileUV=float2(P.x/912.0,frac(P.y/456.0));'''
count=0
for node in u.MaterialEditingLibrary.get_material_expressions(mat):
    if not isinstance(node,u.MaterialExpressionCustom):continue
    code=node.get_editor_property('code')
    if old not in code:continue
    node.set_editor_property('code',code.replace(old,new));count+=1
assert count==2,count
u.MaterialEditingLibrary.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat)
report=json.loads((root/'Saved/shower_wall_texture_report.json').read_text(encoding='utf-8'))
report.update(stripe_center_cm=212.4,vertical_repeats=1,texture_span_cm=[912,456],scale_backup=str(backup))
(root/'Saved/shower_wall_texture_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
u.log('GLIST_SHOWER_SCALE_REFINED')
