"""Keep each fire (fire_cluster_id) only in the first month it appears, per cut. Writes pa_fire_first/."""
import glob, os, sys
import numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LAST = int(sys.argv[1]) if len(sys.argv) > 1 else 209912
os.makedirs(B + '/pa_fire_first', exist_ok=True)
for c in ('r0', 'r01'):
    df = pd.concat(pd.read_csv(f) for f in glob.glob(f'{B}/pa_fire/origin_fire_PA_*_{c}.csv'))
    df['ym'] = df.year * 100 + df.month; df = df[df.ym <= LAST].sort_values('ym')
    g = df.groupby('cluster'); d = np.hypot((df.lon - g.lon.transform('first')) * 110, (df.lat - g.lat.transform('first')) * 111)
    rep = df.duplicated('cluster'); k = df[~rep]
    print(c, 'rows', len(df), 'unique', len(k), 'repeat %', round(rep.mean() * 100, 1), '| max km from first', round(d.max(), 1), '| >20 km', int((d > 20).sum()))
    t = df.t if 't' in df else df.year * 12 + df.month; print('   max span months', int((t - t.groupby(df.cluster).transform('min')).max()))
    for (y, m), x in k.groupby(['year', 'month']): x.drop(columns='ym').to_csv(f'{B}/pa_fire_first/origin_fire_PA_{y}_{m:02d}_{c}.csv', index=False)
    js = k[k.month <= 9].groupby('year').size(); print('   jan-set', js.to_dict())
    for q in ((2025, 1), (2026, 1), (2025, 9), (2026, 9)): print('   ', q, 'all', ((df.year == q[0]) & (df.month == q[1])).sum(), 'first', ((k.year == q[0]) & (k.month == q[1])).sum())
    x = k[(k.year == 2026) & (k.month <= 9)]; print('   2026 lulc %', (x.lulc11.value_counts(normalize=True) * 100).round(1).head(3).to_dict())
