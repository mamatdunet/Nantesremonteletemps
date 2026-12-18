# Etapes 5 a 7 : redressement sur le relief, fusion et decoupage en tuiles (grille commune aux trois dates)
import sys,functools,time; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
import ortho
from concurrent.futures import ProcessPoolExecutor
cv2.setNumThreads(1)
X0,Y1=347500.,6698500.; R0=0.05; NZ=8; TS=2048     # niveau 8 = 5 cm ; niveau z = 5 cm x 2^(8-z)
CONF={'1923':dict(z=5,marg=60,band=10.,q=86,dodge=1.0,clip=(0.5,2.0)),
      '1947':dict(z=7,marg=160,margl=720,band=90.,q=86,dodge=0.5,clip=(0.75,1.35)),
      '1965':dict(z=7,marg=260,band=70.,q=86,dodge=0.5,clip=(0.75,1.35))}
key=sys.argv[1]; OUT=sys.argv[2]; m=M(key); C=CONF[key]; Fn=pickle.load(open(m.dir+'/final.pkl','rb'))
ZL=int(os.environ.get('Z',C['z'])); C['q']=int(os.environ.get('Q',C['q'])); RES=R0*2**(NZ-ZL); NAMES=Fn['names']; CAMS=Fn['cams']
FOOT={n:ortho.footprint(m,n,CAMS[n]) for n in NAMES}
def field(GX,GY):
    fx=((GX-Fn['fx0'])/Fn['cell']-0.5).astype(np.float32); fy=((Fn['fy1']-GY)/Fn['cell']-0.5).astype(np.float32)
    return cv2.remap(Fn['field'],fx,fy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
def maps(n,bx,by,step=8):
    g=TS//step+2
    gx=X0+(bx+np.arange(g)*step+0.5)*RES; gy=Y1-(by+np.arange(g)*step+0.5)*RES
    GX,GY=np.meshgrid(gx,gy); d=field(GX,GY); GX=GX-d[...,0]; GY=GY-d[...,1]     # retour dans le repere du bloc
    Z=demz(GX.ravel(),GY.ravel()); uv=ortho.cam_project(m,n,CAMS[n],np.c_[GX.ravel(),GY.ravel(),Z])
    Mx=np.float32([[step,0,0],[0,step,0]])
    return (cv2.warpAffine(uv[:,0].reshape(g,g).astype(np.float32),Mx,(TS,TS),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),
            cv2.warpAffine(uv[:,1].reshape(g,g).astype(np.float32),Mx,(TS,TS),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
@functools.lru_cache(maxsize=7)
def load(n):
    im=cv2.imread(m.src(n),cv2.IMREAD_GRAYSCALE)
    # correction d'eclairement : on divise par l'image tres floutee (vignettage, voile), avec une force et des bornes par mission
    a,b,c,d,_,_=m.fr[n]; f=32; sm=cv2.resize(im[c:d,a:b],((b-a)//f,(d-c)//f),interpolation=cv2.INTER_AREA).astype(np.float32)
    bl=cv2.GaussianBlur(sm,(0,0),sm.shape[1]*0.22,borderType=cv2.BORDER_REFLECT)
    g=np.clip((TARGET/np.maximum(bl,8))**C['dodge'],*C['clip']).astype(np.float32)
    G=np.ones((im.shape[0]//f+1,im.shape[1]//f+1),np.float32); G[c//f:c//f+g.shape[0],a//f:a//f+g.shape[1]]=g
    if ZL<7 and RES/ortho.GSDS[key]>1.3: im=cv2.GaussianBlur(im,(0,0),0.35*RES/ortho.GSDS[key])
    return im,G,f
TARGET={'1923':150.,'1947':120.,'1965':105.}[key]
def render(xy):
    x,y=xy; bx=x*TS; by=y*TS; bb=(X0+bx*RES,Y1-(by+TS)*RES,X0+(bx+TS)*RES,Y1-by*RES); L=[]
    for n in NAMES:
        f=FOOT[n]
        if not (f[:,0].max()>bb[0]-30 and f[:,0].min()<bb[2]+30 and f[:,1].max()>bb[1]-30 and f[:,1].min()<bb[3]+30): continue
        mx,my=maps(n,bx,by); a,b,c,d,_,_=m.fr[n]; mg=C['marg']
        valid=(mx>a+C.get('margl',mg))&(mx<b-mg)&(my>c+mg)&(my<d-mg)
        if not valid.any(): continue
        L.append((n,mx,my,valid,np.hypot(mx-(a+b)/2,my-(c+d)/2)))
    if not L: return x,y,None
    ndmin=np.full((TS,TS),1e9,np.float32)
    for n,mx,my,valid,nd in L: ndmin=np.where(valid,np.minimum(ndmin,nd),ndmin)
    acc=np.zeros((TS,TS),np.float32); ws=np.zeros((TS,TS),np.float32)
    for n,mx,my,valid,nd in L:
        wt=np.clip(1-(nd-ndmin)/C['band'],0,1)*valid
        if wt.max()<=0: continue
        im,G,f=load(n)
        o=cv2.remap(im,mx,my,cv2.INTER_CUBIC if RES/ortho.GSDS[key]<1.6 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        g=cv2.remap(G,mx/f,my/f,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        acc+=wt*o.astype(np.float32)*g; ws+=wt
    cov=ws>0
    if not cov.any(): return x,y,None
    out=np.zeros((TS,TS),np.uint8); out[cov]=np.clip(acc[cov]/ws[cov]+0.5,1,255).astype(np.uint8)
    return x,y,save(ZL,x,y,out,cov)
def save(z,x,y,img,cov):
    d=f'{OUT}/{z}/{x}'; os.makedirs(d,exist_ok=True)
    if cov.all(): cv2.imwrite(f'{d}/{y}.jpg',img,[cv2.IMWRITE_JPEG_QUALITY,C['q']]); return 0
    cv2.imwrite(f'{d}/{y}.webp',cv2.merge([img,img,img,(cov*255).astype(np.uint8)]),[cv2.IMWRITE_WEBP_QUALITY,C['q']]); return 1
def read(z,x,y,t):
    p=f'{OUT}/{z}/{x}/{y}'
    if t==0: return cv2.imread(p+'.jpg',0),np.full((TS,TS),255,np.uint8)
    im=cv2.imread(p+'.webp',cv2.IMREAD_UNCHANGED); return im[:,:,0],im[:,:,3]
if __name__=='__main__':
    t0=time.time(); allf=np.vstack(list(FOOT.values())); tw=TS*RES
    xs=range(int((allf[:,0].min()-X0)//tw),int((allf[:,0].max()-X0)//tw)+1); ys=range(int((Y1-allf[:,1].max())//tw),int((Y1-allf[:,1].min())//tw)+1)
    blocks=[(x,y) for x in xs for y in ys]
    if len(sys.argv)>3: lim=list(map(int,sys.argv[3].split(','))); blocks=[b for b in blocks if lim[0]<=b[0]<=lim[1] and lim[2]<=b[1]<=lim[3]]
    # 4 processus, chacun sur une bande de colonnes voisines (le cache de cliches reste utile)
    blocks.sort(); IDX={}; nb=0
    with ProcessPoolExecutor(4) as ex:
        for x,y,t in ex.map(render,blocks,chunksize=max(1,len(blocks)//16)):
            if t is not None: IDX[f'{ZL}/{x}/{y}']=t; nb+=1
            if nb and nb%50==0: print('tuiles',nb,round(time.time()-t0),'s',flush=True)
    print('rendu',nb,'tuiles',round(time.time()-t0),'s',flush=True)
    if len(sys.argv)>3: json.dump(IDX,open(f'{OUT}.z{ZL}.json','w')); sys.exit()   # rendu partiel (centre a 5 cm) : pas de pyramide
    for z in range(ZL-1,-1,-1):
        kids=[tuple(map(int,k.split('/')[1:])) for k in IDX if k.startswith(f'{z+1}/')]
        for px,py in sorted({(x//2,y//2) for x,y in kids}):
            g=np.zeros((2*TS,2*TS),np.uint8); a=np.zeros((2*TS,2*TS),np.uint8)
            for dx in (0,1):
                for dy in (0,1):
                    k=f'{z+1}/{2*px+dx}/{2*py+dy}'
                    if k in IDX:
                        im,al=read(z+1,2*px+dx,2*py+dy,IDX[k]); g[dy*TS:(dy+1)*TS,dx*TS:(dx+1)*TS]=im; a[dy*TS:(dy+1)*TS,dx*TS:(dx+1)*TS]=al
            gf=cv2.resize(g.astype(np.float32)*(a>0),(TS,TS),interpolation=cv2.INTER_AREA); af=cv2.resize((a>0).astype(np.float32),(TS,TS),interpolation=cv2.INTER_AREA)
            cov=af>0.5
            if not cov.any(): continue
            img=np.zeros((TS,TS),np.uint8); img[cov]=np.clip(gf[cov]/af[cov]+0.5,1,255); IDX[f'{z}/{px}/{py}']=save(z,px,py,img,cov)
    open(f'{OUT}.js','w').write(f'window.TILES{key}='+json.dumps(IDX,separators=(',',':'))+';')
    size=sum(os.path.getsize(os.path.join(r,f)) for r,_,fs in os.walk(OUT) for f in fs)
    print('termine',len(IDX),'tuiles',round(size/2**20),'Mio',round(time.time()-t0),'s',flush=True)
