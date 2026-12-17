import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
import stageA,gcp1
m=M('1965'); c=stageA.CFG['1965']
dr=cv2.imread(m.dir+'/draft.png',0); idxm=np.load(m.dir+'/draft_idx.npy'); rf=gcp1.refimg(c,1.0)
def f_edge(s,bg):
    def f(im):
        im=cv2.GaussianBlur(im.astype(np.float32),(0,0),s); gx=cv2.Sobel(im,cv2.CV_32F,1,0); gy=cv2.Sobel(im,cv2.CV_32F,0,1)
        g=np.sqrt(gx*gx+gy*gy); return np.clip(g/(cv2.GaussianBlur(g,(0,0),bg)+5.0*0+1e-3+g.mean()*0.2),0,4)
    return f
def f_int(s,bg):
    def f(im):
        a=cv2.GaussianBlur(im.astype(np.float32),(0,0),s); mu=cv2.GaussianBlur(a,(0,0),bg); sd=np.sqrt(cv2.GaussianBlur((a-mu)**2,(0,0),bg))+2
        return np.clip((a-mu)/sd,-3,3)
    return f
for name,k,ff,T_,Sr in [('edge1m s1.5',1.0,f_edge(1.5,40),100,120),('edge2m s1.5',0.5,f_edge(1.5,30),80,60),('edge2m s3',0.5,f_edge(3,30),80,60),('int2m s2',0.5,f_int(2,25),80,60),('int4m s1.5',0.25,f_int(1.5,20),64,30),('int2m s4',0.5,f_int(4,30),100,60)]:
    d=cv2.resize(dr,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); r=cv2.resize(rf,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
    v=cv2.resize((idxm>=0).astype(np.float32),d.shape[::-1],interpolation=cv2.INTER_NEAREST)
    gcp1.feat=ff; mm=gcp1.blockmatch(d,r,v,T_//2,T_,Sr); g=gcp1.filt(mm,tol=6.0*k+2)
    print(name,'blocs',len(mm),'retenus',len(g),'decalage m',np.round(np.median(g[:,2:4],0)/k,1) if len(g) else '',flush=True)
