# Recherche d'une similitude d'ensemble (rotation, echelle, translation) entre le brouillon chaine et la reference, a basse resolution
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
import stageA,gcp1
def feat(im,s=1.2):
    im=cv2.GaussianBlur(im.astype(np.float32),(0,0),s); gx=cv2.Sobel(im,cv2.CV_32F,1,0); gy=cv2.Sobel(im,cv2.CV_32F,0,1)
    g=np.sqrt(gx*gx+gy*gy); return np.clip(g/(cv2.GaussianBlur(g,(0,0),25)+3.0),0,4)
def search(dr,valid,rf,rots,scs,pad):
    ys,xs=np.where(valid>0); cx,cy=xs.mean(),ys.mean(); fr=feat(rf); best=(-1,)
    for sc in scs:
        for rot in rots:
            Mx=cv2.getRotationMatrix2D((cx,cy),rot,sc)
            d=cv2.warpAffine(dr,Mx,dr.shape[::-1],flags=cv2.INTER_LINEAR); v=cv2.warpAffine(valid,Mx,dr.shape[::-1],flags=cv2.INTER_NEAREST)
            v=cv2.erode(v,np.ones((7,7),np.uint8)); ys2,xs2=np.where(v>0)
            if len(xs2)<500: continue
            x0,x1,y0,y1=xs2.min(),xs2.max(),ys2.min(),ys2.max(); fd=feat(d)*(v>0)
            t=fd[y0:y1,x0:x1]; mk=(v[y0:y1,x0:x1]>0).astype(np.float32)
            big=cv2.copyMakeBorder(fr,pad,pad,pad,pad,cv2.BORDER_CONSTANT,value=0)
            sy0=y0; sx0=x0   # dans big : decalage +pad
            reg=big[sy0:sy0+(y1-y0)+2*pad, sx0:sx0+(x1-x0)+2*pad]
            if reg.shape[0]<t.shape[0] or reg.shape[1]<t.shape[1]: continue
            r=cv2.matchTemplate(reg,t,cv2.TM_CCOEFF_NORMED,mask=mk); r[~np.isfinite(r)]=0; r[np.abs(r)>1.01]=0
            _,mx,_,loc=cv2.minMaxLoc(r)
            if mx>best[0]: best=(mx,rot,sc,loc[0]-pad,loc[1]-pad,cx,cy)
    return best
if __name__=='__main__':
    key=sys.argv[1]; m=M(key); c=stageA.CFG[key]; res=c['res']; k=res/8.0
    dr=cv2.imread(m.dir+'/draft.png',0); idxm=np.load(m.dir+'/draft_idx.npy'); rf=gcp1.refimg(c,res)
    d8=cv2.resize(dr,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); r8=cv2.resize(rf,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
    v8=cv2.resize((idxm>=0).astype(np.uint8)*255,d8.shape[::-1],interpolation=cv2.INTER_NEAREST)
    b=search(d8,v8,r8,np.arange(-40,41,2.),np.arange(0.7,1.45,0.05),60); print('grossier',b)
    b=search(d8,v8,r8,np.arange(b[1]-2,b[1]+2.1,0.5),np.arange(b[2]-0.05,b[2]+0.051,0.0125),60); print('fin',b)
    mx,rot,sc,tx,ty,cx,cy=b
    # transformation en pixels du brouillon 8 m -> terrain : p' = R(p) + t
    Mx=np.vstack([cv2.getRotationMatrix2D((cx,cy),rot,sc),[0,0,1]]); Mx[0,2]+=tx; Mx[1,2]+=ty
    x0,y0,x1,y1=c['bbox']; P=np.array([[8.,0,x0-ORG[0]],[0,-8.,y1-ORG[1]],[0,0,1]])   # px 8 m -> terrain local
    G=P@Mx@np.linalg.inv(P); print('G',G.round(4))
    sol=pickle.load(open(m.dir+'/stageA.pkl','rb')); A0={}
    for i,n in enumerate(m.names):
        H=np.vstack([sol[i],[0,0,1]]); A0[n]=(G@H)[:2]
    pickle.dump(A0,open(m.dir+'/gsim.pkl','wb'))
    sol2=np.array([A0[n] for n in m.names]); dr2,idx2=stageA.draft(m,sol2,c['bbox'],res)
    cv2.imwrite(m.dir+'/gsim_v.jpg',np.hstack([cv2.resize(dr2,None,fx=.2,fy=.2,interpolation=cv2.INTER_AREA),cv2.resize(rf,None,fx=.2,fy=.2,interpolation=cv2.INTER_AREA)]))
