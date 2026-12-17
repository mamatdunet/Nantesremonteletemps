# Etape 3a : bloc affine (une transformation affine par cliche, resolue d'un coup sur les points de liaison) puis brouillon
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
from scipy.sparse import coo_matrix
def fporder(m):
    p=m.dir+'/fporder.json'
    return json.load(open(p)) if os.path.exists(p) else {n:[0,2,4,6] for n in m.names}
def chain_init(m):
    # Chaine les cliches de proche en proche par des similitudes (arbre couvrant des liaisons), puis cale chaque
    # composante connexe sur les centres des emprises IGN. Ne depend pas de l'orientation annoncee des emprises.
    import heapq
    T=pickle.load(open(m.dir+'/ties.pkl','rb')); names=m.names; idx={n:i for i,n in enumerate(names)}; fo=fporder(m)
    S={}; adj={n:[] for n in names}
    for (a,b),(ia,ib) in T['pairs'].items():
        pa=T['pts'][a][ia].astype(np.float64); pb=T['pts'][b][ib].astype(np.float64)
        Sab,inl=cv2.estimateAffinePartial2D(pb,pa,method=cv2.RANSAC,ransacReprojThreshold=6.0*m.sf)   # b -> a
        if Sab is None or inl.sum()<12: continue
        sc=np.hypot(Sab[0,0],Sab[1,0])
        if not 0.7<sc<1.4: continue
        Hba=np.vstack([Sab,[0,0,1]]); w=int(inl.sum()); S[(a,b)]=Hba; S[(b,a)]=np.linalg.inv(Hba); adj[a].append((w,b)); adj[b].append((w,a))
    A0={}; seen=set(); comps=[]
    for root in sorted(names,key=lambda n:-sum(w for w,_ in adj[n])):
        if root in seen: continue
        Tr={root:np.eye(3)}; seen.add(root); h=[(-w,root,b) for w,b in adj[root]]; heapq.heapify(h)
        while h:
            w,a,b=heapq.heappop(h)
            if b in seen: continue
            Tr[b]=Tr[a]@S[(a,b)]; seen.add(b)
            for w2,c in adj[b]:
                if c not in seen: heapq.heappush(h,(-w2,b,c))
        comps.append(Tr)
    for Tr in comps:
        ns=list(Tr)
        if len(ns)>=4:
            src=np.array([(Tr[n]@np.r_[m.corn(n).mean(0),1])[:2] for n in ns]); dst=np.array([m.fp[n][:-1].mean(0)-ORG[:2] for n in ns])
            # similitude avec retournement (y image vers le bas, y terrain vers le haut)
            srcf=src*[1,-1]; G,inl=cv2.estimateAffinePartial2D(srcf,dst,method=cv2.LMEDS)
            if G is not None:
                Gm=np.vstack([G,[0,0,1]])@np.diag([1.,-1.,1.])
                for n in ns: A0[n]=(Gm@Tr[n])[:2]
                e=np.linalg.norm(srcf@G[:,:2].T+G[:,2]-dst,axis=1); print(' composante',len(ns),'cliches, ecart aux emprises: mediane',round(float(np.median(e))),'max',round(float(e.max())),'echelle',round(float(np.hypot(G[0,0],G[1,0])),4),flush=True)
                continue
        for n in ns: A0[n]=cv2.getAffineTransform(np.float32(m.corn(n)[:3]),np.float32(m.fp[n][fo[n]][:3]-ORG[:2])).astype(float)
        print(' composante isolee',ns)
    return A0
