"""LEITURA: foto do estado das tarefas V4 em logs\status_v4_<data_hora>.csv (task_id,asset,state,err) e contagem por estado."""
import sys, csv, time, os, collections
import mbsa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import B, init_ee
ids = {}
for r in csv.DictReader(open(B + '/br/task_ids_fire_v4.csv')): ids[r['task_id']] = r['asset']
rows = [(t['id'], ids[t['id']], t['state'], str(t.get('errorMessage') or '')[:200].replace('\n', ' ')) for t in mbsa.Client().iter_tasks() if t['id'] in ids]
p = f'{B}/logs/status_v4_{time.strftime("%Y%m%d_%H%M")}.csv'
with open(p, 'w', newline='', encoding='utf-8') as f: w = csv.writer(f); w.writerow(['task_id', 'asset', 'state', 'err']); w.writerows(rows)
print(p, dict(collections.Counter(r[2] for r in rows)), '| de', len(ids), 'pacotes enviados')
