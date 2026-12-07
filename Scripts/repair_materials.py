import sys,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import import_layout as m
try:
    m.REBUILD_MATERIALS=True
    for surface in m.data['materials']:m.make_material(surface)
    m.u.EditorLoadingAndSavingUtils.save_dirty_packages(False,True)
    m.log('MATERIALS_REPAIRED')
except Exception:
    (m.ROOT/'SourceAssets/material_error.txt').write_text(traceback.format_exc())
    raise
