"""usage: python submit_br.py N_MONTHS [dry] - submits newest N months x 26 UFs (no PA), skipping done/submitted."""
import sys,os,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r'D:\projetos\mapbiomas_fire\githubs\brazil-fire\utils\fire_global_monitor\scripts')
import munilib2 as M, brlib as B
from ee_profiles import init
import ee, mbsa
init('wallace', project='mapbiomas-fire-485203'); M.setup()
N=int(sys.argv[1]); dry=len(sys.argv)>2
OUT=r'C:\Users\wallace.silva\Documents\fire_origin_preliminar\br\task_ids_v3.csv'; os.makedirs(os.path.dirname(OUT),exist_ok=True)
months=sorted(ee.ImageCollection(M.TRAJ).aggregate_array('system:index').getInfo(),reverse=True)[:N]
ufs=sorted(u for u in B.UF if u!='PA')
done=set()
if os.path.exists(OUT): done={r['name'] for r in csv.DictReader(open(OUT))}
print(len(ufs),'UFs',months[0],'->',months[-1])
if dry: print('graph bytes',len(ee.serializer.toJSON(B.month_table(2026,9,'MT')))); sys.exit()
try: ee.data.getAsset(B.FOLDER)
except Exception: ee.data.createAsset({'type':'FOLDER'},B.FOLDER); print('folder created')
new=not os.path.exists(OUT); f=open(OUT,'a',newline=''); w=csv.writer(f)
if new: w.writerow(['name','via','task_id','asset','batch'])
sa=mbsa.Client(); lote=sa.batch('WS_IPAM-FOGO_origin_hex10km_BR_v3', tags=['fogo','origem','BR'])
k=0
for m in months:
    for uf in ufs:
        n,t=B.task(int(m[:4]),int(m[5:]),uf)
        if n in done: continue
        h=sa.submit(t,batch=lote,max_attempts=2); k+=1
        w.writerow([n,'mbsa',h.id,f'{B.FOLDER}/WS_IPAM-FOGO_{n}',getattr(lote,'id','')]); f.flush()
print('submitted',k,'batch',getattr(lote,'id',lote))
