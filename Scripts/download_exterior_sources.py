"""Download CC0 environment sources from Poly Haven, with recorded provenance and hashes."""
import concurrent.futures,hashlib,json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'SourceAssets/Exterior/PolyHaven';DEST.mkdir(parents=True,exist_ok=True)
HEAD={'User-Agent':'GlistPrisonEnvironment/1.0'}
def fetch(url,path):
 if path.exists():return
 path.parent.mkdir(parents=True,exist_ok=True)
 with urllib.request.urlopen(urllib.request.Request(url,headers=HEAD),timeout=120) as a,path.open('wb') as b:
  while data:=a.read(1024*1024):b.write(data)
def files(asset):
 p=DEST/asset;p.mkdir(exist_ok=True)
 meta=json.load(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/'+asset,headers=HEAD)))
 (p/'files.json').write_text(json.dumps(meta,indent=2))
 (p/'SOURCE.txt').write_text('Source: https://polyhaven.com/a/'+asset+'\nLicense: CC0 1.0 https://creativecommons.org/publicdomain/zero/1.0/\n')
 if asset in ['pine_tree_01','fir_tree_01']:
  spec=meta['blend']['1k']['blend'];todo=[(spec['url'],p/(asset+'.blend'))]+[(v['url'],p/k) for k,v in spec['include'].items()]
 elif asset in ['fir_sapling','fern_02','dry_branches_medium_01','mossy_rock','shrub_01']:
  spec=meta['gltf']['1k']['gltf'];todo=[(spec['url'],p/(asset+'.gltf'))]+[(v['url'],p/k) for k,v in spec['include'].items()]
 else:
  todo=[]
  for key in ['diff','nor_dx','rough','ao']:
   actual={'diff':'Diffuse','rough':'Rough','ao':'AO'}.get(key,key)
   if actual in meta:
    spec=meta[actual]['2k'].get('jpg') or meta[key]['2k'].get('png');todo.append((spec['url'],p/(asset+'_'+key+Path(spec['url']).suffix)))
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(lambda item:fetch(*item),todo))
 print('DOWNLOADED',asset,flush=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(files,['pine_tree_01','fir_tree_01','fir_sapling','fern_02','dry_branches_medium_01','forest_ground_04','gravel_ground_01','worn_asphalt','mossy_rock','shrub_01']))
