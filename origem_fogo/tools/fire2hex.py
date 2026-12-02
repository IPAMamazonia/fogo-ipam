"""1 fogo = 1 origem: per-fire tables -> hex tables in the page builder format.

    python fire2hex.py pa_fire\\origin_fire_PA_2026_09_r0.csv [...]

Each fire (one row: cluster, lulc11, tenure, muni = modes of its origin pixels; lon, lat = mean of
its origin pixels) goes to the hexagon whose centroid is nearest to (lon, lat). Output: one CSV per
input, pa_fire\\origin_hexfire_PA_AAAA_MM_<cut>.csv with hex_id, lon, lat (hex centroid), muni,
lulc11, tenure, n (number of fires), year, month.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent.parent
CENT = pd.read_csv(HERE / 'pa' / 'hex10km_PA_centroids.csv')
LAT0 = np.radians(CENT.lat.mean())
TREE = cKDTree(np.c_[CENT.lon * np.cos(LAT0), CENT.lat])


def convert(path):
    df = pd.read_csv(path)
    df = df.dropna(subset=['lon', 'lat'])
    df = df[pd.to_numeric(df['muni'], errors='coerce').fillna(0).astype(int) // 100000 == 15]
    _, i = TREE.query(np.c_[df.lon * np.cos(LAT0), df.lat])
    df['hex_id'] = CENT.hex_id.values[i]
    df['hlon'] = CENT.lon.values[i]
    df['hlat'] = CENT.lat.values[i]
    for c in ('muni', 'lulc11', 'tenure', 'year', 'month'):
        df[c] = pd.to_numeric(df[c], errors='coerce').fillna(0).astype(int)
    out = (df.groupby(['hex_id', 'hlon', 'hlat', 'muni', 'lulc11', 'tenure', 'year', 'month']).size()
             .rename('n').reset_index().rename(columns={'hlon': 'lon', 'hlat': 'lat'}))
    out = out[['hex_id', 'lon', 'lat', 'muni', 'lulc11', 'tenure', 'n', 'year', 'month']]
    dst = Path(path).with_name(Path(path).name.replace('origin_fire_PA_', 'origin_hexfire_PA_'))
    out.to_csv(dst, index=False)
    print(dst.name, 'fires', len(df), 'distinct', df.cluster.nunique(), 'hexes', out.hex_id.nunique())


if __name__ == '__main__':
    for p in sys.argv[1:]:
        convert(p)
