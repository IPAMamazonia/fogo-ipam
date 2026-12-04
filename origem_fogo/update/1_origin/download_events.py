"""Baixa os pacotes V4 concluídos (ORIGEM_BR_FIRE_V4) para br_fire_v4\\*.csv, pelas ids de br/task_ids_fire_v4.csv.
Loop a cada 5 min até todos os pacotes estarem baixados ou terminarem vazios; registra falhas reais em logs/dl_v4.log (não reenvia).
Só lê o EE e o mbsa. Uso: python -W ignore dl_v4.py   (ONCE=1: uma passada)"""
import sys, os, csv, time
import pandas as pd, ee, mbsa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import B, init_ee
OUT = B + '/br_fire_v4'; os.makedirs(OUT, exist_ok=True)
COLS = ['cluster', 'year', 'month', 'uf', 'muni0', 'bioma0', 'lon0', 'lat0', 'npx0', 'h0', 'muni01', 'bioma01', 'lon01', 'lat01', 'npx01', 'h01']
LOG = open(B + '/logs/dl_v4.log', 'a', encoding='utf-8')


def log(*a): LOG.write(time.strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(map(str, a)) + '\n'); LOG.flush()


def direct():
    p = B + '/br/direto_v4.csv'
    return {r['asset'] for r in csv.DictReader(open(p))} if os.path.exists(p) else set()


def substituidos():
    p = B + '/br/substituidos_v4.csv'
    return {r['asset'] for r in csv.DictReader(open(p))} if os.path.exists(p) else set()


def empties():
    p = B + '/logs/status_v4_direto.csv'
    return {r['asset'] for r in csv.DictReader(open(p))} if os.path.exists(p) else set()


init_ee(); sa = mbsa.Client(); log('START')
rows = {}
for r in csv.DictReader(open(B + '/br/task_ids_fire_v4.csv')): rows[r['asset']] = r['task_id']
while True:
    try:
        st = {t['id']: (t['state'], str(t.get('errorMessage') or '')) for t in sa.iter_tasks() if t['id'] in set(rows.values())}
        pend = 0; failed = []
        for asset, tid in rows.items():
            nm = asset.split('WS_IPAM-FOGO_')[-1]; p = f'{OUT}/{nm}.csv'
            if os.path.exists(p): continue
            if asset in substituidos(): continue          # pacote antigo substituído por outro sem jan/2019 (br\substituidos_v4.csv)
            s, err = st.get(tid, ('NA', ''))
            if asset in direct():                       # exportado direto pela wallace (direto_v4.py): vale o asset no EE; vazio = sem evento
                try: ee.data.getAsset(asset); s = 'SUCCEEDED'
                except Exception:
                    if asset in empties(): continue
                    pend += 1; continue
            if s == 'SUCCEEDED':
                feats, tok = [], None
                while True:
                    res = ee.data.listFeatures({'assetId': asset, 'pageSize': 5000, **({'pageToken': tok} if tok else {})})
                    feats += [f['properties'] for f in res.get('features', [])]; tok = res.get('nextPageToken')
                    if not tok: break
                df = pd.DataFrame(feats)
                for c in COLS:
                    if c not in df.columns: df[c] = None
                df[COLS].to_csv(p + '.tmp', index=False); os.replace(p + '.tmp', p); log('CSV', nm, 'rows', len(df))
            elif s == 'FAILED':
                if 'empty' not in err.lower(): failed.append((nm, err[:120])); pend += 1   # 'Table is empty' = mês sem evento, não é falha
            else: pend += 1
        done = sum(os.path.exists(f'{OUT}/{a.split("WS_IPAM-FOGO_")[-1]}.csv') for a in rows)
        log('PASSADA baixados', done, 'de', len(rows), 'pendentes/falhas', pend, 'falhas reais', len(failed))
        for f in failed: log('FALHA', *f)
        if not pend: log('FIM'); break
    except Exception as e:
        log('ERR', str(e)[:200])
    if os.environ.get('ONCE'): break
    time.sleep(300)
