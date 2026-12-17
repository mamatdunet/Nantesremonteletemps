import json,os,sys,subprocess
from concurrent.futures import ThreadPoolExecutor
W='/tmp/claude-0/s/012472654314/scratchpad/w'
jobs=[]
for m in ['1223-0801','1223-0881','93PHQ3331']:
    os.makedirs(f'{W}/dl/{m}',exist_ok=True)
    for f in json.load(open(f'{W}/im_{m}.json'))['features']:
        i=f['properties']['image_identifier']; n=i.split('_')[-1]
        jobs.append((f'https://data.geopf.fr/telechargement/download/pva/{m}/{i}.tif',f'{W}/dl/{m}/{n}.tif'))
def go(j):
    u,o=j
    if os.path.exists(o): return
    for k in range(4):
        r=subprocess.run(['curl','-sS','-f','-m','600','-o',o+'.part',u],capture_output=True)
        if r.returncode==0: os.rename(o+'.part',o); return
    print('FAIL',u,r.stderr[-200:],flush=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(go,jobs))
print('done',len(jobs))
