import ee
TRAJ='projects/mapbiomas-workspace/FOGO/MONITORAMENTO/fire_monitor_trajetory_v1'
LULC='projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3'
TEN='projects/ee-ipam/assets/IPAM/FUNDIARIO/Base_Fundiaria_v4_IPAM_semCAR_2026'
MUNI='projects/mapbiomas-workspace/AUXILIAR/municipios_2025'
FOLDER='projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_MUNI_V1'
COLS=['muni','uf','lulc11','tenure','n','year','month']
L11={0:0,27:0,1:1,3:1,5:1,6:1,7:1,4:2,49:2,10:3,12:3,77:3,32:3,50:3,13:3,84:3,11:4,15:5,18:6,19:6,39:6,20:6,40:6,62:6,41:6,36:6,46:6,47:6,35:6,48:6,9:7,21:8,14:9,29:10,22:10,23:10,24:10,30:10,75:10,91:10,25:10,26:10,33:10,31:10}
TS=[13,14,15,16,2,3,4,5,6,7,8,9,17,18,19,20,21,10,11,12,25,26,22,23,24]; TD=[1,1,1,1,2,2,3,3,3,3,3,3,3,3,3,4,4,5,5,5,5,5,6,6,6]
LB=None
def setup():
    global LB
    LB=sorted(b for b in ee.Image(LULC).bandNames().getInfo() if b.startswith('classification_'))
def lulc(y):
    b=f'classification_{min(y,2025)}'
    if b not in LB: b=LB[-1]
    return ee.Image(LULC).select(b).remap(list(L11),list(L11.values()),0)
def month_table(y,m,uf=None):
    ten=ee.Image(TEN).select(0).remap(TS,TD,7).unmask(7)
    t=ee.Image(ee.ImageCollection(TRAJ).filter(ee.Filter.eq('system:index',f'{y}_{m:02d}')).first())
    cl=t.select('fire_cluster_id')
    mask=t.select('fire_origin_point').eq(1).And(cl.gt(0))
    img=cl.toInt64().rename('cluster').addBands(lulc(y).toInt64().multiply(10).add(ten.toInt64()).rename('key')).updateMask(mask)
    mun=ee.FeatureCollection(MUNI)
    if uf: mun=mun.filter(ee.Filter.eq('SIGLA_UF',uf))
    mun=mun.select(['CD_MUN','SIGLA_UF'])
    red=ee.Reducer.countDistinct().group(groupField=1,groupName='key')
    res=img.reduceRegions(collection=mun,reducer=red,scale=30,tileScale=16)
    pt=ee.Geometry.Point([0,0])
    def explode(f):
        mu=ee.Number.parse(ee.String(f.get('CD_MUN'))).toInt64()
        def row(g):
            g=ee.Dictionary(g); k=ee.Number(g.get('key')).toInt64()
            return ee.Feature(pt,{'muni':mu,'uf':f.get('SIGLA_UF'),'lulc11':k.divide(10).floor(),'tenure':k.mod(10),'n':g.get('count'),'year':y,'month':m})
        return ee.FeatureCollection(ee.List(f.get('groups')).map(row))
    return res.filter(ee.Filter.neq('groups',[])).map(explode).flatten()
def name(y,m,uf=None): return f'origin_muni_{uf or "BR"}_{y}_{m:02d}'
def task(y,m,uf=None):
    n=name(y,m,uf)
    return n, ee.batch.Export.table.toAsset(collection=month_table(y,m,uf).select(COLS),description=f'WS_IPAM-FOGO_{n}',assetId=f'{FOLDER}/WS_IPAM-FOGO_{n}')
