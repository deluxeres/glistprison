"""Bake projector aperture masks from the actual window geometry (numpy + Pillow)."""
import json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];rows=json.loads((R/'Saved/WindowFillRepair/apertures.json').read_text());out=R/'SourceAssets/WindowFill';out.mkdir(parents=True,exist_ok=True)
report=[]
for row in rows:
 size=1024;origin=np.array(row['origin']);f=np.array(row['forward']);right=np.array(row['right']);up=np.array(row['up']);tan=math.tan(math.radians(row['cone']))
 def project(v):
  v=np.asarray(v)-origin;depth=v@f
  assert np.all(depth>0)
  return np.stack([(v@up)/depth/tan*.5+.5,(v@right)/depth/tan*.5+.5],axis=-1)*size
 center=np.array(row['center']);ext=np.array(row['extent']);y=center[1]-ext[1]
 corners=[[center[0]+x*ext[0],y,center[2]+z*ext[2]] for x,z in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 image=Image.new('L',(size,size),0);draw=ImageDraw.Draw(image);draw.polygon([tuple(v) for v in project(corners)],fill=255)
 triangles=project(np.asarray(row['triangles']))
 for tri in triangles:draw.polygon([tuple(v) for v in tri],fill=0)
 image=image.resize((512,512),Image.Resampling.LANCZOS);coverage=float(np.asarray(image).mean()/255)
 assert .005<coverage<.8,(row['light'],coverage)
 image.save(out/('T_Aperture_'+row['light']+'.png'))
 report.append(dict(light=row['light'],window=row['window'],triangles=len(triangles),white_fraction=coverage))
(out/'bake_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
