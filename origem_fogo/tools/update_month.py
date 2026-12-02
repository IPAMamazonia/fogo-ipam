"""Monthly update of the page data (sharded fishnet, one recorte).

    python tools/update_month.py --recorte r0 data_raw/origin_hex10km_*_v3.csv            # dry run
    python tools/update_month.py --recorte r0 --write data_raw/origin_hex10km_*_v3.csv   # writes

Reads ALL the hexagon CSVs of the series (columns hex_id, lon, lat, muni, lulc11,
tenure, n, year, month), checks them and writes ``<out>/<recorte>/`` with
origin_data.json, cells_<UF>.json and fishnet_<UF>_<YYYY>.json. Without --write
nothing is written (it only prints the checks and which files would change).
The checks: sum of the cells == sum of the state table (both dimensions), every
month between the first and the last has data, UFs present, no unknown UF.
Anything outside ``<out>/<recorte>/`` is never touched; the output folder is
rewritten only for the files whose content changed (git stays small).
"""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'src'))
sys.path.insert(0, str(HERE / 'tools'))
import aggregate  # noqa: E402
import build_from_csv as bfc  # noqa: E402

NOTE = {'r0': 'Brasil · janela de origem: só o início (0%) · 1 evento de fogo = 1 origem, contado no mês em que começou.',
        'r01': 'Brasil · janela de origem: primeiros 10% do evento de fogo · 1 evento de fogo = 1 origem, contado no mês em que começou.'}


def checks(df, by_state):
    errs, warns = [], []
    ms = sorted({(int(y), int(m)) for y, m in df[['year', 'month']].itertuples(index=False)})
    a, b = ms[0], ms[-1]
    full = [(y, m) for y in range(a[0], b[0] + 1) for m in range(1, 13) if a <= (y, m) <= b]
    miss = [m for m in full if m not in set(ms)]
    if miss:
        errs.append(f'months without any row: {miss}')
    ufs = set(df['uf'].unique())
    if '--' in ufs:
        errs.append(f"{int((df['uf'] == '--').sum())} rows with unknown UF")
    lack = sorted(set(aggregate.UF_BY_CODE.values()) - ufs)
    if lack:
        warns.append(f'UFs without any row: {lack}')
    for dim, col in (('l', 'lulc11'), ('t', 'tenure')):
        s = by_state[by_state['dim'] == dim]['n'].sum()
        if s != df['n'].sum():
            errs.append(f'state table ({dim}) {s} != rows {df["n"].sum()}')
    # UF x month gaps (months with no row for a UF can be real zeros: only reported)
    have = set(df.groupby(['uf', 'year', 'month']).size().index)
    gaps = {uf: sum(1 for m in full if (uf, *m) not in have) for uf in sorted(ufs - {'--'})}
    g = ', '.join(f'{u}={n}' for u, n in gaps.items() if n)
    warns.append('UF-months without rows (may be real zeros): ' + (g or 'none'))
    return errs, warns, (a, b)


def sums_from_files(out, uf_years):
    """Re-read the written fishnet files and sum counts per (uf, month, dim)."""
    tot = {}
    for uf, years in uf_years.items():
        for y in years:
            for ym, rows in json.loads((out / f'fishnet_{uf}_{y}.json').read_text()).items():
                for row in rows:
                    _, l, t = row.split('|')
                    for dim, v in (('l', l), ('t', t)):
                        tot[(uf, ym, dim)] = tot.get((uf, ym, dim), 0) + sum(int(p.split('x')[1]) for p in v.split('.') if p)
    return tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('csv', nargs='+')
    ap.add_argument('--recorte', required=True, choices=['r0', 'r01', 'r005'])
    ap.add_argument('--out', default=str(HERE / 'app' / 'data'))
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--hex-width', type=float, default=bfc.HEX_WIDTH_M)
    a = ap.parse_args()

    df = aggregate.load_grid([pd.read_csv(p) for p in a.csv])
    by_state, _ = aggregate.tables(df)
    errs, warns, (m0, m1) = checks(df, by_state)
    print(f'{len(df)} rows · {int(df["n"].sum())} events · {m0[0]}-{m0[1]:02d} .. {m1[0]}-{m1[1]:02d}')
    for w in warns:
        print('  aviso:', w)
    for e in errs:
        print('  ERRO:', e)
    if errs:
        sys.exit(1)

    final = Path(a.out) / a.recorte
    stage = Path(tempfile.mkdtemp(prefix='fogo_stage_'))
    munis = pd.read_csv(HERE / 'data_raw' / 'municipios.csv').to_dict('records')
    ufs = {uf: a.hex_width for uf in sorted(df['uf'].unique()) if uf != '--'}
    aggregate.write_page_data(df, stage, munis=munis, fishnet_ufs=ufs, layout='year', unit='event')
    d = json.loads((stage / 'origin_data.json').read_text(encoding='utf-8'))
    d['meta']['note'] = NOTE[a.recorte]
    (stage / 'origin_data.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

    # verify what was written (not only the in-memory frame)
    tot = sums_from_files(stage, d['meta']['fishnet']['years'])
    st = {}
    for uf, y, m, dim, c, n in d['state_month']:
        st[(uf, f'{y}_{m:02d}', dim)] = st.get((uf, f'{y}_{m:02d}', dim), 0) + n
    bad = [k for k in set(tot) | set(st) if tot.get(k, 0) != st.get(k, 0)]
    print(f'soma células x tabela de estados: {"OK" if not bad else "DIFERE em " + str(len(bad))} ({len(tot)} UF-mês-dim)')
    if bad:
        sys.exit(1)

    new = {p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in stage.iterdir()}
    old = {p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in final.iterdir()} if final.exists() else {}
    changed = sorted(n for n in new if old.get(n) != new[n])
    gone = sorted(set(old) - set(new))
    size = sum((stage / n).stat().st_size for n in changed)
    print(f'{len(new)} arquivos; mudam: {len(changed)} ({size / 1e6:.1f} MB); sumiriam: {len(gone)}')
    for n in changed[:12]:
        print('   ~', n)
    if not a.write:
        print('Dry run: nada escrito. Use --write.')
        return
    final.mkdir(parents=True, exist_ok=True)
    for n in changed:
        (final / n).write_bytes((stage / n).read_bytes())
    print(f'Escrito em {final}')


if __name__ == '__main__':
    main()
