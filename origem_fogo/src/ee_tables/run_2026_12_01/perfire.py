import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r'D:\projetos\mapbiomas_fire\githubs\brazil-fire\utils\fire_global_monitor\scripts')
import munilib2 as M
from ee_profiles import init
import ee, mbsa
init('wallace', project='mapbiomas-fire-485203'); M.setup()
y,m=int(sys.argv[1]),int(sys.argv[2]); dry=len(sys.argv)>3
MUN=ee.FeatureCollection(M.MUNI); PA=MUN.filter(ee.Filter.eq('SIGLA_UF','PA'))
pa=ee.Image(0).byte().paint(PA,1)
muni=ee.Image().int32().paint(MUN.map(lambda f:f.set('c',ee.Number.parse(ee.String(f.get('CD_MUN'))))),'c').unmask(0)
ten=ee.Image(M.TEN).select(0).remap(M.TS,M.TD,7).unmask(7)
t=ee.Image(ee.ImageCollection(M.TRAJ).filter(ee.Filter.eq('system:index',f'{y}_{m:02d}')).first())
cl=t.select('fire_cluster_id')
mask=t.select('fire_origin_zone').eq(1).And(cl.gt(0)).And(pa.eq(1))
ll=ee.Image.pixelLonLat()
img=ee.Image.cat([M.lulc(y).toInt64().multiply(10).add(ten.toInt64()).rename('key'),muni.rename('muni'),ll.select('longitude').rename('lon'),ll.select('latitude').rename('lat'),cl.toInt64().rename('cluster')]).updateMask(mask)
red=ee.Reducer.mode().repeat(2).combine(ee.Reducer.mean().repeat(2),'',False).group(groupField=4,groupName='cluster')
rect=ee.Geometry.Rectangle([-59.0,-9.95,-45.95,2.75])
groups=ee.List(img.reduceRegion(red,rect,30,maxPixels=1e13,tileScale=16).get('groups'))
pt=ee.Geometry.Point([0,0])
def row(g):
    g=ee.Dictionary(g); mo=ee.List(g.get('mode')); me=ee.List(g.get('mean')); k=ee.Number(mo.get(0)).toInt64()
    return ee.Feature(pt,{'cluster':g.get('cluster'),'lulc11':k.divide(10).floor(),'tenure':k.mod(10),'muni':mo.get(1),'lon':me.get(0),'lat':me.get(1),'year':y,'month':m})
fc=ee.FeatureCollection(groups.map(row))
name=f'origin_fire_PA_{y}_{m:02d}'
print('graph bytes',len(ee.serializer.toJSON(fc)))
if dry: sys.exit()
task=ee.batch.Export.table.toAsset(collection=fc,description=f'WS_IPAM-FOGO_{name}',assetId=f'projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_PA_HEX10KM_V1/WS_IPAM-FOGO_{name}')
h=mbsa.Client().submit(task,max_attempts=2); print(name,h.id)
