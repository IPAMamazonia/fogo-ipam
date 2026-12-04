# Earth Engine scripts of the 2026-12-01 run

Scripts exactly as used to export the origin tables on 2026-12-01 (mbsa queue). They import
`ee_profiles.init` from the local `brazil-fire` checkout and write the IPAM assets below; adjust
`init()` and paths before reusing them.

| File | What it does | Output folder (`projects/ee-ipam/assets/IPAM/FOGO/…`) |
|---|---|---|
| `munilib.py` | Municipality tables, origin = `fire_origin_point` (R = 0) | `ORIGEM_MUNI_V1` |
| `munilib2.py` | Same, origin zone (R ≤ 0.1); shared constants (remaps, assets) | `ORIGEM_MUNI_V2` |
| `palib2.py` / `palib2b.py` | Pará, 10 km hex grid, origin zone R ≤ 0.1 (suffix `_v2` / `_v2b`) | `ORIGEM_PA_HEX10KM_V1` |
| `palib3.py` | Pará, 10 km hex grid, origin point R = 0 (suffix `_v3`) | `ORIGEM_PA_HEX10KM_V1` |
| `brlib.py` + `ufinfo.json` | Each other state, 10 km hex grid, R = 0 (`origin_hex10km_<UF>_AAAA_MM_v3`) | `ORIGEM_BR_HEX10KM_V1` |
| `hexlib50.py` | Brazil, 50 km hex grid, R ≤ 0.1 (not submitted) | `ORIGEM_GRID50KM_V1` |
| `submit_*.py` | Submit the routes to mbsa, newest month first, `max_attempts=2` | |
| `perfire.py` | Prototype: one row per fire (mode of class/municipality, mean lon/lat) | `ORIGEM_PA_HEX10KM_V1` |
| `distinct.py` | Check: distinct fire clusters per month in Pará | `ORIGEM_PA_HEX10KM_V1` |
| `dl_loop_muni.py` | Download loop: finished assets → local CSVs every 3 min | |
| `wait_year.py`, `ufinfo.py` | Helpers (wait for a year of CSVs; UF codes and bounding boxes) | |

Fast hex selection (Wallace's idea): paint the state into an image, `reduceRegions(max)` at 1 km over the hexes of
its bounding rectangle, keep `max == 1`. This replaced `filterBounds(state polygon)`, which stalled the tasks.

Counts are origins per hexagon × municipality × land cover × tenure (`countDistinct(fire_cluster_id)`), not
distinct fires; with R ≤ 0.1 the sum is about 2.6–2.8 × the distinct fires in Pará (2025_01: 9 737 vs 3 808;
2026_09: 10 558 vs 3 759).
