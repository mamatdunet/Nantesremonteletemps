# Etape 3c : calage fin, cliche par cliche, de l'ortho provisoire sur la reference
import sys; sys.path.insert(0,'/tmp/claude-0/s/012472654314/scratchpad/w/code')
from com import *
import gcp1,ortho,block1,stageA
from concurrent.futures import ProcessPoolExecutor
cv2.setNumThreads(1)
key=sys.argv[1]; src=sys.argv[2]; dst=sys.argv[3]; res=float(sys.argv[4]); T_=int(sys.argv[5]); Sr=int(sys.argv[6]); step=int(sys.argv[7])
m=M(key); c=stageA.CFG[key]; O=pickle.load(open(f'{m.dir}/{src}','rb')); RX0,RY0,RX1,RY1=c['bbox']
REF=cv2.imread(f"{W}/ref/{c['ref']}.png",0); kk=c['rres']/res
if kk!=1: REF=cv2.resize(REF,None,fx=kk,fy=kk,interpolation=cv2.INTER_AREA)
def go(i):
    n=O['names'][i]; cam=O['cams'][i]; f=ortho.footprint(m,n,cam)
    mn=np.floor(f.min(0)/10)*10-20; mx=np.ceil(f.max(0)/10)*10+20
    mn=np.maximum(mn,[RX0+Sr*res,RY0+Sr*res]); mx=np.minimum(mx,[RX1-Sr*res,RY1-Sr*res])
    if (mx-mn).min()<2*T_*res: return []
    # marge de recherche autour de l'emprise
    bb=(mn[0]-Sr*res,mn[1]-Sr*res,mx[0]+Sr*res,mx[1]+Sr*res)
    o,valid=ortho.ortho_small(m,n,cam,bb,res)
    r0=int(round((RY1-bb[3])/res)); c0=int(round((bb[0]-RX0)/res)); rc=REF[r0:r0+o.shape[0],c0:c0+o.shape[1]]
    if rc.shape!=o.shape: return []
    gcp1.feat=block1.f_int(2,25)
    mm=gcp1.blockmatch(o,rc,valid.astype(np.float32),step,T_,Sr)
    if len(mm)==0: return []
    g=mm[(mm[:,4]>0.3)&(mm[:,4]>1.2*mm[:,5])&(np.abs(mm[:,2])<Sr-2)&(np.abs(mm[:,3])<Sr-2)]; out=[]
    for x,y,dx,dy,s,s2 in g:
        GX=bb[0]+(x+.5)*res; GY=bb[3]-(y+.5)*res
        px=ortho.cam_project(m,n,cam,np.array([[GX,GY,float(demz(GX,GY))]]))[0]
        TX=GX+dx*res; TY=GY-dy*res
        out.append((n,px,np.array([TX,TY,float(demz(TX,TY))]),dx*res,-dy*res,s))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(go,range(len(O['names']))))
    gc=[g for r in R for g in r]; d=np.array([[g[3],g[4]] for g in gc])
    # filtrage : coherence avec la mediane du cliche
    keep=[]
    for r in R:
        if len(r)<3: continue
        dd=np.array([[g[3],g[4]] for g in r]); med=np.median(dd,0); mad=np.median(np.linalg.norm(dd-med,axis=1))+0.5*res
        keep+=[g for g,q in zip(r,dd) if np.linalg.norm(q-med)<4*mad+2*res]
    d2=np.array([[g[3],g[4]] for g in keep])
    print('points',len(gc),'gardes',len(keep),'cliches',sum(1 for r in R if len(r)>=3),'/',len(R),'| decalage m mediane',np.round(np.median(np.linalg.norm(d2,axis=1)),2),'p90',np.round(np.percentile(np.linalg.norm(d2,axis=1),90),2))
    pickle.dump(keep,open(f'{m.dir}/{dst}','wb'))
