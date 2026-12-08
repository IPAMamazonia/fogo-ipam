"""Envia o lote V4 (origem só por focos; tabelas st-dbscan, todos os meses existentes) em pacotes por UF x período, mesmo critério do V1: trimestre PA MA MT TO AM AC RO RR,
semestre PI BA GO MS MG CE, ano nas demais. Ids em br/task_ids_fire_v4.csv (uma linha por mês). Pula o que já foi enviado.
Nunca toca no V1. Uso: python -W ignore submit_fire_v4.py [dry] [max=N]   (dry: só conta; max: limite de tarefas desta passada)"""
import sys, os, csv, collections
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import B, init_ee
import munilib2 as M, events_lib as F
import ee, mbsa
init_ee(); M.setup(); dry = 'dry' in sys.argv
mx = next((int(a[4:]) for a in sys.argv if a.startswith('max=')), 10 ** 6)
OUT = os.path.join(B, 'br', 'task_ids_fire_v4.csv')
done = set()
if os.path.exists(OUT): done = {r['name'] for r in csv.DictReader(open(OUT))}
else:
    with open(OUT, 'w', newline='') as f: csv.writer(f).writerow(['name', 'via', 'task_id', 'asset', 'batch'])
_l = ee.data.listAssets({'parent': F.TAB.rsplit('/', 1)[0], 'pageSize': 1000})['assets']
months = sorted((a['id'].split('events_')[-1] for a in _l if 'events_' in a['id']), reverse=True)   # AAAA_MM das tabelas de focos (inclui o mês mais novo)
Q3 = {'PA', 'MA', 'MT', 'TO', 'AM', 'AC', 'RO', 'RR'}; BIG = {'PI', 'BA', 'GO', 'MS', 'MG', 'CE'}
ufs = sorted(F.UF)
g = collections.OrderedDict()
for who in ([u for u in ufs if u != 'PA'], ['PA']):
    for y in sorted({m[:4] for m in months}, reverse=True):
        for uf in who:
            ms = [int(m[5:]) for m in months if m[:4] == y and F.name(int(y), int(m[5:]), uf) not in done]
            size = 3 if uf in Q3 else 6 if uf in BIG else 12
            for c in sorted({(m - 1) // size for m in ms}): g[(int(y), uf, c)] = sorted(m for m in ms if (m - 1) // size == c)


_f = dict(a.split('=') for a in sys.argv if a.startswith(('uf=', 'y=')))   # piloto: uf=MA y=2025
if _f: g = collections.OrderedDict((k, v) for k, v in g.items() if _f.get('uf', k[1]) == k[1] and int(_f.get('y', k[0])) == k[0])


def fc(y, uf, ms): return ee.FeatureCollection([F.table(y, m, uf) for m in ms]).flatten().select(F.COLS)


if not g: print('pacotes 0 (tudo enviado)'); sys.exit()
sa = mbsa.Client(); room = max(0, 495 - sa.limits()['open'])
print('pacotes', len(g), 'meses', sum(map(len, g.values())), 'vaga', room)
if dry: sys.exit()
lote = sa.batch('WS_IPAM-FOGO_origin_fire_v4', tags=['fogo', 'origem', 'BR']); k = 0
with open(OUT, 'a', newline='') as f:
    w = csv.writer(f)
    for (y, uf, c), ms in g.items():
        if k >= min(room, mx): break
        n = f'origin_fire_{uf}_{y}_m{ms[0]:02d}a{ms[-1]:02d}_v4'
        t = ee.batch.Export.table.toAsset(collection=fc(y, uf, ms), description=f'WS_IPAM-FOGO_{n}', assetId=f'{F.FOLDER}/WS_IPAM-FOGO_{n}')
        h = sa.submit(t, batch=lote, max_attempts=2); k += 1
        for m in ms: w.writerow([F.name(y, m, uf), 'mbsa', h.id, f'{F.FOLDER}/WS_IPAM-FOGO_{n}', getattr(lote, 'id', '')])
        f.flush()
print('enviadas', k, 'lote', getattr(lote, 'id', ''))
