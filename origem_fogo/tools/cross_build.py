"""Origins by state x month x group (n natural 1-4, a anthropic 5-9, o other) x tenure: app/data/<cut>/cross.json.
usage: cross_build.py CUT_DIR file.csv [...]"""
import json
import sys

import pandas as pd

out, files = sys.argv[1], sys.argv[2:]
UF = {11: 'RO', 12: 'AC', 13: 'AM', 14: 'RR', 15: 'PA', 16: 'AP', 17: 'TO', 21: 'MA', 22: 'PI', 23: 'CE', 24: 'RN', 25: 'PB',
      26: 'PE', 27: 'AL', 28: 'SE', 29: 'BA', 31: 'MG', 32: 'ES', 33: 'RJ', 35: 'SP', 41: 'PR', 42: 'SC', 43: 'RS', 50: 'MS',
      51: 'MT', 52: 'GO', 53: 'DF'}
df = pd.concat(pd.read_csv(f) for f in files)
df['uf'] = (df.muni // 100000).astype(int).map(UF)
df['g'] = df.lulc11.map(lambda c: 'n' if 1 <= c <= 4 else 'a' if 5 <= c <= 9 else 'o')
g = df.groupby(['uf', 'year', 'month', 'g', 'tenure']).n.sum().reset_index()
rows = [[r.uf, int(r.year), int(r.month), r.g, int(r.tenure), int(r.n)] for r in g.itertuples()]
json.dump(rows, open(out + '/cross.json', 'w'), separators=(',', ':'))
print(out, len(g), int(g.n.sum()))
