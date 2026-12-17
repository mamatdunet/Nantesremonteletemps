import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
import ba,ba1
key=sys.argv[1]
for f in map(float,sys.argv[2:]):
    MIS[key]['fmm']=f; m=M(key); B=pickle.load(open(m.dir+'/block1.pkl','rb')); sol=B['sol']; cams=[]
    for i,n in enumerate(m.names):
        A=sol[i]; cam,e=ba.cam_from_grid(m,n,lambda px:px@A[:,:2].T+A[:,2]+ORG[:2]); cams.append(cam)
    gcps=[(m.names[i],p,np.r_[G+ORG[:2],float(demz(G[0]+ORG[0],G[1]+ORG[1]))]) for i,p,G in B['gcps']]
    g=ba1.GSD[key]
    O=ba.run(m,m.names,np.array(cams),gcps=gcps,prior_w=0.01,zprior_w=0.05,gcp_w=g/2.0,gcp_hub=4.0/g,zw=0.3,stages=((60.,20),(10.,20),(3.,40)),verbose=0)
    e=O['tie_err']; print(key,'focale',f,'liaisons: mediane',round(float(np.median(e)),3),'p75',round(float(np.percentile(e,75)),3),'p90',round(float(np.percentile(e,90)),2),'| calage m mediane',round(float(np.median(O['gcp_err'])*g),2),flush=True)
