# Accrochage global du brouillon sur la reference par SIFT (insensible a l'echelle et a la rotation), par paves
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
import stageA,gcp1
def sift_tiles(dr,rf,valid,ts=800,pad=400):
    sift=cv2.SIFT_create(nfeatures=6000,contrastThreshold=0.02); cl=cv2.createCLAHE(3.0,(8,8)); out=[]
    H,W=dr.shape
    for y in range(0,H,ts//2):
        for x in range(0,W,ts//2):
            if valid[y:y+ts,x:x+ts].mean()<0.3: continue
            a=cl.apply(dr[y:y+ts,x:x+ts]); ry0=max(0,y-pad); rx0=max(0,x-pad); b=cl.apply(rf[ry0:y+ts+pad,rx0:x+ts+pad])
            ka,da=sift.detectAndCompute(a,(valid[y:y+ts,x:x+ts]>0).astype(np.uint8)*255); kb,db=sift.detectAndCompute(b,None)
            if da is None or db is None or len(ka)<30 or len(kb)<30: continue
            mm=cv2.BFMatcher().knnMatch(da,db,k=2); g=[p for p,q in mm if p.distance<0.8*q.distance]
            if len(g)<8: continue
            pa=np.float32([ka[p.queryIdx].pt for p in g])+[x,y]; pb=np.float32([kb[p.trainIdx].pt for p in g])+[rx0,ry0]
            S,inl=cv2.estimateAffinePartial2D(pa,pb,method=cv2.RANSAC,ransacReprojThreshold=4.0)
            if S is None or inl.sum()<8: continue
            sc=np.hypot(S[0,0],S[1,0]); rot=np.degrees(np.arctan2(S[1,0],S[0,0]))
            if not (0.6<sc<1.6 and abs(rot)<45): continue
            inl=inl.ravel().astype(bool); out.append(np.c_[pa[inl],pb[inl]])
            print(' pave',x,y,'inliers',int(inl.sum()),'/',len(g),'echelle',round(float(sc),3),'rot',round(float(rot),1),flush=True)
    return np.vstack(out) if out else np.zeros((0,4))
if __name__=='__main__':
    key=sys.argv[1]; m=M(key); c=stageA.CFG[key]
    dr=cv2.imread(m.dir+'/draft.png',0); idxm=np.load(m.dir+'/draft_idx.npy'); rf=gcp1.refimg(c,c['res'])
    P=sift_tiles(dr,rf,(idxm>=0).astype(np.uint8)); np.save(m.dir+'/sglob.npy',P); print('points',len(P))
