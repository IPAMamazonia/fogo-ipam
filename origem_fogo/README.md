# IPAM – Origem do fogo (Fire Origin Analysis, version_01)

🌐 Live page: [ipamamazonia.github.io/fogo-ipam/origem_fogo/](https://ipamamazonia.github.io/fogo-ipam/origem_fogo/)

Where fires start: number of fire events by **land cover** (MapBiomas Collection 11, legend level 1.1) and by **land tenure** (7 classes) of their origin, by state, municipality and month, plus ~5 km fishnet maps (Pará first) compared with the previous year and with the mean of earlier years.

Analysis only: it reads the existing origin product [`fire_origin/version_01`](https://github.com/mapbiomas/brazil-fire/tree/main/mapbiomas_fire_monitor/fire_origin/version_01) in the mapbiomas/brazil-fire repository (`fire_monitor_trajetory_v1`) and does not reprocess it.

## 🗂️ Folder structure

```
origem_fogo/
├── README.md
├── src/
│   ├── origin_points.py   # Earth Engine: one origin point per fire, with land cover, tenure and municipality
│   ├── ee_tables/         # Earth Engine: monthly tables by municipality and by hex grid (exported as table assets)
│   └── aggregate.py       # pandas: state/municipality x month tables, 5 km fishnet, page data
├── tools/
│   ├── focos_all_build.py # all AQUA M-T hotspots 2003+ -> app/data/focos/ (Focos de calor tab)
│   ├── build_from_csv.py  # origin-point CSVs -> app/data/ and tables/
│   └── make_demo_data.py  # fake data to work on the page (shows a "sample data" banner)
├── data_raw/              # origin-point CSVs and municipality names
├── tables/                # wide CSV tables (one column per class)
└── app/                   # static page (index.html + data/)
```

## 🔥 Definitions

| Term | Meaning |
|---|---|
| Fire | One `fire_cluster_id` (> 0) with at least one `fire_origin_point = 1` pixel in the month |
| Origin class | Land cover (legend 1.1) and land tenure of the origin pixel; if a fire has several origin patches, the largest one counts |
| Fishnet cell | 5 000 m square in Web Mercator (true side 4.92–5.00 km in Pará); value = fire events whose origin falls in it |
| vs previous year | Same months of the previous year |
| vs mean | Mean of the same months over all earlier years available (the trajectory product starts in 2019) |

Land-tenure classes: Assentamento, Terra Indígena, Unidade de Conservação, FPND, outras terras públicas, imóveis rurais, outros.

## ▶️ How to run

1. Export the origin points of each month (`src/origin_points.py`, `export_month(year, month)`; default output is a table asset in `FOGO/MONITORAMENTO/fire_origin_points_v1`, which works with the mbsa queue), or download them as CSV into `data_raw/`.
2. `python tools/build_from_csv.py data_raw/origin_points_*.csv` writes `app/data/` and `tables/`.
3. Open `app/index.html` through a local server (`python -m http.server` in `app/`).

## 📚 Data sources

- Origin: `projects/mapbiomas-workspace/FOGO/MONITORAMENTO/fire_monitor_trajetory_v1`
- Land cover: `projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3`
- Land tenure: `projects/ee-ipam/assets/IPAM/FUNDIARIO/Base_Fundiaria_v4_IPAM_semCAR_2026`
- Municipalities: `projects/mapbiomas-workspace/AUXILIAR/municipios_2025`; names in `data_raw/municipios.csv` from [kelvins/municipios-brasileiros](https://github.com/kelvins/municipios-brasileiros) (MIT)

## 🌐 Page

Published with GitHub Pages from `origem_fogo/app` (workflow `.github/workflows/pages.yml`). Authors: IPAM Amazônia. Land cover from MapBiomas Collection 11; fire trajectory product from MapBiomas Fogo.

## 🕒 Version history

- **v1.0.0 (2026-12-01)** – first version: origin points, tables, fishnet and page; preliminary run for Pará, September 2026 (last month available in the trajectory product).
- **2026-12-02** – tabs reorganised: Focos de calor (all hotspots 2003–2026) | Focos de origem | Fishnet (origens) | Metodologia; class filter (land cover or tenure class) instead of the Recorte switch; ranking/bars/donut switch; axis titles and one font in every chart; pastel land-tenure colours; origin window without the 5% option; Destaques charts (year bars with mean, natural × anthropic) in the tabs (Destaques still opens at `#destaques`).
- **2026-12-03** – Focos de calor tab redone: cover and tenure are two separate filters (any combination is exact, the hotspot table has both at the same point); year and month range sliders; panels in the order numbers (by month or year, mean, extra years) → natural/anthropic/other (donut, bars, double ring) → land cover and land tenure (ranking, bars, donut, stacked by month or year) → cover × tenure → rankings; % on every donut; tenure by cover group as 100% bars instead of two donuts. The "Focos de calor × focos de origem" block and its old data files (`focos_br/pa/t_*.json`, `tools/focos_build.py`) were removed; `data/focos/` now stores the cover × tenure joint.
- **2026-12-04** – Focos de calor: municipality filter (`data/focos/m_<UF>.json`, one file per state with all years) and the cover filter lists every class of legend 1.1. Focos de origem: cover and tenure are two filters (each alone is exact; both together only by cover group, natural/anthropic/other × tenure, with a notice) and the year and month selects became range sliders (also the months in Fishnet). Destaques (bulletin / PDF, `#destaques`) was removed.
- **2026-12-05** – Focos de origem: same month / year chart as Focos de calor (year chips, dashed mean line); natural / anthropic / other card with double ring as default, donut and 100% bars. Focos de calor: cover and tenure cards offer ranking, donut, by month and by year; year and month sliders can be dragged from either end (also when both handles are on the same year); earthier land-tenure colours; plain header in the cover × tenure table.
- **2026-12-06** – Focos de origem laid out like Focos de calor (numbers by month/year → natural/anthropic/other → cover → tenure → cover × tenure → states and municipalities → table; cover and tenure cards with ranking, donut, by month, by year); every "nº de eventos de fogo" / "nº de origens" became "nº de focos de origem"; top-10 cover × tenure table removed under the Sankey. Focos de calor numbers checked against the source CSV for 5 filter combinations (62 checks, no difference).
