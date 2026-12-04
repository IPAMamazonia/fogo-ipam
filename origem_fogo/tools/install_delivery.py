"""Installs a data delivery with biome and cover x tenure ("completo2") into app/data/<recorte>/.

    python tools/install_delivery.py --recorte r0 --tables <dir with origin_tabelas.json> --fishnet <dir with fishnet_<UF>_<YYYY>.json>          # dry run
    python tools/install_delivery.py --recorte r0 --tables ... --fishnet ... --write

Inputs (made outside the repository by the data session):
* origin_tabelas.json: state_month, muni_month, bioma_month, uf_bioma_month, muni_bioma_month, cross_uf_bioma_month
  (long format, counts of fire events; classes = the first of each event).
* fishnet_<UF>_<YYYY>.json (fmt "x"): {"uf","year","cell_m","kind","fmt","bioma_cod","cells":[[hex, lon, lat, bioma, {"YYYY_MM": {"<cover*10+tenure>": n}}]]}.

Output (only files whose content changed are written; nothing outside <out>/<recorte>/ and <out>/cuts.json is touched):
* origin_data.json  meta + state_month + muni_month + muni_names + bioma tables (loaded at start)
* muni_bioma.json   municipality x biome rows (loaded only when a biome is chosen)
* fishnet_<UF>_<YYYY>.json  copied as they come
* cuts.json         recortes available

V3 (origin from the start hotspots of the event, ST-DBSCAN; same files as completo2 variant E, only the numbers and their meaning change):

    python tools/install_delivery.py --recorte r0 --v3 --tag v3c1              # dry run; folders found under --root
    python tools/install_delivery.py --recorte r0 --v3 --tag v3c1 --write

  V3 goes to app/data/v3_<recorte>/ (V2 stays in r0/r01), cuts.json gets version=v3 and status=processing (page shows "processando");
  --complete marks the series as complete and makes V3 the default of the page.

  --v3 looks for <root>/tabelas_v3_<tag>_<recorte>/ and <root>/fishnet_hex_v3_<tag>_ano_<recorte>/ (ESQUEMA_V3.md of the data session), writes
  meta.origin_src = "focos" (the Metodologia tab then describes the origin by start hotspots; events may have no scar), keeps the source named in the
  tables' meta (fonte), and sets no buffer / reliable_from (there is no burned area any more). Every event is provisional (the last 6 months of
  R <= 0.1 can change), and the page note says so.

Checks: events in the tables = events in the fishnet files, by UF and month; table totals by dimension agree.
"""
import argparse
import collections
import hashlib
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'src'))
import aggregate  # noqa: E402

NOTE = {'r0': 'Brasil · janela de origem: só o início (0%) · 1 evento de fogo = 1 origem, contado no mês em que começou.',
        'r01': 'Brasil · janela de origem: primeiros 10% do evento de fogo · 1 evento de fogo = 1 origem, contado no mês em que começou.'}
NOTE_V3 = {'r0': 'Brasil · origem pelos focos de início do evento de fogo (só o início, 0%) · 1 evento de fogo = 1 origem, contado no mês em que começou. Os últimos 6 meses são provisórios.',
           'r01': 'Brasil · origem pelos focos de início do evento de fogo (primeiros 10% do evento) · 1 evento de fogo = 1 origem, contado no mês em que começou. Os últimos 6 meses são provisórios.'}
