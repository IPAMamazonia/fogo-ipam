"""Hotspots (AQUA_M-T, monthly CSV, with the biome column) -> data/focos_bioma.json and focos_t_bioma.json.
Rows [bioma, uf, year, month, class, n]; class = land cover 1.1 (focos_bioma) or tenure in 7 classes (focos_t_bioma).
Same class mapping as tools/focos_build.py.  python tools/focos_bioma_build.py <focos.csv> <app/data> [--from AAAAMM]"""
import json, os, sys, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'focos_build.py'), encoding='utf-8').read()
ns = {}; exec(src.split('df = pd.read_csv')[0].replace('P = sys.argv[1]; OUT = sys.argv[2]', ''), {'json': json, 'os': os, 'sys': sys, 'pd': pd}, ns)
L, T = ns['L'], ns['T']
B = {'Amazônia': 'AMZ', 'Cerrado': 'CER', 'Caatinga': 'CAAT', 'Mata Atlântica': 'MAT', 'Pampa': 'PMP', 'Pantanal': 'PTN'}
P, OUT = sys.argv[1], sys.argv[2]; a = int(sys.argv[sys.argv.index('--from') + 1]) if '--from' in sys.argv else 202407
df = pd.read_csv(P, usecols=['ano', 'mes', 'bioma', 'uf', 'nivel_1_1', 'fundiaria_n2', 'satelite_ref', 'no_focos'])
assert set(df.satelite_ref) == {'AQUA_M-T'}; df = df[df.ano * 100 + df.mes >= a]
assert set(df.bioma.dropna()) <= set(B), set(df.bioma.dropna()) - set(B)
print('focos sem bioma:', int(df.bioma.isna().sum() and df[df.bioma.isna()].no_focos.sum()), 'de', int(df.no_focos.sum()))
df = df.dropna(subset=['bioma']); df['b'] = df.bioma.map(B)
df['c'] = df.nivel_1_1.map(L); assert df.c.notna().all()
df['t'] = df.fundiaria_n2.fillna('Sem Informação').map(T); assert df.t.notna().all()
for k, name in (('c', 'focos_bioma'), ('t', 'focos_t_bioma')):
    g = df.groupby(['b', 'uf', 'ano', 'mes', k]).no_focos.sum().round().astype(int).reset_index(); g[k] = g[k].astype(int)
    p = f'{OUT}/{name}.json'; json.dump(g.values.tolist(), open(p, 'w'), separators=(',', ':'), ensure_ascii=False)
    print(name, len(g), int(g.no_focos.sum()), os.path.getsize(p) // 1024, 'kB', 'meses', int((g.ano * 100 + g.mes).min()), int((g.ano * 100 + g.mes).max()))
