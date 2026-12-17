# Etape 2 : points de liaison SIFT entre cliches voisins
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
import itertools
from concurrent.futures import ProcessPoolExecutor
cv2.setNumThreads(1)
key=sys.argv[1]; m=M(key); NF=int(sys.argv[2]) if len(sys.argv)>2 else 10000
def feats(n):
    sift=cv2.SIFT_create(nfeatures=NF,contrastThreshold=0.025)
    im=m.small(n); im=cv2.createCLAHE(3.0,(8,8)).apply(im)
    k,d=sift.detectAndCompute(im,m.mask_small(n))
    if d is None: return n,np.zeros((0,2),np.float32),np.zeros((0,128),np.float32)
    d=d/(d.sum(1,keepdims=True)+1e-7); d=np.sqrt(d).astype(np.float32)
    return n,np.float32([q.pt for q in k])*m.sf,d
F={}
def match(ab):
    a,b=ab
    if len(F[a][1])<50 or len(F[b][1])<50: return ab,None,0
    fl=cv2.FlannBasedMatcher(dict(algorithm=1,trees=4),dict(checks=48))
    mm=fl.knnMatch(F[a][1],F[b][1],k=2)
    g=[x for x,y in mm if x.distance<0.75*y.distance]
    # ecarte les details fixes du film ou du scanner (inscriptions, reperes, poussieres) : memes coordonnees dans les deux cliches
    g=[x for x in g if np.abs(F[a][0][x.queryIdx]-F[b][0][x.trainIdx]).max()>12*m.sf]
    if len(g)<20: return ab,None,len(g)
    pa=np.float32([F[a][0][x.queryIdx] for x in g]); pb=np.float32([F[b][0][x.trainIdx] for x in g])
    Fm,inl=cv2.findFundamentalMat(pa,pb,cv2.FM_RANSAC,2.0*m.sf,0.999)
    if Fm is None or inl is None: return ab,None,len(g)
    inl=inl.ravel().astype(bool)
    # controle par homographie souple (terrain presque plan) pour ecarter les faux appariements alignes sur l'epipolaire
    if inl.sum()>=12:
        H,hi=cv2.findHomography(pa[inl],pb[inl],cv2.RANSAC,40.0*m.sf/4)
        if H is not None:
            ii=np.where(inl)[0]; inl[:]=False; inl[ii[hi.ravel().astype(bool)]]=True
    if inl.sum()<12: return ab,None,int(inl.sum())
    return ab,(np.array([x.queryIdx for x in g])[inl],np.array([x.trainIdx for x in g])[inl]),int(inl.sum())
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex:
        for n,p,d in ex.map(feats,m.names): F[n]=(p,d)
    print('points par cliche: mediane',np.median([len(F[n][0]) for n in F]),flush=True)
    cen={n:m.fp[n][:-1].mean(0) for n in m.names}
    cand=[(a,b) for a,b in itertools.combinations(m.names,2) if np.linalg.norm(cen[a]-cen[b])<m.nb]
    print('paires candidates',len(cand),flush=True)
    pairs={}
    with ProcessPoolExecutor(4) as ex:   # F herite par fork
        for ab,r,k in ex.map(match,cand,chunksize=8):
            if r is not None: pairs[ab]=r
    print('paires retenues',len(pairs),'points',sum(len(v[0]) for v in pairs.values()))
    deg={n:0 for n in m.names}
    for a,b in pairs: deg[a]+=1; deg[b]+=1
    print('cliches isoles',[n for n in deg if deg[n]==0])
    pickle.dump(dict(pts={n:F[n][0] for n in F},pairs=pairs),open(m.dir+'/ties.pkl','wb'))
