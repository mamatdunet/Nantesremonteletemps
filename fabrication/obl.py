# Photos obliques IGN sur le centre de Nantes : recensement, telechargement, vignettes
import json,os,subprocess,numpy as np,cv2,sys
from concurrent.futures import ThreadPoolExecutor
W='/tmp/claude-0/s/012472654314/scratchpad/w'
D=json.load(open(W+'/obl.json'))['features']; items=[]
for d in D:
    ds=d['properties']['dataset_identifier']
    o=f'{W}/obl/{ds}.json'
    if not os.path.exists(o):
        subprocess.run(['curl','-sS','-m','120','-G','https://data.geopf.fr/wfs/ows','--data-urlencode','SERVICE=WFS','--data-urlencode','VERSION=2.0.0','--data-urlencode','REQUEST=GetFeature','--data-urlencode','TYPENAMES=pva:image','--data-urlencode','COUNT=3000','--data-urlencode','OUTPUTFORMAT=application/json','--data-urlencode','SRSNAME=EPSG:2154','--data-urlencode',f"CQL_FILTER=dataset_identifier='{ds}'",'-o',o])
    for f in json.load(open(o))['features']:
        c=np.array(f['geometry']['coordinates'][0]).mean(0)
        if abs(c[0]-355300)<2600 and abs(c[1]-6689300)<2200:
            p=f['properties']; items.append(dict(ds=ds,id=p['image_identifier'],date=p['date_cliche'][:10],x=float(c[0]),y=float(c[1]),ori=p['orientation'],idta=d['properties']['dataset_idta']))
print(len(items),'obliques sur le centre')
def go(it):
    o=f"{W}/obl/{it['id']}.tif"
    if not os.path.exists(o):
        r=subprocess.run(['curl','-sS','-f','-m','300','-o',o+'.p',f"https://data.geopf.fr/telechargement/download/pva/{it['ds']}/{it['id']}.tif"])
        if r.returncode: return
        os.rename(o+'.p',o)
    im=cv2.imread(o,0)
    if im is None: return
    k=1800/max(im.shape); cv2.imwrite(f"{W}/obl/{it['id']}.jpg",cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,84]); it['w'],it['h']=im.shape[1],im.shape[0]
with ThreadPoolExecutor(3) as ex: list(ex.map(go,items))
items=[i for i in items if 'w' in i]; json.dump(items,open(W+'/obl/items.json','w'),indent=0)
# planches contact
for s in range(0,len(items),20):
    cells=[]
    for it in items[s:s+20]:
        im=cv2.imread(f"{W}/obl/{it['id']}.jpg",0); k=380/max(im.shape); t=cv2.resize(im,None,fx=k,fy=k); c=np.zeros((400,380),np.uint8); c[:t.shape[0],:t.shape[1]]=t
        cv2.putText(c,f"{items.index(it)} {it['date'][:4]}",(4,395),cv2.FONT_HERSHEY_SIMPLEX,0.6,255,2); cells.append(c)
    while len(cells)%5: cells.append(np.zeros((400,380),np.uint8))
    cv2.imwrite(f'{W}/obl/planche{s//20}.jpg',np.vstack([np.hstack(cells[r:r+5]) for r in range(0,len(cells),5)]))
print('ok',len(items))
