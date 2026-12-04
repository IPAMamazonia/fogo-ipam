"""Fishnet hexágono 10 km, variante E, por UF x ano, a partir de fires_v3_<r0|r01>_<TAG>.csv (só LÊ; grava pasta nova).
Arquivo fishnet_<UF>_<AAAA>.json:
  {"uf","year","cell_m":6935.0,"kind":"hex","fmt":"x","bioma_cod":{"AMZ":"Amazônia",...},
   "cells":[[hex_id, lon, lat, bioma, {"AAAA_MM": {"<cobertura*10+fundiário>": n, ...}}], ...]}
cobertura e fundiário sozinhos = soma por chave (chave // 10 = cobertura 1.1, chave % 10 = fundiário 7 classes); 1ª classe de cada evento.
bioma = majoritário dos eventos do hexágono (todos os anos; 1,2% dos hexágonos têm mais de um bioma). lon/lat = centro do hexágono.
Uso: python -I -W ignore fishnet_v2.py TAG   (TAG da entrada, ex. completo1; saída em fishnet_hex_v3_<TAG com 1->2>... use --out)"""
import argparse, json, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import B, DATA
ap = argparse.ArgumentParser(); ap.add_argument('tag'); ap.add_argument('--out-tag', default='completo2'); o = ap.parse_args()
NAMES = {'AMZ': 'Amazônia', 'CER': 'Cerrado', 'CAAT': 'Caatinga', 'MAT': 'Mata Atlântica', 'PMP': 'Pampa', 'PTN': 'Pantanal', 'ND': 'Sem bioma'}
cent = {}
def hexc(uf):
    if uf not in cent:
        cent[uf] = pd.read_csv(f'{DATA}/hexcent/hex10km_{uf}.csv' if uf != 'PA' else f'{DATA}/pa/hex10km_PA_centroids.csv').drop_duplicates('hex_id').set_index('hex_id')
    return cent[uf]
for cut in ('r0', 'r01'):
    out = f'{B}/fishnet_hex_v3_{o.out_tag}_{cut}'; assert not os.path.exists(out), 'pasta já existe: ' + out; os.makedirs(out)
    f = pd.read_csv(f'{B}/br_fire_first/fires_v3_{cut}_{o.tag}.csv', usecols=['uf', 'year', 'month', 'hex_id', 'bioma', 'lulc1', 'tenure1'])
    f['hex_id'] = f.hex_id.astype(int); f['x'] = f.lulc1.astype(int) * 10 + f.tenure1.astype(int); f['ym'] = f.year.astype(str) + '_' + f.month.astype(str).str.zfill(2)
    bm = f.groupby(['uf', 'hex_id']).bioma.agg(lambda s: s.dropna().mode().iloc[0] if s.notna().any() else 'ND'); rep = []
    for (uf, y), g in f.groupby(['uf', 'year']):
        c = hexc(uf); cells = {}
        for hx, ym, x, n in g.groupby(['hex_id', 'ym', 'x']).size().reset_index().itertuples(index=False):
            cells.setdefault(hx, {}).setdefault(ym, {})[str(x)] = int(n)
        rows = [[int(h), round(float(c.lon[h]), 5), round(float(c.lat[h]), 5), bm[(uf, h)], per] for h, per in sorted(cells.items())]
        p = f'{out}/fishnet_{uf}_{y}.json'
        open(p, 'w', encoding='utf-8').write(json.dumps({'uf': uf, 'year': int(y), 'cell_m': 6935.0, 'kind': 'hex', 'fmt': 'x', 'bioma_cod': NAMES, 'cells': rows}, ensure_ascii=False, separators=(',', ':')))
        rep.append((uf, int(y), len(g), len(rows), os.path.getsize(p) / 1e6))
    r = pd.DataFrame(rep, columns=['uf', 'year', 'eventos', 'celulas', 'MB']); r.to_csv(out + '/tamanho_por_uf_ano.csv', index=False)
    print(cut, '| arquivos', len(r), '| eventos', int(r.eventos.sum()), '| MB total', round(r.MB.sum(), 1), '| maior arquivo', round(r.MB.max(), 2), r.loc[r.MB.idxmax(), ['uf', 'year']].tolist())
    print('   por UF (MB):', r.groupby('uf').MB.sum().round(1).sort_values(ascending=False).head(6).to_dict())
