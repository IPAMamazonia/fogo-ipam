"""Tabelas da aba FOCOS DE ORIGEM com a dimensão BIOMA, a partir de fires_v3_<r0|r01>_<TAG>.csv (só LÊ; pasta nova tabelas_v3_<OUT>_<cut>/).
Arquivo origin_tabelas.json (formato long como aggregate.tables: dim 'l' cobertura 1.1, 't' fundiário; classe = 1ª de cada evento; n = contagem de EVENTOS):
  state_month      [uf, ano, mês, dim, cls, n]
  muni_month       [muni, ano, mês, dim, cls, n]
  bioma_month     [bioma, ano, mês, dim, cls, n]
  uf_bioma_month  [uf, bioma, ano, mês, dim, cls, n]
  muni_bioma_month [muni, bioma, ano, mês, dim, cls, n]   (município que cruza bioma aparece nos dois)
  cross_uf_bioma_month [uf, bioma, ano, mês, chave, n]    (chave = cobertura*10 + fundiário, cruzado)
Eventos sem bioma/município ficam em 'ND' / 0 (contados em meta.sem_bioma / sem_muni). Uso: python -I -W ignore tabelas_v2.py TAG [--out-tag completo2]"""
import argparse, json, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import B, DATA
ap = argparse.ArgumentParser(); ap.add_argument('tag'); ap.add_argument('--out-tag', default='completo2'); o = ap.parse_args()


def long(df, keys):
    a = df.groupby(keys + ['lulc1']).size().reset_index(name='n').rename(columns={'lulc1': 'cls'}); a.insert(len(keys), 'dim', 'l')
    b = df.groupby(keys + ['tenure1']).size().reset_index(name='n').rename(columns={'tenure1': 'cls'}); b.insert(len(keys), 'dim', 't')
    return pd.concat([a, b], ignore_index=True)


for cut in ('r0', 'r01'):
    out = f'{B}/tabelas_v3_{o.out_tag}_{cut}'; assert not os.path.exists(out), 'pasta já existe: ' + out; os.makedirs(out)
    f = pd.read_csv(f'{B}/br_fire_first/fires_v3_{cut}_{o.tag}.csv')
    sb, sm = int(f.bioma.isna().sum()), int(f.muni.isna().sum())
    f['bioma'] = f.bioma.fillna('ND'); f['muni'] = f.muni.fillna(0).astype(int); f['lulc1'] = f.lulc1.astype(int); f['tenure1'] = f.tenure1.astype(int)
    f['key'] = f.lulc1 * 10 + f.tenure1
    T = ['year', 'month']
    d = {'meta': {'cut': cut, 'eventos': len(f), 'sem_bioma': sb, 'sem_muni': sm, 'meses': sorted((f.year * 100 + f.month).unique().tolist()), 'fonte': f'fires_v3_{cut}_{o.tag}.csv'},
         'state_month': long(f, ['uf'] + T).values.tolist(),
         'muni_month': long(f[f.muni > 0], ['muni'] + T).values.tolist(),
         'bioma_month': long(f, ['bioma'] + T).values.tolist(),
         'uf_bioma_month': long(f, ['uf', 'bioma'] + T).values.tolist(),
         'muni_bioma_month': long(f[f.muni > 0], ['muni', 'bioma'] + T).values.tolist(),
         'cross_uf_bioma_month': f.groupby(['uf', 'bioma'] + T + ['key']).size().reset_index(name='n').values.tolist()}
    # conferência: a soma de cada tabela (por dim) deve ser o total de eventos
    for k in ('state_month', 'bioma_month', 'uf_bioma_month'):
        for dm in 'lt': assert sum(r[-1] for r in d[k] if r[-3 if k != 'x' else -3] == dm) == len(f), (k, dm)
    assert sum(r[-1] for r in d['cross_uf_bioma_month']) == len(f)
    p = f'{out}/origin_tabelas.json'; open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, separators=(',', ':'), default=int))
    print(cut, '| eventos', len(f), '| sem bioma', sb, '| sem município', sm, '| MB', round(os.path.getsize(p) / 1e6, 2), '| linhas', {k: len(v) for k, v in d.items() if k != 'meta'})