def affine_block(m,ws=0.03,iters=8,hub=4.0,wl=30.0,gcps=None,wg=1.0,A0s=None):
    if A0s is None: A0s=chain_init(m)
    T=pickle.load(open(m.dir+'/ties.pkl','rb')); names=m.names; idx={n:i for i,n in enumerate(names)}; nc=len(names); fo=fporder(m)
    I=[];J=[];P=[];Q=[]
    for (a,b),(ia,ib) in T['pairs'].items():
        s=np.linspace(0,len(ia)-1,min(150,len(ia))).astype(int)
        I+= [idx[a]]*len(s); J+=[idx[b]]*len(s); P.append(T['pts'][a][ia[s]]); Q.append(T['pts'][b][ib[s]])
    I=np.array(I); J=np.array(J); P=np.vstack(P).astype(float)/1000; Q=np.vstack(Q).astype(float)/1000; n=len(I); w=np.ones(n)
    for it in range(iters):
        sols=[]
        for d in range(2):
            r=np.r_[np.repeat(np.arange(n),3),np.repeat(np.arange(n),3)]
            c=np.r_[(I[:,None]*3+np.arange(3)).ravel(),(J[:,None]*3+np.arange(3)).ravel()]
            v=np.r_[(np.c_[P,np.ones(n)]*w[:,None]).ravel(),(-np.c_[Q,np.ones(n)]*w[:,None]).ravel()]
            pr=[];pc=[];pv=[];prhs=[]; k=n
            for nm in names:
                i=idx[nm]; dst=m.fp[nm][fo[nm]]-ORG[:2]; cor=m.corn(nm)/1000
                A0=A0s[nm][:,:2]*1000
                cc=cor.mean(0)
                # a priori sur la partie lineaire (echelle, rotation) et, plus lache, sur la position du centre
                wi=wl[nm] if isinstance(wl,dict) else wl
                pr+=[k]; pc+=[i*3]; pv+=[wi]; prhs.append(A0[d,0]*wi); k+=1
                pr+=[k]; pc+=[i*3+1]; pv+=[wi]; prhs.append(A0[d,1]*wi); k+=1
                pr+=[k]*3; pc+=[i*3,i*3+1,i*3+2]; pv+=[cc[0]*ws,cc[1]*ws,ws]; prhs.append((A0s[nm][d,:2]@(cc*1000)+A0s[nm][d,2])*ws); k+=1
            for gi,gp_,gt in (gcps or []):   # points de calage : A_i . px = terrain
                pr+=[k]*3; pc+=[gi*3,gi*3+1,gi*3+2]; pv+=[gp_[0]/1000*wg,gp_[1]/1000*wg,wg]; prhs.append(gt[d]*wg); k+=1
            A=coo_matrix((np.r_[v,pv],(np.r_[r,pr],np.r_[c,pc])),shape=(k,nc*3)).tocsr()
            bvec=np.r_[np.zeros(n),prhs]
            x=np.linalg.solve((A.T@A).toarray(),A.T@bvec); sols.append(x.reshape(nc,3))
        sol=np.stack(sols,1)
        gp=np.einsum('nij,nj->ni',sol[I],np.c_[P,np.ones(n)]); gq=np.einsum('nij,nj->ni',sol[J],np.c_[Q,np.ones(n)])
        e=np.linalg.norm(gp-gq,axis=1); w=np.where(e>hub,np.sqrt(hub/e),1.0)
        print(' affine it',it,'mediane m',round(float(np.median(e)),2),'p90',round(float(np.percentile(e,90)),2),flush=True)
    sol[:,:,:2]/=1000
    return sol
def draft(m,sol,bbox,res):
    x0,y0,x1,y1=bbox; Wd=int((x1-x0)/res); Hd=int((y1-y0)/res)
    out=np.zeros((Hd,Wd),np.uint8); best=np.full((Hd,Wd),1e9,np.float32); idxm=np.full((Hd,Wd),-1,np.int16)
    for i,n in enumerate(m.names):
        im=m.small(n); h,w=im.shape; A=sol[i]
        H=np.eye(3); H[:2,:2]=A[:,:2]; H[:2,2]=A[:,2]+ORG[:2]
        S=np.diag([m.sf,m.sf,1.]); G=np.array([[1/res,0,-x0/res],[0,-1/res,y1/res],[0,0,1]]); Mx=G@H@S
        c=Mx@np.array([[0,0,1],[w,0,1],[w,h,1],[0,h,1]]).T; cx0=int(max(0,np.floor(c[0].min()))); cx1=int(min(Wd,np.ceil(c[0].max()))); cy0=int(max(0,np.floor(c[1].min()))); cy1=int(min(Hd,np.ceil(c[1].max())))
        if cx1<=cx0 or cy1<=cy0: continue
        Tm=np.array([[1,0,-cx0],[0,1,-cy0],[0,0,1.]])@Mx
        sz=(cx1-cx0,cy1-cy0)
        o=cv2.warpPerspective(im,Tm,sz,flags=cv2.INTER_AREA)
        mk=cv2.warpPerspective(m.mask_small(n,0.04),Tm,sz,flags=cv2.INTER_NEAREST)
        yy,xx=np.mgrid[0:h,0:w].astype(np.float32); a,b,c_,d,_,_=m.fr[n]
        nd=np.hypot((xx*m.sf-(a+b)/2),(yy*m.sf-(c_+d)/2)).astype(np.float32)
        ndw=cv2.warpPerspective(nd,Tm,sz,flags=cv2.INTER_LINEAR,borderValue=1e9)
        sub=best[cy0:cy1,cx0:cx1]; ok=(mk>0)&(ndw<sub)
        sub[ok]=ndw[ok]; out[cy0:cy1,cx0:cx1][ok]=o[ok]; idxm[cy0:cy1,cx0:cx1][ok]=i
    return out,idxm
CFG={'1923':dict(bbox=(347500,6682500,363500,6698500),res=2.0,ref='o50b',rres=1.0),
     '1947':dict(bbox=(352000,6686000,359500,6693500),res=1.0,ref='o50c',rres=0.5),
     '1965':dict(bbox=(352000,6686000,359500,6693500),res=1.0,ref='o50c',rres=0.5)}
if __name__=='__main__':
    key=sys.argv[1]; m=M(key); c=CFG[key]
    sol=affine_block(m,ws=float(sys.argv[2]) if len(sys.argv)>2 else 0.03)
    print('echelle m/px',np.round(np.percentile(np.sqrt(np.abs(np.linalg.det(sol[:,:,:2]))),[5,50,95]),4),'det<0:',int((np.linalg.det(sol[:,:,:2])<0).sum()))
    pickle.dump(sol,open(m.dir+'/stageA.pkl','wb'))
    dr,idxm=draft(m,sol,c['bbox'],c['res'])
    cv2.imwrite(m.dir+'/draft.png',dr); np.save(m.dir+'/draft_idx.npy',idxm)
    k=1500/max(dr.shape); cv2.imwrite(m.dir+'/draft_v.jpg',cv2.resize(dr,None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
