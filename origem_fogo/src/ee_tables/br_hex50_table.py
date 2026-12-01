import ee
import muni_table as M
FOLDER='projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_GRID50KM_V1'
HEX='users/wallacesilva/vetor/sul_america_hex_grid_050km'
COLS=['hex_id','lon','lat','muni','lulc11','tenure','n','year','month']
def month_table(y,m):
    ten=ee.Image(M.TEN).select(0).remap(M.TS,M.TD,7).unmask(7)
    MUN=ee.FeatureCollection(M.MUNI)
    muni=ee.Image().int32().paint(MUN.map(lambda f:f.set('c',ee.Number.parse(ee.String(f.get('CD_MUN'))))),'c').unmask(0)
    BR=ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/BR_UF_2025').geometry().simplify(2000)
    t=ee.Image(ee.ImageCollection(M.TRAJ).filter(ee.Filter.eq('system:index',f'{y}_{m:02d}')).first())
    cl=t.select('fire_cluster_id'); mask=t.select('fire_origin_zone').eq(1).And(cl.gt(0))
    key=muni.toInt64().multiply(1000).add(M.lulc(y).toInt64().multiply(10)).add(ten.toInt64()).rename('key')
    img=cl.toInt64().rename('cluster').addBands(key).updateMask(mask)
    hexes=ee.FeatureCollection(HEX).filterBounds(BR).map(lambda f:f.set({'hex_id':f.get('FID'),'cxy':f.geometry().centroid(1).coordinates()}))
    red=ee.Reducer.countDistinct().group(groupField=1,groupName='key')
    cells=img.reduceRegions(collection=hexes,reducer=red,scale=30,tileScale=16)
    pt=ee.Geometry.Point([0,0])
    def explode(f):
        c=ee.List(f.get('cxy'))
        def row(g):
            g=ee.Dictionary(g); k=ee.Number(g.get('key')).toInt64()
            return ee.Feature(pt,{'hex_id':f.get('hex_id'),'lon':c.get(0),'lat':c.get(1),'year':y,'month':m,'muni':k.divide(1000).floor(),'lulc11':k.mod(1000).divide(10).floor(),'tenure':k.mod(10),'n':g.get('count')})
        return ee.FeatureCollection(ee.List(f.get('groups')).map(row))
    return cells.filter(ee.Filter.neq('groups',[])).map(explode).flatten()
def name(y,m): return f'origin_hex50km_BR_{y}_{m:02d}'
def task(y,m):
    n=name(y,m)
    return n, ee.batch.Export.table.toAsset(collection=month_table(y,m).select(COLS),description=f'WS_IPAM-FOGO_{n}',assetId=f'{FOLDER}/WS_IPAM-FOGO_{n}')
