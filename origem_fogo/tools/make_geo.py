"""Builds app/data/geo/ (boundary and grid layers of the Fishnet map) and its index.json.

    python tools/make_geo.py                                   # ufs.json from the outline_<UF>.json files already in app/data
    python tools/make_geo.py --biomas biomas.json              # adds the biome layer
    python tools/make_geo.py --grid <dir with grid_<UF>.json>  # adds the hexagon background grid

Files (all EPSG:4326, simplified for the web):
* ufs.json         GeoJSON FeatureCollection, one feature per state, properties {"uf": "PA"}
* biomas.json      GeoJSON FeatureCollection, properties {"bioma": "AMZ"|"CER"|"CAAT"|"MAT"|"PMP"|"PTN"}
* grid_<UF>.json   {"uf", "cell_m", "cells": [[hex_id, lon, lat], ...]}  every hexagon of the state (also the empty ones)
* municipalities are not copied: the page reads app/data/outline_<UF>.json (key "muni") only when zoomed in
* index.json       {"ufs": bool, "biomas": bool, "muni": bool, "grid": [UF, ...]}  what the page may offer
"""
import argparse
import json
import shutil
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / 'app' / 'data'
GEO = APP / 'geo'


def dump(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--biomas')
    ap.add_argument('--grid')
    a = ap.parse_args()
    GEO.mkdir(parents=True, exist_ok=True)
    ix_path = GEO / 'index.json'
    ix = json.loads(ix_path.read_text(encoding='utf-8')) if ix_path.exists() else {}
    feats = []
    for f in sorted(APP.glob('outline_??.json')):
        st = json.loads(f.read_text(encoding='utf-8'))['state']
        feats.append({'type': 'Feature', 'properties': {'uf': f.stem[-2:]}, 'geometry': st['geometry']})
    (GEO / 'ufs.json').write_text(dump({'type': 'FeatureCollection', 'features': feats}), encoding='utf-8')
    ix.update(ufs=bool(feats), muni=bool(feats))
    print(f'ufs.json: {len(feats)} states, {(GEO / "ufs.json").stat().st_size / 1e3:.0f} KB')
    if a.biomas:
        shutil.copyfile(a.biomas, GEO / 'biomas.json')
        ix['biomas'] = True
        print(f'biomas.json: {(GEO / "biomas.json").stat().st_size / 1e3:.0f} KB')
    if a.grid:
        ufs = []
        for f in sorted(Path(a.grid).glob('grid_??.json')):
            shutil.copyfile(f, GEO / f.name)
            ufs.append(f.stem[-2:])
        ix['grid'] = ufs
        print(f'grid: {len(ufs)} states, {sum((GEO / f"grid_{u}.json").stat().st_size for u in ufs) / 1e6:.1f} MB')
    ix.setdefault('biomas', False)
    ix.setdefault('grid', [])
    ix_path.write_text(dump(ix), encoding='utf-8')
    print('index.json:', ix)


if __name__ == '__main__':
    main()
