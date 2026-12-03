"""Builds app/data/geo/ (boundary and grid layers of the Fishnet map) and its index.json.

    python tools/make_geo.py --src <dir>     # dir = limites_mapa_piloto1 (biomas.geojson, ufs.geojson, municipios/<UF>.geojson, hex10km/<UF>.json)
    python tools/make_geo.py                 # only ufs.json, from the outline_<UF>.json files already in app/data

Output (EPSG:4326, properties reduced to what the page reads):
* geo/ufs.json         FeatureCollection, properties {"uf": "PA"}
* geo/biomas.json      FeatureCollection, properties {"bioma": "AMZ"|"CER"|"CAAT"|"MAT"|"PMP"|"PTN"}
* geo/muni/<UF>.json   FeatureCollection, properties {"muni": 1501402, "n": "Belém"}; read only when zoomed in or a municipality is chosen
* geo/grid_<UF>.json   {"uf", "cell_m", "cells": [[hex_id, lon, lat], ...]}  every hexagon of the state (also the empty ones)
* geo/index.json       {"ufs": bool, "biomas": bool, "muni": bool, "grid": [UF, ...]}  what the page may offer
"""
import argparse
import json
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / 'app' / 'data'
GEO = APP / 'geo'


def dump(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def fc(feats):
    return {'type': 'FeatureCollection', 'features': feats}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src')
    a = ap.parse_args()
    GEO.mkdir(parents=True, exist_ok=True)
    ix_path = GEO / 'index.json'
    ix = load(ix_path) if ix_path.exists() else {}
    if not a.src:
        feats = [{'type': 'Feature', 'properties': {'uf': f.stem[-2:]}, 'geometry': load(f)['state']['geometry']}
                 for f in sorted(APP.glob('outline_??.json'))]
        (GEO / 'ufs.json').write_text(dump(fc(feats)), encoding='utf-8')
        ix.update(ufs=bool(feats))
    else:
        src = Path(a.src)
        feats = [{'type': 'Feature', 'properties': {'uf': f['properties']['SIGLA_UF']}, 'geometry': f['geometry']}
                 for f in load(src / 'ufs.geojson')['features']]
        (GEO / 'ufs.json').write_text(dump(fc(feats)), encoding='utf-8')
        feats = [{'type': 'Feature', 'properties': {'bioma': f['properties']['sigla']}, 'geometry': f['geometry']}
                 for f in load(src / 'biomas.geojson')['features']]
        (GEO / 'biomas.json').write_text(dump(fc(feats)), encoding='utf-8')
        (GEO / 'muni').mkdir(exist_ok=True)
        n = 0
        for f in sorted((src / 'municipios').glob('??.geojson')):
            fs = [{'type': 'Feature', 'properties': {'muni': int(g['properties']['CD_MUN']), 'n': g['properties']['NM_MUN']}, 'geometry': g['geometry']}
                  for g in load(f)['features']]
            n += len(fs)
            (GEO / 'muni' / f'{f.stem}.json').write_text(dump(fc(fs)), encoding='utf-8')
        grid = []
        for f in sorted((src / 'hex10km').glob('??.json')):
            d = load(f)
            (GEO / f'grid_{f.stem}.json').write_text(dump({'uf': d['uf'], 'cell_m': d['cell_m'], 'cells': d['cells']}), encoding='utf-8')
            grid.append(f.stem)
        ix.update(ufs=True, biomas=True, muni=True, grid=grid)
        print(f'{n} municipios, {len(grid)} grades')
    ix.setdefault('biomas', False)
    ix.setdefault('muni', False)
    ix.setdefault('grid', [])
    ix_path.write_text(dump(ix), encoding='utf-8')
    tot = sum(p.stat().st_size for p in GEO.rglob('*.json'))
    print('index.json:', ix, f'| geo total {tot / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
