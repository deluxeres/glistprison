"""Read-only wall material coverage inventory."""
import unreal as u,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert u.EditorLoadingAndSavingUtils.load_map('/Game/Maps/PrisonLayout')
rows=[]
for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
    for c in a.get_components_by_class(u.StaticMeshComponent):
        mesh=c.static_mesh
        mats=[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]
        if any(s in (a.get_actor_label()+' '+str(mats)).lower() for s in ['wall','concrete','column','pillar','arch','guard','ceiling']):
            p,e=a.get_actor_bounds(False)
            rows.append(dict(name=a.get_name(),label=a.get_actor_label(),component=c.get_name(),mesh=mesh.get_path_name() if mesh else None,materials=mats,center=[p.x,p.y,p.z],extent=[e.x,e.y,e.z]))
codes={}
for path in ['/Game/Prison/Materials/M_000_Layout_Wall','/Game/Prison/Materials/M_CellHall_WeatheredConcrete_Expanded']:
    mat=u.load_asset(path)
    codes[path]=[str(x.get_editor_property('code')) for x in u.MaterialEditingLibrary.get_material_expressions(mat) if isinstance(x,u.MaterialExpressionCustom)]
(root/'Saved/wall_coverage_audit.json').write_text(json.dumps(dict(actors=rows,codes=codes),ensure_ascii=False,indent=2),encoding='utf-8')
