# Donnees d'appui IGN : orthophotos de reference et modele de terrain, par dalles WMS
import os,sys,subprocess,numpy as np,cv2
from concurrent.futures import ThreadPoolExecutor
W='/tmp/claude-0/s/012472654314/scratchpad/w'
def grab(layer,x0,y0,x1,y1,res,name,fmt='image/jpeg',ts=2000):
    w=int(round((x1-x0)/res)); h=int(round((y1-y0)/res)); ext='jpg' if 'jpeg' in fmt else ('png' if 'png' in fmt else 'tif')
    os.makedirs(f'{W}/ref/{name}',exist_ok=True); jobs=[]
    for r in range(0,h,ts):
        for c in range(0,w,ts):
            tw=min(ts,w-c); th=min(ts,h-r)
            bx0=x0+c*res; by1=y1-r*res; bx1=bx0+tw*res; by0=by1-th*res
            u=f"https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS={layer}&STYLES=&CRS=EPSG:2154&BBOX={bx0},{by0},{bx1},{by1}&WIDTH={tw}&HEIGHT={th}&FORMAT={fmt}"
            jobs.append((u,f'{W}/ref/{name}/{r}_{c}.{ext}',r,c,tw,th))
    def go(j):
        if os.path.exists(j[1]) and os.path.getsize(j[1])>500: return
        for k in range(5):
            if subprocess.run(['curl','-sS','-f','-m','180','-o',j[1]+'.p',j[0]]).returncode==0: os.rename(j[1]+'.p',j[1]); return
        print('FAIL',j[0],flush=True)
    with ThreadPoolExecutor(4) as ex: list(ex.map(go,jobs))
    if ext in('jpg','png'):
        out=np.zeros((h,w),np.uint8)
        for u,p,r,c,tw,th in jobs:
            im=cv2.imread(p,0); out[r:r+th,c:c+tw]=im
        cv2.imwrite(f'{W}/ref/{name}.png',out)
    else:
        out=np.zeros((h,w),np.float32)
        for u,p,r,c,tw,th in jobs:
            im=cv2.imread(p,cv2.IMREAD_UNCHANGED)
            if im is None or im.shape!=(th,tw): im=np.frombuffer(open(p,'rb').read()[-tw*th*4:],'<f4').reshape(th,tw)
            out[r:r+th,c:c+tw]=im
        np.save(f'{W}/ref/{name}.npy',out)
    print(name,out.shape,out.mean(),flush=True)
# emprise large (mission 1923) et emprise centre (1947, 1965)
BIG=(347500,6682500,363500,6698500); CEN=(352000,6686000,359500,6693500)
#grab('ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES',*BIG,5.0,'dem','image/geotiff',1600)
grab('ORTHOIMAGERY.ORTHOPHOTOS.1950-1965',*CEN,0.5,'o50c','image/png')
grab('ORTHOIMAGERY.ORTHOPHOTOS.1950-1965',*BIG,1.0,'o50b','image/png')
grab('ORTHOIMAGERY.ORTHOPHOTOS',*CEN,0.5,'onowc')
