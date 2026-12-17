# Etape 1 : vignettes reduites et detection du cadre de chaque scan
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
from concurrent.futures import ProcessPoolExecutor
cv2.setNumThreads(1)
def frame(sm,f):
    # cadre = zone ou la majorite des pixels n'est pas noire
    b=cv2.blur(sm,(9,9)); h,w=b.shape; thr=max(18,np.percentile(b,3)+12)
    core=b[h//4:3*h//4]; cols=(core>thr).mean(0); core=b[:,w//4:3*w//4]; rows=(core>thr).mean(1)
    def rng(v):
        ok=np.where(v>0.6)[0]
        # plus longue plage continue
        best=(0,0); s=ok[0]; p=ok[0]
        for q in ok[1:]:
            if q!=p+1:
                if p-s>best[1]-best[0]: best=(s,p)
                s=q
            p=q
        if p-s>best[1]-best[0]: best=(s,p)
        return best
    a,b_=rng(cols); c,d=rng(rows)
    return [int(a*f),int(b_*f),int(c*f),int(d*f)]
def go(a):
    key,n=a; m=M(key); o=f'{m.dir}/small/{n}.png'
    im=cv2.imread(m.src(n),cv2.IMREAD_GRAYSCALE)
    if im is None: return n,None
    sm=cv2.resize(im,(im.shape[1]//m.sf,im.shape[0]//m.sf),interpolation=cv2.INTER_AREA); cv2.imwrite(o,sm)
    return n,frame(sm,m.sf)+[im.shape[1],im.shape[0]]
if __name__=='__main__':
    key=sys.argv[1]; m=M(key)
    with ProcessPoolExecutor(4) as ex: res=dict(ex.map(go,[(key,n) for n in m.names]))
    bad=[n for n,v in res.items() if v is None]; print('illisibles',bad)
    json.dump({n:v for n,v in res.items() if v},open(m.dir+'/frames.json','w'))
    a=np.array([v for v in res.values() if v]); print('cadres: mediane',np.median(a,0),'min',a.min(0),'max',a.max(0))
