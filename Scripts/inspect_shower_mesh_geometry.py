import trimesh,numpy as np,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parents[1]
m=trimesh.load(root/'Saved/ShowerMesh/OriginalStall.obj',force='mesh',process=False)
a=m.copy();a.merge_vertices()
cc=sorted(a.split(only_watertight=False),key=lambda c:len(c.faces),reverse=True)
print([(len(c.faces),c.bounds.round(2).tolist()) for c in cc[:30]])
fig,axes=plt.subplots(1,3,figsize=(15,7))
for ax,(i,j) in zip(axes,[(0,1),(2,1),(0,2)]):
    for k,c in enumerate(cc[:20]):ax.scatter(c.vertices[:,i],c.vertices[:,j],s=2,label=str(k))
    ax.set_aspect('equal');ax.set_xlabel('XYZ'[i]);ax.set_ylabel('XYZ'[j]);ax.grid()
fig.savefig(root/'Saved/ShowerMesh/geometry.png',dpi=150)
