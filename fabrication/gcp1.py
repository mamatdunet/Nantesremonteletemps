# Etape 3b : calage du brouillon sur la reference, par blocs, en ne comparant que les contours
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
from stageA import CFG
from scipy.spatial import cKDTree
def feat(im):
    im=cv2.GaussianBlur(im.astype(np.float32),(0,0),1.5)
    gx=cv2.Sobel(im,cv2.CV_32F,1,0); gy=cv2.Sobel(im,cv2.CV_32F,0,1)
    g=np.sqrt(gx*gx+gy*gy); g=g/(cv2.GaussianBlur(g,(0,0),40)+5.0)
    return np.clip(g,0,4)
def blockmatch(dr,rf,valid,step,T,Sr):
    fd=feat(dr); fr=feat(rf); H,W=dr.shape; out=[]
    for y in range(T+Sr,H-T-Sr,step):
        for x in range(T+Sr,W-T-Sr,step):
            if valid[y-T:y+T,x-T:x+T].mean()<0.9: continue
            t=fd[y-T:y+T,x-T:x+T]
            if t.std()<0.15: continue
            s=fr[y-T-Sr:y+T+Sr,x-T-Sr:x+T+Sr]
            r=cv2.matchTemplate(s,t,cv2.TM_CCOEFF_NORMED); _,mx,_,loc=cv2.minMaxLoc(r)
            r2=r.copy(); cv2.circle(r2,loc,12,-1,-1); m2=r2.max(); lx,ly=loc; dx=dy=0.0
            if 0<lx<r.shape[1]-1 and 0<ly<r.shape[0]-1:
                a,b,c=r[ly,lx-1],r[ly,lx],r[ly,lx+1]; dx=0.5*(a-c)/(a-2*b+c+1e-9)
                a,b,c=r[ly-1,lx],r[ly,lx],r[ly+1,lx]; dy=0.5*(a-c)/(a-2*b+c+1e-9)
            out.append((x,y,lx+dx-Sr,ly+dy-Sr,mx,m2))
    return np.array(out).reshape(-1,6)
def filt(mm,minscore=0.25,ratio=1.25,k=8,tol=6.0):
    g=mm[(mm[:,4]>minscore)&(mm[:,4]>ratio*mm[:,5])]
    for _ in range(3):
        if len(g)<=k+1: break
        t=cKDTree(g[:,:2]); d,ii=t.query(g[:,:2],k=k+1)
        med=np.median(g[ii[:,1:],2:4],axis=1); g=g[np.linalg.norm(g[:,2:4]-med,axis=1)<tol]
    return g
def refimg(c,res):
    rf=cv2.imread(f"{W}/ref/{c['ref']}.png",0); k=c['rres']/res
    return cv2.resize(rf,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) if k!=1 else rf
if __name__=='__main__':
    key=sys.argv[1]; m=M(key); c=CFG[key]; T_=int(sys.argv[2]); Sr=int(sys.argv[3]); step=int(sys.argv[4])
    dr=cv2.imread(m.dir+'/draft.png',0); idxm=np.load(m.dir+'/draft_idx.npy'); rf=refimg(c,c['res'])
    assert rf.shape==dr.shape,(rf.shape,dr.shape)
    mm=blockmatch(dr,rf,(idxm>=0).astype(np.float32),step,T_,Sr); np.save(m.dir+'/gcp_raw.npy',mm)
    g=filt(mm,tol=float(sys.argv[5]) if len(sys.argv)>5 else 6.0)
    print('blocs',len(mm),'retenus',len(g),'decalage median px',np.round(np.median(g[:,2:4],0),1),'ecart-type',np.round(g[:,2:4].std(0),1))
    print('cliches avec points:',len(set(idxm[g[:,1].astype(int),g[:,0].astype(int)].tolist())),'/',len(m.names))
    np.save(m.dir+'/gcp1.npy',g)
    vis=cv2.cvtColor(dr,cv2.COLOR_GRAY2BGR)
    for x,y,dx,dy,s,s2 in g: cv2.arrowedLine(vis,(int(x),int(y)),(int(x+dx),int(y+dy)),(0,0,255),5,tipLength=0.3)
    ys,xs=np.where(idxm>=0); k=1500/max(xs.max()-xs.min(),ys.max()-ys.min())
    cv2.imwrite(m.dir+'/gcp1_v.jpg',cv2.resize(vis[ys.min():ys.max(),xs.min():xs.max()],None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
