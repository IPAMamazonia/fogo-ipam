import sys,os,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r'D:\projetos\mapbiomas_fire\githubs\brazil-fire\utils\fire_global_monitor\scripts')
import munilib2 as M, palib2b as P
from ee_profiles import init
import ee, mbsa
init('wallace', project='mapbiomas-fire-485203'); M.setup()
B=r'C:\Users\wallace.silva\Documents\fire_origin_preliminar\pa'
months=sorted({r['description'][-10:-3] for r in csv.DictReader(open(B+r'\v2_cancelled.csv'))},reverse=True)
print(len(months),months[0],months[-1])
f=open(B+r'\task_ids_v2b.csv','w',newline=''); w=csv.writer(f); w.writerow(['name','via','task_id','asset'])
sa=mbsa.Client(); lote=sa.batch('WS_IPAM-FOGO_origin_hex10km_PA_v2b', tags=['fogo','origem','PA'])
for m in months:
    n,t=P.task(int(m[:4]),int(m[5:])); h=sa.submit(t,batch=lote,max_attempts=2)
    w.writerow([n,'mbsa',h.id,f'{P.FOLDER}/WS_IPAM-FOGO_{n}']); f.flush()
print('batch',getattr(lote,'id',lote))
