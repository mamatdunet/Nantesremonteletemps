# Etape 4 ter : choix des cliches retenus et champ de correction residuelle (ecart lisse entre le bloc compense et la reference)
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
key=sys.argv[1]; m=M(key); O=pickle.load(open(m.dir+'/ba2.pkl','rb')); G=pickle.load(open(m.dir+'/gcp3.pkl','rb')); T=pickle.load(open(m.dir+'/ties.pkl','rb'))
MING=int(sys.argv[2]) if len(sys.argv)>2 else 6; CELL=float(sys.argv[3]) if len(sys.argv)>3 else 100.
cnt={}
for g in G: cnt[g[0]]=cnt.get(g[0],0)+1
inc={n for n in O['names'] if cnt.get(n,0)>=MING}; n0=len(inc)
# on rattrape les cliches bien lies a des cliches retenus (au moins deux voisins, ou un voisin avec beaucoup de points)
for _ in range(3):
    add=set()
    for n in O['names']:
        if n in inc: continue
        nb=[(b if a==n else a,len(v[0])) for (a,b),v in T['pairs'].items() if n in (a,b)]
        good=[w for q,w in nb if q in inc and w>=40]
        if (len(good)>=2 or (good and max(good)>=200)) and O['cam_tie'].get(n,9)<4: add.add(n)
    if not add: break
    inc|=add
print(key,'retenus',len(inc),'/',len(O['names']),'dont',n0,'cales directement; ecartes:',sorted(set(O['names'])-inc))
# champ de correction : mediane des ecarts par cellule, lissee
P=np.array([[g[2][0]-g[3],g[2][1]-g[4],g[3],g[4]] for g in G if g[0] in inc])   # position (dans le bloc), decalage vers la reference
x0,y0=np.floor(P[:,:2].min(0)/CELL)*CELL-2*CELL; x1,y1=np.ceil(P[:,:2].max(0)/CELL)*CELL+2*CELL
nx=int((x1-x0)/CELL); ny=int((y1-y0)/CELL); F=np.zeros((ny,nx,2),np.float32); Wt=np.zeros((ny,nx),np.float32)
ix=((P[:,0]-x0)/CELL).astype(int); iy=((y1-P[:,1])/CELL).astype(int)
for j in range(ny):
    for i in range(nx):
        s=(ix==i)&(iy==j)
        if s.sum()>=3: F[j,i]=np.median(P[s,2:4],0); Wt[j,i]=min(s.sum(),20)
num=cv2.GaussianBlur(F*Wt[...,None],(0,0),1.5); den=cv2.GaussianBlur(Wt,(0,0),1.5)
Fs=num/np.maximum(den,1e-3)[...,None]; Fs*=np.clip(den/0.5,0,1)[...,None]
mag=np.hypot(Fs[...,0],Fs[...,1])[den>0.5]
print(' champ',F.shape,'norme m: mediane',round(float(np.median(mag)),2),'p90',round(float(np.percentile(mag,90)),2),'max',round(float(mag.max()),2))
res=np.array([np.hypot(g[3],g[4]) for g in G if g[0] in inc]); print(' ecart brut aux points m: mediane',round(float(np.median(res)),2),'p90',round(float(np.percentile(res,90)),2))
# ecart apres correction
fx=(P[:,0]-x0)/CELL-0.5; fy=(y1-P[:,1])/CELL-0.5
c=np.vstack([cv2.remap(Fs,fx[i:i+20000].astype(np.float32)[None],fy[i:i+20000].astype(np.float32)[None],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)[0] for i in range(0,len(fx),20000)])
r2=np.linalg.norm(P[:,2:4]-c,axis=1); print(' ecart apres correction m: mediane',round(float(np.median(r2)),2),'p90',round(float(np.percentile(r2,90)),2))
idx={n:i for i,n in enumerate(O['names'])}
pickle.dump(dict(names=sorted(inc),cams={n:O['cams'][idx[n]] for n in inc},field=Fs,fx0=x0,fy1=y1,cell=CELL,ngcp=cnt,tie=O['cam_tie']),open(m.dir+'/final.pkl','wb'))
