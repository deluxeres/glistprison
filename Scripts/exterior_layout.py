"""Exterior layout in Unreal centimetres. The 20 m reservation and road exclusion share one definition."""
import math,random,struct,json
from pathlib import Path
CX,CY=-346.,-293.25
BX,BY=3178.,2536.75
RESERVE=2000.;ROAD_OFFSET=2800.;ROAD_HALF=300.;CORNER=1200.
HX,HY=BX+ROAD_OFFSET,BY+ROAD_OFFSET
SIZE,SPACING=505,150.
EXTENT=(SIZE-1)*SPACING/2
ACCESS_Y=CY-HY-ROAD_HALF

def smooth(a,b,t):
 u=max(0.,min(1.,(t-a)/(b-a)));return u*u*(3-2*u)
def access_x(y):
 t=max(0.,(ACCESS_Y-y)/30000.);return CX+3800*math.sin(t*1.6)*smooth(0,1,t)
def height(x,y):
 d=max(abs(x-CX)-BX,abs(y-CY)-BY)
 w=smooth(4100.,9500.,d)
 return -8+w*(220+260*math.sin(x/6500+.3)*math.cos(y/7200)+125*math.sin((x+y)/3300)+85*math.cos((x-2*y)/2100)+310*smooth(18000,34000,d))
def ring_distance(x,y):
 qx,qy=abs(x-CX)-(HX-CORNER),abs(y-CY)-(HY-CORNER)
 return math.hypot(max(qx,0),max(qy,0))+min(max(qx,qy),0)-CORNER

def allowed(x,y,margin):
 if ring_distance(x,y)<ROAD_HALF+margin:return False
 if y<=ACCESS_Y+900 and abs(x-access_x(y))<ROAD_HALF+margin:return False
 return True

def outline():
 p=[]
 for x,y,a in [(HX-CORNER,HY-CORNER,0),(-HX+CORNER,HY-CORNER,90),(-HX+CORNER,-HY+CORNER,180),(HX-CORNER,-HY+CORNER,270)]:
  for i in range(25):
   t=math.radians(a+i*90/24);p.append((CX+x+CORNER*math.cos(t),CY+y+CORNER*math.sin(t)))
 out=[]
 for a,b in zip(p,p[1:]+p[:1]):
  n=max(1,math.ceil(math.dist(a,b)/180))
  out.extend([(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n)])
 return out

def obj_strip(path,left,right,destination,closed=True,z=4):
 vertices=[];uv=[];faces=[];distance=0
 pp=path+[path[0]] if closed else path
 for i,p in enumerate(pp):
  before=path[(i-1)%len(path)] if closed or i else path[0]
  after=path[(i+1)%len(path)] if closed or i<len(pp)-1 else path[-1]
  dx,dy=after[0]-before[0],after[1]-before[1];l=math.hypot(dx,dy);nx,ny=-dy/l,dx/l
  if i:distance+=math.dist(pp[i-1],p)
  for k,o in enumerate([left,right]):
   x,y=p[0]+nx*o,p[1]+ny*o;vertices.append((x,y,height(x,y)+z));uv.append((distance/500,k*abs(right-left)/500))
  if i:
   a=(i-1)*2;faces.extend([(a,a+1,a+3),(a,a+3,a+2)])
 with Path(destination).open('w') as f:
  # OBJ is metres for the legacy importer with explicit scale=100.
  for v in vertices:f.write('v %.6f %.6f %.6f\n'%tuple(c/100 for c in v))
  for t in uv:f.write('vt %.6f %.6f\n'%t)
  for face in faces:f.write('f '+' '.join(str(v+1)+'/'+str(v+1) for v in face)+'\n')

def generate(root):
 root=Path(root);root.mkdir(parents=True,exist_ok=True)
 vals=[max(0,min(65535,round(32768+height(CX-EXTENT+x*SPACING,CY-EXTENT+y*SPACING)*128/100))) for y in range(SIZE) for x in range(SIZE)]
 (root/'Terrain.r16').write_bytes(struct.pack('<'+'H'*len(vals),*vals))
 ring=outline();access=[(access_x(ACCESS_Y-t),ACCESS_Y-t) for t in range(0,31001,150)]
 for label,p,closed in [('Ring',ring,True),('Access',access,False)]:
  obj_strip(p,ROAD_HALF,-ROAD_HALF,root/(label+'Road.obj'),closed)
  obj_strip(p,ROAD_HALF+140,ROAD_HALF,root/(label+'ShoulderA.obj'),closed,z=2)
  obj_strip(p,-ROAD_HALF,-ROAD_HALF-140,root/(label+'ShoulderB.obj'),closed,z=2)
 rng=random.Random(274981);groups={}
 specs=[('Trees',750,.84,1000, .72,1.22),('Saplings',1050,.43,650,.55,1.2),('Ferns',720,.32,380,.7,1.3),('Grass',450,.48,230,.65,1.4),('Rocks',1600,.26,450,.22,.85),('Branches',1350,.23,400,.7,1.3)]
 for label,step,chance,margin,lo,hi in specs:
  pts=[]
  for ix in range(int(-EXTENT+1800),int(EXTENT-1800),step):
   for iy in range(int(-EXTENT+1800),int(EXTENT-1800),step):
    x=CX+ix+rng.uniform(-.32,.32)*step;y=CY+iy+rng.uniform(-.32,.32)*step
    if not allowed(x,y,margin) or rng.random()>chance:continue
    scale=rng.uniform(lo,hi);pts.append([x,y,height(x,y)-2,rng.uniform(0,360),scale,scale,scale*rng.uniform(.9,1.12),rng.randrange(2**30)])
  if label=='Trees':
   groups['TreesNear']=[p for p in pts if math.hypot(p[0]-CX,p[1]-CY)<14000]
   groups['TreesFar']=[p for p in pts if math.hypot(p[0]-CX,p[1]-CY)>=14000]
  else:groups[label]=pts
 groups['Shrubs']=shrub_points()
 (root/'forest_points.json').write_text(json.dumps(groups,separators=(',',':')))
 (root/'layout.json').write_text(json.dumps(dict(building_bounds=[CX-BX,CY-BY,CX+BX,CY+BY],reservation_m=20,road_width_m=6,terrain_m=EXTENT*.02,counts={k:len(v) for k,v in groups.items()}),indent=2))
 return groups
def shrub_points():
 rng=random.Random(74182);pp=[]
 for ix in range(-35000,35000,1300):
  for iy in range(-35000,35000,1300):
   x=CX+ix+rng.uniform(-400,400);y=CY+iy+rng.uniform(-400,400)
   if not allowed(x,y,500) or rng.random()>.43:continue
   s=rng.uniform(.65,1.3);pp.append([x,y,height(x,y)-2,rng.uniform(0,360),s,s,s*rng.uniform(.85,1.1),rng.randrange(2**30)])
 return pp
if __name__=='__main__':generate(Path(__file__).resolve().parents[1]/'SourceAssets/Exterior/Layout')
