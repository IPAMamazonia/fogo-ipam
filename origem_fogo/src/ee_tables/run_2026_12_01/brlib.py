"""Hex 10 km origin tables per state (UF), origin = fire_origin_point == 1 (R = 0)."""
import ee, json, os
import munilib2 as M
FOLDER='projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_BR_HEX10KM_V1'
HEX='users/wallacesilva/vetor/sul_america_hex_grid_010km'
COLS=['hex_id','lon','lat','muni','lulc11','tenure','n','year','month']
UF=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ufinfo.json')))
def month_table(y,m,uf):
    b=UF[uf]['bbox']; code=UF[uf]['code']
    ten=ee.Image(M.TEN).select(0).remap(M.TS,M.TD,7).unmask(7)
    MUN=ee.FeatureCollection(M.MUNI); U=MUN.filter(ee.Filter.eq('SIGLA_UF',uf))
    muni=ee.Image().int32().paint(MUN.map(lambda f:f.set('c',ee.Number.parse(ee.String(f.get('CD_MUN'))))),'c').unmask(0)
    t=ee.Image(ee.ImageCollection(M.TRAJ).filter(ee.Filter.eq('system:index',f'{y}_{m:02d}')).first())
    cl=t.select('fire_cluster_id'); mask=t.select('fire_origin_point').eq(1).And(cl.gt(0)).And(muni.divide(100000).floor().eq(code))
    key=muni.toInt64().multiply(1000).add(M.lulc(y).toInt64().multiply(10)).add(ten.toInt64()).rename('key')
    img=cl.toInt64().rename('cluster').addBands(key).updateMask(mask)
    rect=ee.Geometry.Rectangle([b[0]-0.1,b[1]-0.1,b[2]+0.1,b[3]+0.1])
    hx=ee.Image(0).byte().paint(U,1).reduceRegions(collection=ee.FeatureCollection(HEX).filterBounds(rect),reducer=ee.Reducer.max(),scale=1000,tileScale=4).filter(ee.Filter.eq('max',1))
    hexes=hx.map(lambda f:f.set({'hex_id':f.get('FID'),'cxy':f.geometry().centroid(1).coordinates()}))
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
def name(y,m,uf): return f'origin_hex10km_{uf}_{y}_{m:02d}_v3'
def task(y,m,uf):
    n=name(y,m,uf)
    return n, ee.batch.Export.table.toAsset(collection=month_table(y,m,uf).select(COLS),description=f'WS_IPAM-FOGO_{n}',assetId=f'{FOLDER}/WS_IPAM-FOGO_{n}')
