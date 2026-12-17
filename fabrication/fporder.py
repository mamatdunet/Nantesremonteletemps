import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
key=sys.argv[1]; m=M(key); T=pickle.load(open(m.dir+'/ties.pkl','rb'))
base=[0,2,4,6]
opts=[[base[(i+r)%4] for i in range(4)] for r in range(4)]+[[base[(r-i)%4] for i in range(4)] for r in range(4)]
print(m.fp[m.names[0]].round())
def aff(n,o):
    return cv2.getAffineTransform(np.float32(m.corn(n)[:3]),np.float32(m.fp[n][o][:3]-ORG[:2]))
for o in opts:
    e=[]
    for (a,b),(ia,ib) in T['pairs'].items():
        A=aff(a,o); B=aff(b,o); pa=T['pts'][a][ia]; pb=T['pts'][b][ib]
        ga=pa@A[:,:2].T+A[:,2]; gb=pb@B[:,:2].T+B[:,2]; d=ga-gb
        e.append(np.linalg.norm(d,axis=1).mean())
    print(o,'incoherence mediane m',round(float(np.median(e)),1),'p90',round(float(np.percentile(e,90)),1))
