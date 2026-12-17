# Etape 4 : compensation par faisceaux (Levenberg-Marquardt, complement de Schur), reprise de laferriere99 et generalisee
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
import time
from scipy.sparse import lil_matrix,csr_matrix,diags,bsr_matrix
from scipy.optimize._numdiff import approx_derivative,group_columns
def build_tracks(T,names,maxper=100,seed=0):
    rng=np.random.default_rng(seed); par={}; ok=set(names)
    def find(x):
        while par.setdefault(x,x)!=x:
            par[x]=par[par[x]]; x=par[x]
        return x
    for (a,b),(ia,ib) in T['pairs'].items():
        if a not in ok or b not in ok: continue
        sel=rng.permutation(len(ia))[:maxper]
        for i,j in zip(ia[sel],ib[sel]): par[find((a,int(i)))]=find((b,int(j)))
    tr={}
    for x in list(par): tr.setdefault(find(x),[]).append(x)
    return [t for t in tr.values() if len(t)>=2 and len({x[0] for x in t})==len(t)]
def run(m,names,cam0,gcps=None,prior_w=0.0,zprior_w=0.0,gcp_w=1.0,zw=0.3,gcp_hub=45.0,stages=((60.,25),(10.,25),(3.,50)),verbose=1,maxper=100):
    T=pickle.load(open(m.dir+'/ties.pkl','rb')); idx={n:i for i,n in enumerate(names)}; nc=len(names)
    cams=cam0.copy(); cprior=cam0[:,3:6].copy(); fpx=m.fpx
    CXY=np.array([[m.K(n)[0,2],m.K(n)[1,2]] for n in names])
    tracks=build_tracks(T,names,maxper)
    ci=[];pi=[];uv=[]
    for t,tr in enumerate(tracks):
        for (n,k) in tr: ci.append(idx[n]); pi.append(t); uv.append(T['pts'][n][k])
    ci=np.array(ci); pi=np.array(pi); uv=np.array(uv,float); nt=len(tracks)
    def proj(cm,cidx,X): return rodrigues_project(cm[cidx],X,fpx,CXY[cidx,0],CXY[cidx,1])
    # point 3D initial : rayon de la premiere observation, pose sur le relief
    X=np.zeros((nt,3)); first={}
    for o,p in enumerate(pi): first.setdefault(p,o)
    for p,o in first.items():
        c=cams[ci[o]]; Rm=cv2.Rodrigues(c[:3])[0]; ray=Rm.T@np.array([(uv[o,0]-CXY[ci[o],0])/fpx,(uv[o,1]-CXY[ci[o],1])/fpx,1.]); z0=20.0
        for _ in range(3):
            s=(z0-c[5])/ray[2]; P=c[3:6]+s*ray; z0=float(demz(P[0]+ORG[0],P[1]+ORG[1]))
        X[p]=P
    ng=0
    if gcps:
        gcps=[g for g in gcps if g[0] in idx]
        g_ci=np.array([idx[g[0]] for g in gcps]); g_uv=np.array([g[1] for g in gcps],float); g_X=np.array([g[2] for g in gcps],float)-ORG; ng=len(gcps)
    def fun(p):
        cm=p[:nc*6].reshape(nc,6); Xp=p[nc*6:].reshape(nt,3)
        r=[(proj(cm,ci,Xp[pi])-uv).ravel()]
        if ng: r.append(((proj(cm,g_ci,g_X)-g_uv)*gcp_w).ravel())
        r.append(((cm[:,3:6]-cprior)*np.array([prior_w,prior_w,zprior_w])).ravel())
        r.append((Xp[:,2]-demz(Xp[:,0]+ORG[0],Xp[:,1]+ORG[1]))*zw)
        return np.concatenate(r)
    mrows=len(ci)*2+ng*2+nc*3+nt
    A=lil_matrix((mrows,nc*6+nt*3),dtype=int); o=np.arange(len(ci))
    for s in range(6): A[2*o,ci*6+s]=1; A[2*o+1,ci*6+s]=1
    for s in range(3): A[2*o,nc*6+pi*3+s]=1; A[2*o+1,nc*6+pi*3+s]=1
    b=len(ci)*2
    if ng:
        o=np.arange(ng)
        for s in range(6): A[b+2*o,g_ci*6+s]=1; A[b+2*o+1,g_ci*6+s]=1
        b+=ng*2
    for i in range(nc):
        for s in range(3): A[b+i*3+s,i*6+3+s]=1
    b+=nc*3; o=np.arange(nt)
    for s_ in range(3): A[b+o,nc*6+o*3+s_]=1
    p=np.r_[cams.ravel(),X.ravel()]; r=fun(p); nti=len(ci)*2; nrep=nti+ng*2
    if verbose: print('traces',nt,'obs',len(ci),'calage',ng,'rms initial px',round(float(np.sqrt(np.mean(r[:nti]**2))),1),flush=True)
    t0=time.time(); As=csr_matrix(A); groups=group_columns(As)
    def wts(r,fs):
        w=np.ones_like(r); e=np.abs(r[:nti]); w[:nti]=np.where(e>fs,np.sqrt(fs/np.maximum(e,1e-9)),1.0)
        if ng:
            fg=gcp_hub*gcp_w; e=np.abs(r[nti:nrep]); w[nti:nrep]=np.where(e>fg,np.sqrt(fg/np.maximum(e,1e-9)),1.0)
        fz=5.0*zw; e=np.abs(r[-nt:]); w[-nt:]=np.where(e>fz,np.sqrt(fz/np.maximum(e,1e-9)),1.0)
        return w
    lam=1e-3
    for fs,nit in stages:
        r=fun(p); w=wts(r,fs); cost=np.sum((w*r)**2)
        for it in range(nit):
            J=csr_matrix(approx_derivative(fun,p,rel_step=1e-6,f0=r,sparsity=(As,groups)))
            Jw=(diags(w)@J).tocsc(); Jc=Jw[:,:nc*6]; Jp=Jw[:,nc*6:]; rw=w*r
            gc=Jc.T@rw; gp=Jp.T@rw
            Hcc=(Jc.T@Jc).toarray(); Hcp=(Jc.T@Jp).tocsr(); Hpp=(Jp.T@Jp).tocsr()
            B=np.zeros((nt,3,3))
            for i_ in range(3):
                for j_ in range(3): B[:,i_,j_]=np.asarray(Hpp[np.arange(nt)*3+i_,np.arange(nt)*3+j_]).ravel()
            ok_=False
            for _ in range(8):
                Bl=B.copy(); ii=np.arange(3); Bl[:,ii,ii]=Bl[:,ii,ii]*(1+lam)+1e-9
                Bis=bsr_matrix((np.linalg.inv(Bl),np.arange(nt),np.arange(nt+1)),shape=(nt*3,nt*3)).tocsr()
                T_=Hcp@Bis; S=Hcc+np.diag(lam*Hcc.diagonal()+1e-9)-(T_@Hcp.T).toarray()
                try: dc=np.linalg.solve(S,-gc+T_@gp)
                except np.linalg.LinAlgError: lam*=8; continue
                dp=Bis@(-gp-Hcp.T@dc); pn=p+np.r_[dc,dp]; rn=fun(pn); cn=np.sum((w*rn)**2)
                if np.isfinite(cn) and cn<cost: lam=max(lam/5,1e-7); ok_=True; break
                lam*=8
            if not ok_: break
            dec=(cost-cn)/cost; p=pn; r=rn; w=wts(r,fs); cost=np.sum((w*r)**2)
            if dec<1e-5: break
        e_=np.linalg.norm(r[:nti].reshape(-1,2),axis=1)
        if verbose: print(' palier',fs,'it',it,'mediane',round(float(np.median(e_)),2),'p90',round(float(np.percentile(e_,90)),2),round(time.time()-t0),'s',flush=True)
    e=np.linalg.norm(r[:nti].reshape(-1,2),axis=1); eg=None
    if ng:
        eg=np.linalg.norm(r[nti:nrep].reshape(-1,2),axis=1)/gcp_w
        if verbose: print(' calage px: mediane',round(float(np.median(eg)),1),'p90',round(float(np.percentile(eg,90)),1),flush=True)
    cm=p[:nc*6].reshape(nc,6); Xp=p[nc*6:].reshape(nt,3)
    # erreur de liaison par cliche
    pe={n:float(np.median(e[ci==i])) if (ci==i).any() else np.nan for n,i in idx.items()}
    return dict(names=list(names),cams=cm,X=Xp+ORG,tie_err=e,gcp_err=eg,gcps=gcps,cam_tie=pe)
def cam_from_grid(m,n,ground_of_px):
    # camera par resection sur une grille de points image -> terrain
    a,b,c,d,_,_=m.fr[n]; qx,qy=np.meshgrid(np.linspace(a,b,5),np.linspace(c,d,5)); px=np.c_[qx.ravel(),qy.ravel()]
    gr=ground_of_px(px); z=np.full(len(gr),float(np.mean(demz(gr[:,0],gr[:,1]))))
    ok,rv,tv=cv2.solvePnP(np.c_[gr-ORG[:2],z],px,m.K(n),None,flags=cv2.SOLVEPNP_ITERATIVE)
    Rm=cv2.Rodrigues(rv)[0]; C=-Rm.T@tv.ravel()
    pr=cv2.projectPoints(np.c_[gr-ORG[:2],z],rv,tv,m.K(n),None)[0].reshape(-1,2)
    return np.r_[rv.ravel(),C],float(np.abs(pr-px).max())
