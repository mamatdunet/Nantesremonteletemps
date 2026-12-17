# Choix, cliche par cliche, de l'ordre des coins de l'emprise IGN (descente de coordonnees sur les points de liaison)
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
key=sys.argv[1]; m=M(key); T=pickle.load(open(m.dir+'/ties.pkl','rb'))
base=[0,2,4,6]
opts=[[base[(i+r)%4] for i in range(4)] for r in range(4)]
def aff(n,o): return cv2.getAffineTransform(np.float32(m.corn(n)[:3]),np.float32(m.fp[n][opts[o]][:3]-ORG[:2]))
G={n:[] for n in m.names}
for (a,b),(ia,ib) in T['pairs'].items():
    pa=T['pts'][a][ia]; pb=T['pts'][b][ib]; s=np.linspace(0,len(pa)-1,min(60,len(pa))).astype(int)
    G[a].append((b,pa[s],pb[s])); G[b].append((a,pb[s],pa[s]))
def gr(n,o,p): A=aff(n,o); return p@A[:,:2].T+A[:,2]
best=None
for start in range(4):
    sel={n:start for n in m.names}
    for it in range(10):
        ch=0
        for n in m.names:
            if not G[n]: continue
            c=[np.median([np.linalg.norm(gr(n,o,p)-gr(b,sel[b],q),axis=1).mean() for b,p,q in G[n]]) for o in range(4)]
            o=int(np.argmin(c))
            if o!=sel[n]: sel[n]=o; ch+=1
        if ch==0: break
    e={n:np.median([np.linalg.norm(gr(n,sel[n],p)-gr(b,sel[b],q),axis=1).mean() for b,p,q in G[n]]) for n in m.names if G[n]}
    tot=np.median(list(e.values())); print(start,'mediane',round(float(tot)),'p90',round(float(np.percentile(list(e.values()),90))),np.bincount(list(sel.values()),minlength=4))
    if best is None or tot<best[0]: best=(tot,dict(sel),e)
json.dump({n:opts[o] for n,o in best[1].items()},open(m.dir+'/fporder.json','w'))
print(sorted((round(float(v)),n) for n,v in best[2].items())[-15:])
