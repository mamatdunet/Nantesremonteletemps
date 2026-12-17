# Etape 3 : boucle brouillon -> calage par blocs -> bloc affine contraint
# La comparaison porte sur l'intensite normalisee localement (les seuls contours echouent dans le tissu urbain dense).
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
import stageA,gcp1
def f_int(s,bg):
    def f(im):
        a=cv2.GaussianBlur(im.astype(np.float32),(0,0),s); mu=cv2.GaussianBlur(a,(0,0),bg); sd=np.sqrt(cv2.GaussianBlur((a-mu)**2,(0,0),bg))+2
        return np.clip((a-mu)/sd,-3,3)
    return f
def match(dr,idxm,rf,k,ff,T_,Sr,step,tol):
    d=cv2.resize(dr,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) if k!=1 else dr
    r=cv2.resize(rf,d.shape[::-1],interpolation=cv2.INTER_AREA) if k!=1 else rf
    v=cv2.resize((idxm>=0).astype(np.float32),d.shape[::-1],interpolation=cv2.INTER_NEAREST)
    gcp1.feat=ff; mm=gcp1.blockmatch(d,r,v,step,T_,Sr); g=gcp1.filt(mm,tol=tol)
    g=g.copy(); g[:,:4]/=k; return mm,g
if __name__=='__main__':
    key=sys.argv[1]; m=M(key); c=stageA.CFG[key]; res=c['res']; x0,y0,x1,y1=c['bbox']
    rf=gcp1.refimg(c,res); A0s=stageA.chain_init(m); gcps=None
    R=[(0.5,f_int(2,25),80,60,40,5.,30.),(0.5,f_int(2,25),80,40,40,4.,10.),(0.5,f_int(2,25),64,25,32,3.,5.),(1.0,f_int(2,25),100,30,50,4.,3.),(1.0,f_int(1.5,25),80,20,40,3.,3.)]
    for it,(k,ff,T_,Sr,step,tol,wl) in enumerate(R):
        ng=np.bincount([q[0] for q in (gcps or [])],minlength=len(m.names))
        # les cliches sans point de calage gardent la forme (echelle, rotation) donnee par le chainage
        sol=stageA.affine_block(m,ws=0.05,gcps=gcps,A0s=A0s,wl={n:(wl if ng[i]>=3 else 30.) for i,n in enumerate(m.names)},iters=6)
        dr,idxm=stageA.draft(m,sol,c['bbox'],res)
        mm,g=match(dr,idxm,rf,k,ff,T_,Sr,step,tol)
        gcps=[]
        for x,y,dx,dy,s_,s2 in g:
            i=int(idxm[min(int(y),idxm.shape[0]-1),min(int(x),idxm.shape[1]-1)])
            if i<0: continue
            G=np.array([x0+(x+.5)*res,y1-(y+.5)*res])-ORG[:2]; A=sol[i]; p=np.linalg.solve(A[:,:2],G-A[:,2])
            gcps.append((i,p,G+np.array([dx*res,-dy*res])))
        d=np.hypot(g[:,2],g[:,3])*res
        print('tour',it,'blocs',len(mm),'retenus',len(g),'decalage m: mediane',round(float(np.median(d)),1),'p90',round(float(np.percentile(d,90)),1),'cliches cales',len({q[0] for q in gcps}),'/',len(m.names),flush=True)
        ng=np.bincount([q[0] for q in gcps],minlength=len(m.names))
        A0s={n:(sol[i] if ng[i]>=3 else np.c_[A0s[n][:,:2],sol[i][:,2]]) for i,n in enumerate(m.names)}
    sol=stageA.affine_block(m,ws=0.05,gcps=gcps,A0s=A0s,wl={n:(3. if ng[i]>=3 else 30.) for i,n in enumerate(m.names)},iters=6)
    pickle.dump(dict(sol=sol,gcps=gcps),open(m.dir+'/block1.pkl','wb'))
    dr,idxm=stageA.draft(m,sol,c['bbox'],res); cv2.imwrite(m.dir+'/draft.png',dr); np.save(m.dir+'/draft_idx.npy',idxm)
    vis=cv2.cvtColor(dr,cv2.COLOR_GRAY2BGR)
    for x,y,dx,dy,s_,s2 in g: cv2.circle(vis,(int(x),int(y)),6,(0,0,255),-1)
    ys,xs=np.where(idxm>=0); kk=1500/max(xs.max()-xs.min(),ys.max()-ys.min())
    cv2.imwrite(m.dir+'/block1_v.jpg',cv2.resize(vis[ys.min():ys.max(),xs.min():xs.max()],None,fx=kk,fy=kk,interpolation=cv2.INTER_AREA))
