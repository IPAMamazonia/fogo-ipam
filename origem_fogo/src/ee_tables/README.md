# ee_tables – monthly origin tables in Earth Engine

Origin of a fire = pixels with `fire_origin_zone = 1` (relative propagation time R ≤ 0.1) and `fire_cluster_id > 0` in `fire_monitor_trajetory_v1`. Count = distinct `fire_cluster_id` per group (`countDistinct`, 30 m, `tileScale` 16).

| Route | Units | Group key | Output folder |
|---|---|---|---|
| `muni_table.py` | municipalities (`municipios_2025`) | land cover 1.1 × tenure (7) | `ORIGEM_MUNI_V2` |
| `pa_hex10_table.py` | 10 km hex grid in Pará (pixels outside Pará masked) | municipality × land cover × tenure | `ORIGEM_PA_HEX10KM_V1` |
| `br_hex50_table.py` | 50 km hex grid over Brazil | municipality × land cover × tenure | `ORIGEM_GRID50KM_V1` |

Rows: `muni, uf, lulc11, tenure, n, year, month` (municipality route) or `hex_id, lon, lat, muni, lulc11, tenure, n, year, month` (hex routes). Land cover: MapBiomas Collection 11, year `min(year, 2025)`, remapped to legend 1.1 codes 0–10. Tenure: `Base_Fundiaria_v4_IPAM_semCAR_2026` remapped to 7 classes (default 7 = outros).

Submit with `python submit.py <route> [dry]` (mbsa queue, newest month first, `max_attempts=2`).
