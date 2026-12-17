# Etape 5 : redressement d'un cliche sur le relief
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
def cam_project(m,n,cam,P):   # P (k,3) Lambert-93 -> px
    K=m.K(n); return rodrigues_project(np.repeat(cam[None],len(P),0),P-ORG,m.fpx,K[0,2],K[1,2])
def footprint(m,n,cam,marg=0.0):
    a,b,c,d,_,_=m.fr[n]; K=m.K(n); Rm=cv2.Rodrigues(cam[:3])[0]; out=[]; mx=(b-a)*marg; my=(d-c)*marg
    for u,v in ((a+mx,c+my),(b-mx,c+my),(b-mx,d-my),(a+mx,d-my)):
        ray=Rm.T@np.array([(u-K[0,2])/m.fpx,(v-K[1,2])/m.fpx,1.]); z=20.0
        for _ in range(3):
            s=(z-cam[5])/ray[2]; G=cam[3:5]+s*ray[:2]+ORG[:2]; z=float(demz(G[0],G[1]))
        out.append(G)
    return np.array(out)
def maps(m,n,cam,x0,y1,w,h,res,step=8):
    gw=w//step+2; gh=h//step+2
    gx=x0+(np.arange(gw)*step+0.5)*res; gy=y1-(np.arange(gh)*step+0.5)*res
    GX,GY=np.meshgrid(gx,gy); Z=demz(GX.ravel(),GY.ravel())
    uv=cam_project(m,n,cam,np.c_[GX.ravel(),GY.ravel(),Z])
    Mx=np.float32([[step,0,0],[0,step,0]])
    return (cv2.warpAffine(uv[:,0].reshape(gh,gw).astype(np.float32),Mx,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),
            cv2.warpAffine(uv[:,1].reshape(gh,gw).astype(np.float32),Mx,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
def ortho_small(m,n,cam,bbox,res,marg=0.03):
    x0,y0,x1,y1=bbox; w=int(round((x1-x0)/res)); h=int(round((y1-y0)/res)); mx,my=maps(m,n,cam,x0,y1,w,h,res,step=4)
    a,b,c,d,_,_=m.fr[n]; ex=(b-a)*marg; ey=(d-c)*marg
    valid=(mx>a+ex)&(mx<b-ex)&(my>c+ey)&(my<d-ey)
    im=m.small(n); k=res/(GSDS[m.key]*m.sf)
    if k>1.5: im=cv2.GaussianBlur(im,(0,0),k*0.4)
    o=cv2.remap(im,mx/m.sf,my/m.sf,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return o,valid
GSDS={'1923':0.37,'1947':0.0318,'1965':0.0416}
