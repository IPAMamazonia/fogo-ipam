"""Eventos e fishnet hexágono 10 km a partir do V2 (br_fire_v4\\*.csv), R = 0 e R <= 0,1, 27 UFs. Só LÊ; grava arquivos NOVOS:
  br_fire_first\\fires_v3_<r0|r01>_<TAG>.csv         1 evento por linha (1º mês; UF de mais pixels; top-3 cobertura e fundiário; bioma; hexágono)
  fishnet_hex_v3_<TAG>_<r0|r01>\\fishnet_<UF>.json   formato aggregate.fishnet (kind hex, cell_m 6935) + tamanho_por_uf.csv
  br_fire_first\\cobertura_v3_<TAG>.csv              UF x mês: baixado ou não (nome do pacote + vazios do mbsa)
Só entram meses "confiáveis": todos os 27 UFs têm os 7 meses anteriores (e o próprio) baixados (evento dura até 8 meses). Sem --from, o início
é o 1º mês confiável (a página mostra de 2019; meses anteriores só dão contexto). Uso: python -I -W ignore fires_v2.py [TAG] [--from AAAAMM] [--to AAAAMM]
"""
import argparse, glob, json, os, re, sys, time
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import B, C, DATA
sys.path.insert(0, C['aggregate_src'])
from fire_classes import top3
import aggregate
ap = argparse.ArgumentParser(); ap.add_argument('tag', nargs='?', default=time.strftime('%Y%m%d_%H%M')); ap.add_argument('--from', dest='a', type=int); ap.add_argument('--to', dest='z', type=int)
ap.add_argument('--lookback', type=int, default=1); o = ap.parse_args()
IBGE = {'RO': 11, 'AC': 12, 'AM': 13, 'RR': 14, 'PA': 15, 'AP': 16, 'TO': 17, 'MA': 21, 'PI': 22, 'CE': 23, 'RN': 24, 'PB': 25, 'PE': 26, 'AL': 27, 'SE': 28, 'BA': 29, 'MG': 31, 'ES': 32, 'RJ': 33, 'SP': 35, 'PR': 41, 'SC': 42, 'RS': 43, 'MS': 50, 'MT': 51, 'GO': 52, 'DF': 53}
BIO = {1: 'AMZ', 2: 'CAAT', 3: 'CER', 4: 'MAT', 5: 'PMP', 6: 'PTN'}
YM = [y * 100 + m for y in range(2019, 2027) for m in range(1, 13) if y * 100 + m <= 202611]
def addm(ym, k): t = (ym // 100) * 12 + ym % 100 - 1 + k; return (t // 12) * 100 + t % 12 + 1

# 1) leitura e cobertura
frames, covered = [], set()
for f in sorted(glob.glob(B + '/br_fire_v4/origin_fire_*_v4.csv')):
    m = re.match(r'origin_fire_(\w\w)_(\d{4})_m(\d\d)a(\d\d)_v4', os.path.basename(f)); uf, y, a, z = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
    covered |= {(uf, y * 100 + k) for k in range(a, z + 1)}
    d = pd.read_csv(f)
    if len(d): frames.append(d)
for f in glob.glob(B + '/logs/status_v4_*.csv'):                      # pacotes vazios no mbsa = meses sem evento (cobertos)
    s_ = pd.read_csv(f); s_ = s_[(s_.state == 'FAILED') & s_.err.fillna('').str.contains('empty', case=False)]   # só os vazios
    for _, r in s_.iterrows():
        mm = re.search(r'origin_fire_(\w\w)_(\d{4})_m(\d\d)a(\d\d)_v4', str(r['asset']))
        if mm: covered |= {(mm.group(1), int(mm.group(2)) * 100 + k) for k in range(int(mm.group(3)), int(mm.group(4)) + 1)}
cov = pd.DataFrame([(u, ym, (u, ym) in covered) for u in IBGE for ym in YM], columns=['uf', 'ym', 'baixado']); cov.to_csv(f'{B}/br_fire_first/cobertura_v3_{o.tag}.csv', index=False)
full = set(cov.groupby('ym').baixado.all().pipe(lambda s: s[s].index))
ok = [ym for ym in YM if all(addm(ym, -k) in full for k in range(0, o.lookback + 1))]
# meses anteriores a 2019 não existem nos dados: os 7 primeiros meses de 2019 nunca são confiáveis
a = o.a or (min(ok) if ok else None); z = o.z or (max(ok) if ok else None)
if not ok: sys.exit('nenhum mês confiável ainda')
rel = [ym for ym in ok if a <= ym <= z]
df = pd.concat(frames, ignore_index=True); df['ym'] = df.year * 100 + df.month
print('linhas V2', len(df), '| UF x mês baixados', int(cov.baixado.sum()), 'de', len(cov), '| meses confiáveis', min(rel), '..', max(rel), f'({len(rel)} meses)')
cent = {}
def hexc(uf):
    if uf not in cent: cent[uf] = pd.read_csv(f'{DATA}/hexcent/hex10km_{uf}.csv' if uf != 'PA' else f'{DATA}/pa/hex10km_PA_centroids.csv').drop_duplicates('hex_id').reset_index(drop=True)
    return cent[uf]
sizes = {}
for cut, npx, hist, lon, lat, mu, bi in (('r0', 'npx0', 'h0', 'lon0', 'lat0', 'muni0', 'bioma0'), ('r01', 'npx01', 'h01', 'lon01', 'lat01', 'muni01', 'bioma01')):
    d = df[df[npx] > 0].sort_values(['ym', npx], ascending=[True, False]).drop_duplicates('cluster')   # 1º mês; empate de UF: mais pixels
    d = d[(d.ym >= a) & (d.ym <= z) & d.ym.isin(rel)].reset_index(drop=True)
    ev = pd.DataFrame({'cluster': d.cluster, 'year': d.year, 'month': d.month, 'uf': d.uf, 'muni': d[mu].astype('Int64'), 'bioma': d[bi].astype('Int64').map(BIO), 'lon': d[lon], 'lat': d[lat], 'npx': d[npx]})
    clean = lambda h: ';'.join(kv for kv in str(h).split(';') if ':' in kv and kv.split(':')[0] not in ('null', 'nan', 'None'))   # foco sem classe (fora da Col. 11/fundiário) não entra no histograma
    ev = pd.concat([ev, pd.DataFrame([top3(clean(h)) for h in d[hist]])], axis=1); ev['hex_id'] = pd.NA
    sem = ev.lulc1.isna() | ev.tenure1.isna(); print(cut, '| eventos sem nenhuma classe (todos os focos fora da cobertura):', int(sem.sum()), 'de', len(ev)); ev = ev[~sem].reset_index(drop=True)
    for uf, g in ev.groupby('uf'):
        c = hexc(uf); k = np.cos(np.radians(c.lat.mean())); _, i = cKDTree(np.c_[c.lon * k, c.lat]).query(np.c_[g.lon * k, g.lat]); ev.loc[g.index, 'hex_id'] = c.hex_id.values[i]
    ev['provisorio'] = 1
    ev.to_csv(f'{B}/br_fire_first/fires_v3_{cut}_{o.tag}.csv', index=False)
    out = f'{B}/fishnet_hex_v3_{o.tag}_{cut}'; os.makedirs(out, exist_ok=True)
    cc = {u: hexc(u).set_index('hex_id') for u in ev.uf.unique()}
    gdf = pd.DataFrame({'uf': ev.uf, 'year': ev.year, 'month': ev.month, 'hex_id': ev.hex_id.astype(str), 'lulc11': ev.lulc1.astype(int), 'tenure': ev.tenure1.astype(int), 'n': 1})
    gdf['lon'] = [cc[u].lon[int(h)] for u, h in zip(gdf.uf, gdf.hex_id)]; gdf['lat'] = [cc[u].lat[int(h)] for u, h in zip(gdf.uf, gdf.hex_id)]
    rep = []
    for uf in sorted(gdf.uf.unique()):
        cells = aggregate.fishnet(gdf, uf, 6935.0); rows = [list(k) + [per] for k, per in sorted(cells.items(), key=lambda kv: str(kv[0]))]
        p = f'{out}/fishnet_{uf}.json'; open(p, 'w', encoding='utf-8').write(json.dumps({'uf': uf, 'cell_m': 6935.0, 'kind': 'hex', 'cells': rows}, separators=(',', ':'), default=int))
        rep.append((uf, int((gdf.uf == uf).sum()), len(rows), os.path.getsize(p) / 1e6))
    r = pd.DataFrame(rep, columns=['uf', 'eventos', 'celulas', 'MB']); r.to_csv(out + '/tamanho_por_uf.csv', index=False)
    print(cut, '| eventos', len(ev), '| fishnet MB', round(r.MB.sum(), 1), '| bioma', ev.bioma.value_counts().to_dict())
