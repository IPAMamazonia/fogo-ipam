"""All hotspots (AQUA_M-T monthly CSV, 2003 onward) -> app/data/focos/ for the "Focos de calor" tab.

    python tools/focos_all_build.py <csv-mensal-contagem-focos_de_calor_sat_ref-2003a2026.csv> app/data/focos

Writes
  uf.json        {"meta": {...}, "rows": [[uf, year, month, lulc, tenure, n, biome], ...]}   cover x tenure x biome at the same point, so any filter combination is exact
  y_<YYYY>.json  {"mu": [[muni, month, lulc, tenure, n, biome], ...]}   one year, all municipalities (ranking of municipalities)
  m_<UF>.json    [[muni, year, month, lulc, tenure, n, biome], ...]       one state, all years (filter by municipality)
Class codes are the page's. Biome: 1 Amazônia, 2 Cerrado, 3 Mata Atlântica, 4 Caatinga, 5 Pantanal, 6 Pampa (a municipality can have more than one).
"""
import json, os, sys, datetime as dt
import pandas as pd

L = {'Formação Florestal': 1, 'Formação Savânica': 2, 'Formação Campestre': 3, 'Campo Alagado e Área Pantanosa': 4, 'Pastagem': 5,
     'Agricultura': 6, 'Silvicultura': 7, 'Mosaico de Usos': 8, 'Outros': 10}
T = {'Assentamento': 1, 'Terra Indígena': 2, 'UCs Sustentável': 3, 'UCs Proteção Integral': 3, 'Florestas Públicas Não Destinadas': 4,
     'Terras Públicas': 5, 'Quilombos': 5, 'Area militar': 5, 'Imóveis Privados SIGEF': 6, 'Imóveis Privados CAR': 7, 'Sem Informação': 7, 'Outros': 7}

B = {'Amazônia': 1, 'Cerrado': 2, 'Mata Atlântica': 3, 'Caatinga': 4, 'Pantanal': 5, 'Pampa': 6}

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
df = pd.read_csv(src, usecols=['ano', 'mes', 'uf', 'cod_municipio', 'bioma', 'nivel_1_1', 'fundiaria_n2', 'satelite_ref', 'no_focos'], encoding='utf-8')
assert set(df.satelite_ref) == {'AQUA_M-T'}
df['l'] = df.nivel_1_1.map(L); df['t'] = df.fundiaria_n2.fillna('Sem Informação').map(T)
df['b'] = df.bioma.map(B)
assert df.l.notna().all() and df.t.notna().all() and df.b.notna().all()
df[['l', 't', 'b']] = df[['l', 't', 'b']].astype(int)
total = int(round(df.no_focos.sum()))

def agg(keys):
    g = df.groupby(keys).no_focos.sum().round().astype(int).reset_index()
    return g[g.no_focos > 0]

g = agg(['uf', 'ano', 'mes', 'l', 't', 'b'])
assert int(g.no_focos.sum()) == total
rows = [[r.uf, int(r.ano), int(r.mes), int(r.l), int(r.t), int(r.no_focos), int(r.b)] for r in g.itertuples()]
ym = sorted({(int(a), int(m)) for a, m in df[['ano', 'mes']].drop_duplicates().values})
meta = {'generated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'source': os.path.basename(src), 'satellite': 'AQUA_M-T', 'biomes': {str(v): k for k, v in B.items()},
        'months': [f'{a}_{m:02d}' for a, m in ym], 'total': total}
json.dump({'meta': meta, 'rows': rows}, open(f'{out}/uf.json', 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
print('uf.json', len(rows), os.path.getsize(f'{out}/uf.json') // 1024, 'kB')

for y in sorted(df.ano.unique()):
    s = df[df.ano == y]
    g = s.groupby(['cod_municipio', 'mes', 'l', 't', 'b']).no_focos.sum().round().astype(int).reset_index(); g = g[g.no_focos > 0]
    mu = [[int(r.cod_municipio), int(r.mes), int(r.l), int(r.t), int(r.no_focos), int(r.b)] for r in g.itertuples()]
    p = f'{out}/y_{y}.json'
    json.dump({'mu': mu}, open(p, 'w', encoding='utf-8'), separators=(',', ':'))
    print(p, len(mu), os.path.getsize(p) // 1024, 'kB')

df['uf_'] = df.uf
for uf, s in df.groupby('uf'):
    g = s.groupby(['cod_municipio', 'ano', 'mes', 'l', 't', 'b']).no_focos.sum().round().astype(int).reset_index(); g = g[g.no_focos > 0]
    rows = [[int(r.cod_municipio), int(r.ano), int(r.mes), int(r.l), int(r.t), int(r.no_focos), int(r.b)] for r in g.itertuples()]
    p = f'{out}/m_{uf}.json'
    json.dump(rows, open(p, 'w', encoding='utf-8'), separators=(',', ':'))
    print(p, len(rows), os.path.getsize(p) // 1024, 'kB')
