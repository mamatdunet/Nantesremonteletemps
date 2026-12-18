# Etape 4 bis : nouvelle compensation avec les points de calage fins (au plus 120 par cliche, bien repartis)
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
import ba1
key,src,gsrc,dst=sys.argv[1:5]; m=M(key); O=pickle.load(open(f'{m.dir}/{src}','rb')); G=pickle.load(open(f'{m.dir}/{gsrc}','rb'))
by={}
for g in G: by.setdefault(g[0],[]).append(g)
rng=np.random.default_rng(0); gcps=[]
for n,L in by.items():
    if len(L)>120: L=[L[i] for i in rng.permutation(len(L))[:120]]
    gcps+=[(g[0],g[1],g[2]) for g in L]
print('cliches avec points fins',len(by),'/',len(O['names']),'points',len(gcps))
ba1.run(key,gcps,O['cams'],O['names'],f'{m.dir}/{dst}',stages=((10.,20),(3.,40)))
