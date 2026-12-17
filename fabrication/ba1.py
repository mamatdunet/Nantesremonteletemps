# Etape 4 : cameras initiales par resection sur le bloc affine, puis compensation par faisceaux avec points de calage
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
import ba
GSD={'1923':0.37,'1947':0.0318,'1965':0.0416}
def run(key,gcps,cams0,names,out,stages=((60.,20),(10.,20),(3.,40))):
    m=M(key); g=GSD[key]
    O=ba.run(m,names,cams0,gcps=gcps,prior_w=0.01,zprior_w=0.05,gcp_w=g/2.0,gcp_hub=4.0/g,zw=0.3,stages=stages)
    c=O['cams']; H=c[:,5]-demz(c[:,3]+ORG[0],c[:,4]+ORG[1]); print(' hauteur de vol: min',round(float(H.min())),'mediane',round(float(np.median(H))),'max',round(float(H.max())))
    print(' calage m: mediane',round(float(np.median(O['gcp_err'])*g),2),'p90',round(float(np.percentile(O['gcp_err'],90)*g),2))
    pickle.dump(O,open(out,'wb')); return O
if __name__=='__main__':
    key=sys.argv[1]; m=M(key); B=pickle.load(open(m.dir+'/block1.pkl','rb')); sol=B['sol']
    cams=[];mis=[]
    for i,n in enumerate(m.names):
        A=sol[i]; cam,e=ba.cam_from_grid(m,n,lambda px:px@A[:,:2].T+A[:,2]+ORG[:2]); cams.append(cam); mis.append(e)
    print('resection: ecart max px mediane',round(float(np.median(mis)),1),'max',round(float(np.max(mis)),1))
    gcps=[(m.names[i],p,np.r_[G+ORG[:2],float(demz(G[0]+ORG[0],G[1]+ORG[1]))]) for i,p,G in B['gcps']]
    run(key,gcps,np.array(cams),m.names,m.dir+'/ba1.pkl')
