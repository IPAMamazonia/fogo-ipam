import sys,time
sys.path.insert(0, r'D:\projetos\mapbiomas_fire\githubs\brazil-fire\utils\fire_global_monitor\scripts')
from ee_profiles import init
import ee
init('wallace', project='mapbiomas-fire-485203')
TRAJ='projects/mapbiomas-workspace/FOGO/MONITORAMENTO/fire_monitor_trajetory_v1'
PA=ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/municipios_2025').filter(ee.Filter.eq('SIGLA_UF','PA'))
pa=ee.Image(0).byte().paint(PA,1)
rect=ee.Geometry.Rectangle([-59.0,-9.95,-45.95,2.75])
def img(m):
    t=ee.Image(ee.ImageCollection(TRAJ).filter(ee.Filter.eq('system:index',m)).first()); cl=t.select('fire_cluster_id')
    return cl.updateMask(t.select('fire_origin_zone').eq(1).And(cl.gt(0)).And(pa.eq(1))).rename('c')
mode=sys.argv[1]
if mode=='i':
    for m in sys.argv[2:]:
        t0=time.time()
        try: print(m,img(m).reduceRegion(ee.Reducer.countDistinct(),rect,30,maxPixels=1e13,tileScale=16,bestEffort=False).getInfo(),round(time.time()-t0),'s',flush=True)
        except Exception as e: print(m,'ERR',str(e)[:100],flush=True)
if mode=='x':
    import mbsa
    sa=mbsa.Client(); F='projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_PA_HEX10KM_V1'
    for m in sys.argv[2:]:
        n=ee.Number(img(m).reduceRegion(ee.Reducer.countDistinct(),rect,30,maxPixels=1e13,tileScale=16).get('c'))
        fc=ee.FeatureCollection([ee.Feature(ee.Geometry.Point([0,0]),{'month':m,'distinct_clusters':n})])
        name=f'check_distinct_clusters_PA_{m}'
        t=ee.batch.Export.table.toAsset(collection=fc,description=f'WS_IPAM-FOGO_{name}',assetId=f'{F}/WS_IPAM-FOGO_{name}')
        h=sa.submit(t,max_attempts=2); print(m,h.id,flush=True)
