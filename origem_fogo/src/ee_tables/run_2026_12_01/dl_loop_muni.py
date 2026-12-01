import sys,os,time
sys.path.insert(0, r'D:\projetos\mapbiomas_fire\githubs\brazil-fire\utils\fire_global_monitor\scripts')
from ee_profiles import init
import ee
init('wallace', project='mapbiomas-fire-485203')
BASE=r'C:\Users\wallace.silva\Documents\fire_origin_preliminar'
JOBS=[('projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_MUNI_V1','origin_muni_',os.path.join(BASE,'muni'),['muni','uf','lulc11','tenure','n','year','month']),
      ('projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_BR_HEX10KM_V1','origin_hex10km_',os.path.join(BASE,'br'),['hex_id','lon','lat','muni','lulc11','tenure','n','year','month']),
      ('projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_PA_HEX10KM_V1','origin_hex10km_PA_',os.path.join(BASE,'pa'),['hex_id','lon','lat','muni','lulc11','tenure','n','year','month']),
      ('projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_MUNI_V2','origin_muni_',os.path.join(BASE,'muni_v2'),['muni','uf','lulc11','tenure','n','year','month']),
      ('projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_GRID50KM_V1','origin_hex50km_BR_',os.path.join(BASE,'grid50'),['hex_id','lon','lat','muni','lulc11','tenure','n','year','month']),
      ('projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_GRID5KM_V1','origin_hex5km_BR_',os.path.join(BASE,'grid'),['hex_id','lon','lat','muni','lulc11','tenure','n','year','month'])]
[os.makedirs(j[2],exist_ok=True) for j in JOBS]
LOG=open(os.path.join(BASE,'muni','loop.log'),'a')
def log(*a):
    LOG.write(time.strftime('%Y-%m-%d %H:%M:%S ')+' '.join(map(str,a))+'\n'); LOG.flush()
log('START')
while True:
    for folder,pfx,out,cols in JOBS:
        try:
            assets=[a['id'] for a in ee.data.listAssets({'parent':folder}).get('assets',[]) if pfx in a['id'].split('/')[-1]]
            for a in sorted(assets,reverse=True):
                nm=a.split('/')[-1].replace('WS_IPAM-FOGO_','')
                p=os.path.join(out,nm+'.csv')
                if os.path.exists(p): continue
                df=ee.data.computeFeatures({'expression':ee.FeatureCollection(a).select(cols),'fileFormat':'PANDAS_DATAFRAME'})
                for c in cols:
                    if c not in df.columns: df[c]=None
                df[cols].to_csv(p+'.tmp',index=False); os.replace(p+'.tmp',p)
                log('CSV',nm,'rows',len(df),'sum_n',int(df.n.sum()) if len(df) else 0)
        except Exception as e:
            if 'not found' in str(e).lower(): continue
            log('ERR',folder.split('/')[-1],str(e)[:200])
    time.sleep(180)
