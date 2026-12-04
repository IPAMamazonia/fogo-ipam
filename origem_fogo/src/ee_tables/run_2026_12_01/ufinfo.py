import sys,json
sys.path.insert(0, r'D:\projetos\mapbiomas_fire\githubs\brazil-fire\utils\fire_global_monitor\scripts')
from ee_profiles import init
import ee
init('wallace', project='mapbiomas-fire-485203')
MUN=ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/municipios_2025')
ufs=MUN.aggregate_array('SIGLA_UF').distinct()
def f(u):
    fc=MUN.filter(ee.Filter.eq('SIGLA_UF',u))
    return ee.List([u,ee.String(fc.first().get('CD_MUN')).slice(0,2),fc.geometry().bounds(1000).coordinates()])
info=ufs.map(f).getInfo()
out={u:{'code':int(c),'bbox':[min(p[0] for p in co[0]),min(p[1] for p in co[0]),max(p[0] for p in co[0]),max(p[1] for p in co[0])]} for u,c,co in info}
json.dump(out,open('ufinfo.json','w'),indent=0); print(len(out),out.get('SP'))
