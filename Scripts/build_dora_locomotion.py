"""Build Dora's updated idle/walk/run blend; no map changes."""
import json
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[1]
report=json.loads((root/'Saved/dora_motions_v2.json').read_text())
result=u.GlistLocomotionBuilder.build_dora_locomotion(u.load_asset(report['mesh']),u.load_asset(report['idle']),u.load_asset(report['walk']),u.load_asset(report['run']),'/Game/Prison/Characters/DoraPlayable/LocomotionV2/Generated')
assert result.startswith('SUCCESS'),result
u.log('DORA_LOCOMOTION_READY '+result)
