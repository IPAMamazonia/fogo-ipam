"""Bioma view of the page: copies the draft by-biome tables and fishnets into app/data/br/ and builds the outlines.

Input (draft folders, read only):
  --tabelas   origin_bioma.json  {meta, bioma_month [bioma,y,m,dim,cls,n], uf_bioma_month [uf,bioma,y,m,dim,cls,n]}
  --fishnets  folder with fishnet_<AMZ|CER|CAAT|MAT|PMP|PTN>.json (5 km squares, format of aggregate.fishnet)
  --brasil    fishnet_BR.json (5 km squares, whole country); aggregated here to --brasil-km (25 km) so the page can open it
  --biomas    biomas5000.json (IBGE 1:5,000,000 polygons: cod, polygons[[exterior, hole...]]), only for the outlines
Output (app/data/br/): bioma.json, fishnet_<codigo>.json, fishnet_BR.json (coarse), and app/data/outline_<codigo>.json.
Checks: sum of the by-UF-and-biome table == state_month of origin_data.json; sum of each fishnet == bioma_month.
Dry run by default; --write saves.   python tools/bioma_build.py --tabelas ... --fishnets ... --brasil ... --biomas ... [--write]
"""
import argparse, json, sys
from pathlib import Path

NAMES = {'AMZ': 'Amazônia', 'CER': 'Cerrado', 'CAAT': 'Caatinga', 'MAT': 'Mata Atlântica', 'PMP': 'Pampa', 'PTN': 'Pantanal'}
ROOT = Path(__file__).resolve().parents[1]


def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def coarse(cells, k):
    """5 km squares -> squares k times larger (ix, iy are floor(x / cell), so integer division is exact)."""
    agg = {}
    for ix, iy, per in cells:
        c = agg.setdefault((ix // k, iy // k), {})
        for ym, v in per.items():
            t = c.setdefault(ym, {'l': {}, 't': {}})
            for d in 'lt':
                for cl, n in v[d].items():
                    t[d][cl] = t[d].get(cl, 0) + n
    return [list(key) + [per] for key, per in sorted(agg.items())]


def fish_sum(cells):
    s = {}
    for row in cells:
        for ym, v in row[-1].items():
            for d in 'lt':
                for c, n in v[d].items():
                    s[(ym, d, str(c))] = s.get((ym, d, str(c)), 0) + n
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tabelas', required=True); ap.add_argument('--fishnets', required=True)
    ap.add_argument('--brasil'); ap.add_argument('--biomas'); ap.add_argument('--brasil-km', type=int, default=25)
    ap.add_argument('--data', default=str(ROOT / 'app' / 'data')); ap.add_argument('--write', action='store_true')
    o = ap.parse_args()
    data = Path(o.data); br = data / 'br'
    tb = load(o.tabelas); ok = True
    # 1) tables: UF x biome sums must equal state_month
    sm = {}
    for uf, y, m, d, c, n in load(br / 'origin_data.json')['state_month']:
        sm[(uf, y, m, d, c)] = sm.get((uf, y, m, d, c), 0) + n
    ub = {}
    for uf, b, y, m, d, c, n in tb['uf_bioma_month']:
        ub[(uf, y, m, d, c)] = ub.get((uf, y, m, d, c), 0) + n
    diff = {k: (sm.get(k, 0), ub.get(k, 0)) for k in set(sm) | set(ub) if sm.get(k, 0) != ub.get(k, 0)}
    print(f'UF x bioma vs state_month: {len(diff)} diferenças em {len(sm)} chaves; total {sum(sm.values())} vs {sum(ub.values())}')
    ok &= not diff
    bm = {}
    for b, y, m, d, c, n in tb['bioma_month']:
        bm[(b, y, m, d, c)] = n
    chk = {}
    for uf, b, y, m, d, c, n in tb['uf_bioma_month']:
        chk[(b, y, m, d, c)] = chk.get((b, y, m, d, c), 0) + n
    print('bioma_month == soma de uf_bioma_month:', bm == chk); ok &= bm == chk
    # 2) fishnets
    out = {}
    for code in NAMES:
        fn = load(Path(o.fishnets) / f'fishnet_{code}.json')
        s = fish_sum(fn['cells'])
        t = {}
        for (b, y, m, d, c), n in bm.items():
            if b == code:
                t[(f'{y}_{m:02d}', d, str(c))] = n
        same = s == t
        print(f'fishnet {code}: {len(fn["cells"])} células, soma == tabela: {same}'); ok &= same
        out[f'fishnet_{code}.json'] = json.dumps(fn, separators=(',', ':'))
    if o.brasil:
        fb = load(o.brasil); cells = coarse(fb['cells'], o.brasil_km // 5)
        tot = {}
        for b, y, m, d, c, n in tb['bioma_month']:
            tot[(f'{y}_{m:02d}', d, str(c))] = tot.get((f'{y}_{m:02d}', d, str(c)), 0) + n
        same = fish_sum(cells) == tot
        print(f'Brasil {o.brasil_km} km: {len(cells)} células, soma == tabelas: {same}'); ok &= same
        out['fishnet_BR.json'] = json.dumps({'uf': 'BR', 'cell_m': 5000.0 * (o.brasil_km // 5), 'kind': 'square', 'cells': cells}, separators=(',', ':'))
    # 3) outlines (state = polygon of the biome; muni = inner lines)
    ol = {}
    if o.biomas:
        from shapely.geometry import Polygon, mapping
        from shapely.ops import unary_union
        geo = {}
        for b in load(o.biomas):
            if b['cod'] in NAMES:
                geo[b['cod']] = unary_union([Polygon(p[0], p[1:]).buffer(0) for p in b['polygons']]).simplify(0.015, preserve_topology=True)

        def feat(g):
            m = mapping(g)
            m = json.loads(json.dumps(m)); return {'type': 'Feature', 'properties': {}, 'geometry': m}

        def r3(x):
            return json.loads(json.dumps(x), parse_float=lambda s: round(float(s), 3))
        empty = {'type': 'FeatureCollection', 'features': []}
        for code, g in geo.items():
            ol[f'outline_{code}.json'] = json.dumps({'state': r3(feat(g)), 'muni': empty}, separators=(',', ':'))
        ol['outline_BR.json'] = json.dumps({'state': r3(feat(unary_union(list(geo.values())).simplify(0.02))),
                                            'muni': r3({'type': 'FeatureCollection', 'features': [feat(g) for g in geo.values()]})}, separators=(',', ':'))
    meta = dict(tb['meta']); meta['names'] = NAMES
    meta['fishnet'] = {'biomas': {c: 5000.0 for c in NAMES}, 'brasil_cell_m': 5000.0 * (o.brasil_km // 5) if o.brasil else None}
    bj = json.dumps({'meta': meta, 'bioma_month': tb['bioma_month'], 'uf_bioma_month': tb['uf_bioma_month']}, ensure_ascii=False, separators=(',', ':'))
    print('arquivos:', {'bioma.json': round(len(bj) / 1e6, 2), **{k: round(len(v) / 1e6, 2) for k, v in {**out, **ol}.items()}}, 'MB')
    if not ok:
        sys.exit('checagens falharam: nada gravado')
    if not o.write:
        print('dry-run: use --write para gravar'); return
    (br / 'bioma.json').write_text(bj, encoding='utf-8')
    for k, v in out.items():
        (br / k).write_text(v, encoding='utf-8')
    for k, v in ol.items():
        (data / k).write_text(v, encoding='utf-8')
    print('gravado em', br)


if __name__ == '__main__':
    main()
