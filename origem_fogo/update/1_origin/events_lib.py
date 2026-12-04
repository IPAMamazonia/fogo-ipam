"""V4: origem do evento SÓ pelos focos de calor agrupados (ST-DBSCAN), tabelas FOGO/MONITORAMENTO/fire_origin_v1/fire_events/events_AAAA_MM.
Grupo = CLUSTER_ID e posição no evento = R_lapsetime, como vêm das tabelas (sem regra própria, sem filtro por nº de focos).
Origem R=0: focos com R_lapsetime = 0; R<=0,1: focos com R_lapsetime <= 0,1, na tabela do mês. Cobertura Col. 11 nível 1.1 (ano do foco; anos além do último
da Col. 11 usam o último) e fundiário 7 classes amostrados NO PONTO de cada foco; UF/município/bioma do IBGE pela coordenada do foco.
Mesmo formato de linha do V2 (npx = nº de FOCOS de calor, não pixels): cluster, year, month, uf, muni0, bioma0, lon0, lat0, npx0, h0, muni01, bioma01, lon01, lat01, npx01, h01
h = histograma 'chave:n' com chave = cobertura 1.1 * 10 + fundiário. O mês do evento (1º mês com R=0 do cluster) e a UF final são decididos na etapa local."""
import ee, json, os
import munilib2 as M
from _common import C
FOLDER = C['dest_folder']
TAB = C['events_asset']
IBGE = C['ibge_prefix']
MUNI2, BIO2 = IBGE + 'limite_municipios_IBGE_2025', IBGE + 'limite_biomas_IBGE_2026'
COLS = ['cluster', 'year', 'month', 'uf', 'muni0', 'bioma0', 'lon0', 'lat0', 'npx0', 'h0', 'muni01', 'bioma01', 'lon01', 'lat01', 'npx01', 'h01']
UF = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ufinfo.json')))


def _groups(pts):
    red = (ee.Reducer.frequencyHistogram().combine(ee.Reducer.mode(), '', False).combine(ee.Reducer.mode(), 'b_', False)
           .combine(ee.Reducer.mean().repeat(2), '', False).group(groupField=5, groupName='cluster'))
    return ee.List(pts.reduceColumns(red, ['key', 'muni', 'bio', 'lon', 'lat', 'cluster']).get('groups'))


def table(y, m, uf, window=None):
    b = UF[uf]['bbox']; w = window or [b[0] - .1, b[1] - .1, b[2] + .1, b[3] + .1]
    muni = ee.Image().int32().paint(ee.FeatureCollection(MUNI2).map(lambda f: f.set('c', ee.Number.parse(ee.String(f.get('CD_MUN'))))), 'c').unmask(0)
    bio = ee.Image().int32().paint(ee.FeatureCollection(BIO2).map(lambda f: f.set('c', ee.Number.parse(ee.String(f.get('CD_BIOMA'))))), 'c').unmask(0)
    ten = ee.Image(M.TEN).select(0).remap(M.TS, M.TD, 7).unmask(7)
    img = ee.Image.cat([M.lulc(y).toInt64().multiply(10).add(ten.toInt64()).rename('key'), muni.rename('muni'), bio.rename('bio')])
    fc = (ee.FeatureCollection(TAB + f'{y}_{m:02d}').filter(ee.Filter.eq('pais', 'Brasil')).filter(ee.Filter.lte('R_lapsetime', 0.1))
          .filter(ee.Filter.And(ee.Filter.gte('Longitude', w[0]), ee.Filter.lte('Longitude', w[2]), ee.Filter.gte('Latitude', w[1]), ee.Filter.lte('Latitude', w[3]))))
    pts = fc.map(lambda f: ee.Feature(ee.Geometry.Point([f.get('Longitude'), f.get('Latitude')]), {'cluster': f.get('CLUSTER_ID'), 'r': f.get('R_lapsetime'), 'lon': f.get('Longitude'), 'lat': f.get('Latitude')}))
    pts = img.reduceRegions(pts, ee.Reducer.first(), 30, tileScale=4)
    pts = pts.filter(ee.Filter.eq('muni', 0).Not()).filter(ee.Filter.rangeContains('muni', UF[uf]['code'] * 100000, UF[uf]['code'] * 100000 + 99999))   # só focos dentro da UF (IBGE)
    A = _groups(pts); Bg = _groups(pts.filter(ee.Filter.eq('r', 0)))   # A: R<=0,1 | Bg: R=0

    def hs(h):
        h = ee.Dictionary(h)
        return h.keys().map(lambda k: ee.String(k).cat(':').cat(ee.Number(h.get(k)).round().format('%d'))).join(';')
    bd = ee.Dictionary.fromLists(Bg.map(lambda g: ee.Number(ee.Dictionary(g).get('cluster')).format('%d')), Bg)
    pt = ee.Geometry.Point([0, 0])
    empty = ee.Dictionary({'histogram': ee.Dictionary({}), 'mode': 0, 'b_mode': 0, 'mean': [0, 0]})

    def row(g):
        g = ee.Dictionary(g); c = ee.Number(g.get('cluster')); k = c.format('%d')
        h1 = ee.Dictionary(g.get('histogram')); me1 = ee.List(g.get('mean'))
        b0 = ee.Dictionary(bd.get(k, empty))
        h0 = ee.Dictionary(b0.get('histogram')); me0 = ee.List(b0.get('mean'))
        return ee.Feature(pt, {'cluster': c, 'year': y, 'month': m, 'uf': uf, 'muni0': b0.get('mode'), 'bioma0': b0.get('b_mode'),
                               'lon0': me0.get(0), 'lat0': me0.get(1),
                               'npx0': ee.Algorithms.If(h0.size().gt(0), h0.values().reduce(ee.Reducer.sum()), 0), 'h0': hs(h0),
                               'muni01': g.get('mode'), 'bioma01': g.get('b_mode'), 'lon01': me1.get(0), 'lat01': me1.get(1),
                               'npx01': h1.values().reduce(ee.Reducer.sum()), 'h01': hs(h1)})
    return ee.FeatureCollection(A.map(row))


def name(y, m, uf): return f'origin_fire_{uf}_{y}_{m:02d}_v4'
