import sys,os,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r'D:\projetos\mapbiomas_fire\githubs\brazil-fire\utils\fire_global_monitor\scripts')
import munilib2 as M, palib2 as P
from ee_profiles import init
import ee, mbsa
init('wallace', project='mapbiomas-fire-485203'); M.setup()
dry=len(sys.argv)>1 and sys.argv[1]=='dry'
OUT=r'C:\Users\wallace.silva\Documents\fire_origin_preliminar\pa\task_ids_v2.csv'
months=sorted(ee.ImageCollection(M.TRAJ).aggregate_array('system:index').getInfo(),reverse=True)
PA=ee.FeatureCollection(M.MUNI).filter(ee.Filter.eq('SIGLA_UF','PA'))
hx=ee.FeatureCollection(P.HEX).filterBounds(PA.geometry())
if dry:
    print('PA hexes',hx.size().getInfo())
    g=ee.Feature(hx.first()).geometry(); b=ee.List(g.transform('EPSG:3857',1).coordinates().get(0))
    xs=b.map(lambda p:ee.List(p).get(0)); ys=b.map(lambda p:ee.List(p).get(1))
    print('hex area km2',g.area(1).divide(1e6).getInfo(),'xrange',ee.Number(xs.reduce(ee.Reducer.max())).subtract(xs.reduce(ee.Reducer.min())).getInfo(),'yrange',ee.Number(ys.reduce(ee.Reducer.max())).subtract(ys.reduce(ee.Reducer.min())).getInfo(),'centroid',g.centroid(1).coordinates().getInfo())
    print('graph bytes',len(ee.serializer.toJSON(P.month_table(2026,9).select(P.COLS)))); sys.exit()
try: ee.data.getAsset(P.FOLDER)
except Exception: ee.data.createAsset({'type':'FOLDER'},P.FOLDER); print('folder created')
os.makedirs(os.path.dirname(OUT),exist_ok=True)
done=set()
if os.path.exists(OUT): done={r['name'] for r in csv.DictReader(open(OUT))}
new=not os.path.exists(OUT); f=open(OUT,'a',newline=''); w=csv.writer(f)
if new: w.writerow(['name','via','task_id','asset']); f.flush()
sa=mbsa.Client(); lote=sa.batch('WS_IPAM-FOGO_origin_hex10km_PA_v2', tags=['fogo','origem','PA'])
for m in months:
    y,mm=int(m[:4]),int(m[5:]); n,t=P.task(y,mm)
    if n in done: continue
    h=sa.submit(t,batch=lote,max_attempts=2)
    w.writerow([n,'mbsa',h.id,f'{P.FOLDER}/WS_IPAM-FOGO_{n}']); f.flush(); print('SA',n,h.id,flush=True)
print('batch',getattr(lote,'id',lote))
