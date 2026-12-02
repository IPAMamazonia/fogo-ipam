"""Hotspots (AQUA_M-T, monthly CSV) -> data/focos_pa.json and focos_br.json: rows [muni, year, month, lulc11, n]."""
import json, os, sys, pandas as pd
P = sys.argv[1]; OUT = sys.argv[2]
L = {'Formação Florestal':1,'Formação Savânica':2,'Formação Campestre':3,'Campo Alagado e Área Pantanosa':4,'Pastagem':5,'Agricultura':6,'Silvicultura':7,'Mosaico de Usos':8,'Outros':10}
df = pd.read_csv(P, usecols=['ano','mes','uf','cod_municipio','nivel_1_1','satelite_ref','no_focos'])
assert set(df.satelite_ref) == {'AQUA_M-T'}; df = df[df.ano >= 2019]; df['c'] = df.nivel_1_1.map(L); assert df.c.notna().all()
g = df.groupby(['cod_municipio','ano','mes','c']).no_focos.sum().round().astype(int).reset_index(); g['c'] = g.c.astype(int)
ym = g.ano * 100 + g.mes; pa = g[(g.cod_municipio // 100000 == 15) & (ym <= 202609)]; br = g[(ym >= 202503) & (ym <= 202609)]
for n, x in (('pa', pa), ('br', br)):
    json.dump(x.values.tolist(), open(f'{OUT}/focos_{n}.json', 'w'), separators=(',', ':')); print(n, len(x), int(x.no_focos.sum()), os.path.getsize(f'{OUT}/focos_{n}.json') // 1024, 'kB')
assert int(g.no_focos.sum()) == int(df.no_focos.sum())
