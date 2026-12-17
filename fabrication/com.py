# Parametres communs aux trois missions de Nantes
import os,sys,json,pickle,numpy as np,cv2
W='/tmp/claude-0/s/012472654314/scratchpad/w'
MIS={ # dossier WFS, facteur de reduction, focale (mm), pas du scan (mm), rayon de voisinage (m)
 '1923':dict(ds='1223-0801',sf=2,fmm=260.0,pix=0.0355,nb=2600.),
 '1947':dict(ds='1223-0881',sf=4,fmm=300.0,pix=0.02117,nb=420.),
 '1965':dict(ds='93PHQ3331',sf=4,fmm=152.0,pix=0.02117,nb=620.),
}
ORG=np.array([355500.,6689500.,0.])
DEM=np.load(W+'/ref/dem.npy'); DX0,DY1=347500.,6698500.
def demz(X,Y):
    X=np.asarray(X,float); Y=np.asarray(Y,float)
    r=np.clip((DY1-Y)/5.0-0.5,0,DEM.shape[0]-1.001); c=np.clip((X-DX0)/5.0-0.5,0,DEM.shape[1]-1.001)
    r0=r.astype(int); c0=c.astype(int); fr=r-r0; fc=c-c0
    return DEM[r0,c0]*(1-fr)*(1-fc)+DEM[r0,c0+1]*(1-fr)*fc+DEM[r0+1,c0]*fr*(1-fc)+DEM[r0+1,c0+1]*fr*fc
class M:
    def __init__(s,key):
        s.key=key; c=MIS[key]; s.__dict__.update(c); s.dir=f'{W}/m{key}'; os.makedirs(s.dir+'/small',exist_ok=True)
        fs=json.load(open(f'{W}/im_{s.ds}.json'))['features']
        s.fp={f['properties']['image_identifier'].split('_')[-1]:np.array(f['geometry']['coordinates'][0]) for f in fs}
        s.names=sorted(s.fp); s.fpx=s.fmm/s.pix
        p=s.dir+'/frames.json'
        s.fr=json.load(open(p)) if os.path.exists(p) else {}
    def src(s,n): return f'{W}/dl/{s.ds}/{n}.tif'
    def small(s,n): return cv2.imread(f'{s.dir}/small/{n}.png',0)
    def K(s,n):
        a,b,c,d,w,h=s.fr[n]; return np.array([[s.fpx,0,(a+b)/2],[0,s.fpx,(c+d)/2],[0,0,1.]])
    def corn(s,n):
        a,b,c,d,w,h=s.fr[n]; return np.float64([[a,c],[b,c],[b,d],[a,d]])
    def mask_small(s,n,marg=0.03):
        a,b,c,d,w,h=s.fr[n]; f=s.sf; m=np.zeros((h//f,w//f),np.uint8); mx=(b-a)*marg; my=(d-c)*marg
        m[int((c+my)/f):int((d-my)/f),int((a+mx)/f):int((b-mx)/f)]=255; return m
def rodrigues_project(cam,X,fpx,cx,cy):
    th=np.linalg.norm(cam[:,:3],axis=1,keepdims=True)+1e-12; k=cam[:,:3]/th; d=X-cam[:,3:6]
    c=np.cos(th); s=np.sin(th)
    xr=d*c+np.cross(k,d)*s+k*(np.sum(k*d,1,keepdims=True))*(1-c)
    return np.c_[cx+fpx*xr[:,0]/xr[:,2],cy+fpx*xr[:,1]/xr[:,2]]