DEFAULT_ROOT = 'C:/Users/wallace.silva/Documents/fire_origin_preliminar'


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--recorte', required=True, choices=['r0', 'r01'])
    ap.add_argument('--tables')
    ap.add_argument('--fishnet')
    ap.add_argument('--v3', action='store_true', help='V3 delivery (origin from start hotspots, ST-DBSCAN): finds the folders by --root and --tag')
    ap.add_argument('--tag', default='v3c1')
    ap.add_argument('--complete', action='store_true', help='V3: the series is complete (status ready, and V3 becomes the default of the page); without it the page marks V3 as "processando"')
    ap.add_argument('--root', default=DEFAULT_ROOT)
    ap.add_argument('--out', default=str(HERE / 'app' / 'data'))
    ap.add_argument('--reliable-from', default=None)
    ap.add_argument('--buffer', type=int, default=7)
    ap.add_argument('--ref-year', type=int, action='append', default=[])
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    if a.v3:
        a.tables = a.tables or str(Path(a.root) / f'tabelas_v3_{a.tag}_{a.recorte}')
        a.fishnet = a.fishnet or str(Path(a.root) / f'fishnet_hex_v3_{a.tag}_ano_{a.recorte}')
    if not (a.tables and a.fishnet):
        ap.error('--tables and --fishnet are required (or use --v3)')
    v3 = a.v3

    if not (Path(a.tables) / 'origin_tabelas.json').exists():
        sys.exit(f'origin_tabelas.json not found in {a.tables} (the delivery is not there yet?)')
    tb = json.loads((Path(a.tables) / 'origin_tabelas.json').read_text(encoding='utf-8'))
    tm = tb['meta']
    months = [f'{m // 100}_{m % 100:02d}' for m in tm['meses']]
    print(f"tabelas: {tm['eventos']} eventos, {months[0]}..{months[-1]} ({len(months)} meses)")

    # --- fishnet files
    files = sorted(Path(a.fishnet).glob('fishnet_??_????.json'))
    if not files:
        sys.exit('no fishnet_<UF>_<YYYY>.json in --fishnet')
    years, cm, biocod = collections.defaultdict(list), {}, None
    fsum = collections.Counter()
    for f in files:
        d = json.loads(f.read_text(encoding='utf-8'))
        if d.get('fmt') != 'x':
            sys.exit(f'{f.name}: fmt {d.get("fmt")!r}, expected "x"')
        years[d['uf']].append(int(d['year']))
        cm[d['uf']] = d['cell_m']
        biocod = d['bioma_cod']
        for c in d['cells']:
            for ym, v in c[4].items():
                fsum[(d['uf'], ym)] += sum(v.values())
    # --- checks
    tsum = collections.Counter()
    for uf, y, m, dim, c, n in tb['state_month']:
        if dim == 'l':
            tsum[(uf, f'{y}_{m:02d}')] += n
    bad = [k for k in set(fsum) | set(tsum) if fsum.get(k, 0) != tsum.get(k, 0)]
    for dim in ('l', 't'):
        s = sum(n for r in tb['state_month'] if r[3] == dim for n in [r[5]])
        if s != tm['eventos']:
            sys.exit(f'state_month dim {dim}: {s} != {tm["eventos"]}')
    print(f'fishnet x tabela de estados (UF-mês): {"OK" if not bad else "DIFERE em " + str(len(bad)) + " " + str(sorted(bad)[:5])} '
          f'({len(fsum)} UF-mês, {len(files)} arquivos, {len(years)} UFs)')
    if bad:
        sys.exit(1)

    # --- origin_data.json
    used = {int(r[0]) for r in tb['muni_month']}
    import pandas as pd
    mun = pd.read_csv(HERE / 'data_raw' / 'municipios.csv').to_dict('records')
    muni_names = {int(m['muni']): [m['name'], m['uf']] for m in mun if int(m['muni']) in used}
    first = months[0]
    ri = int(first[:4]) * 12 + int(first[5:]) - 1 + a.buffer
    meta = {
        'generated': tm.get('generated', ''), 'demo': False,
        'source': (tm.get('fonte') or 'focos-st-dbscan-output') if v3 else 'projects/mapbiomas-workspace/FOGO/MONITORAMENTO/fire_monitor_trajetory_v1',
        'months': months, 'lulc': aggregate.LULC_11_NAMES, 'tenure': aggregate.TENURE_NAMES, 'lulc_groups': aggregate.LULC_GROUPS,
        'fishnet': {'crs': 'EPSG:3857', 'ufs': sorted(years), 'cell_m': cm, 'layout': 'x', 'fmt': 'x',
                    'years': {u: sorted(v) for u, v in years.items()}, 'bioma': True, 'cross': True},
        'bioma': biocod, 'unit': 'event', 'tenure_overlays': {}, 'n_fires': tm['eventos'],
        'buffer': 0 if v3 else a.buffer, 'reliable_from': None if v3 else (a.reliable_from or f'{ri // 12}_{ri % 12 + 1:02d}'),
        'reference_years': sorted(a.ref_year),
        'note': (NOTE_V3 if v3 else NOTE)[a.recorte] + f' Dados de {int(first[5:])}/{first[:4]} a {int(months[-1][5:])}/{months[-1][:4]}.',
    }
    if v3:
        meta['origin_src'] = 'focos'
        meta['tag'] = a.tag
        meta['sem_bioma'], meta['sem_muni'] = tm.get('sem_bioma'), tm.get('sem_muni')
    data = {'meta': meta, 'state_month': tb['state_month'], 'muni_month': tb['muni_month'], 'muni_names': muni_names,
            'bioma_month': tb['bioma_month'], 'uf_bioma_month': tb['uf_bioma_month'],
            'cross_uf_bioma_month': tb['cross_uf_bioma_month']}
    stage = Path(tempfile.mkdtemp(prefix='fogo_inst_'))
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'), default=int)
    (stage / 'origin_data.json').write_text(dump(data), encoding='utf-8')
    (stage / 'muni_bioma.json').write_text(dump(tb['muni_bioma_month']), encoding='utf-8')
    for f in files:
        (stage / f.name).write_bytes(f.read_bytes())

    key = ('v3_' if v3 else '') + a.recorte      # folder and key in cuts.json: r0, r01 (V2) | v3_r0, v3_r01 (V3)
    final = Path(a.out) / key
    new = {p.name: md5(p) for p in stage.iterdir()}
    old = {p.name: md5(p) for p in final.iterdir()} if final.exists() else {}
    changed = sorted(n for n in new if old.get(n) != new[n])
    gone = sorted(set(old) - set(new))
    print(f'{len(new)} arquivos; mudam: {len(changed)} ({sum((stage / n).stat().st_size for n in changed) / 1e6:.1f} MB); '
          f'sumiriam (arquivos antigos do recorte): {len(gone)}')
    if not a.write:
        print('Dry run: nada escrito. Use --write.')
        return
    final.mkdir(parents=True, exist_ok=True)
    for n in changed:
        (final / n).write_bytes((stage / n).read_bytes())
    for n in gone:           # layout files of the previous delivery (cells_<UF>.json, cross.json, ...)
        (final / n).unlink()
    cj = Path(a.out) / 'cuts.json'
    cuts = json.loads(cj.read_text(encoding='utf-8')) if cj.exists() else {'default': 'r0', 'cuts': {}}
    cuts['cuts'][key] = {'ufs': len(years), 'first': months[0], 'last': months[-1], 'unit': 'event'}
    if v3:
        cuts['cuts'][key].update(origin_src='focos', version='v3', status='ready' if a.complete else 'processing')
        if a.complete:
            cuts['default'] = key
    cj.write_text(json.dumps(cuts, separators=(',', ':')), encoding='utf-8')
    print(f'Escrito em {final}' + (f' | cuts.json: {key} status={cuts["cuts"][key]["status"]}, default={cuts["default"]}' if v3 else ''))


if __name__ == '__main__':
    main()
