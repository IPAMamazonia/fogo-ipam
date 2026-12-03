# IPAM – Origem do fogo (Fire Origin Analysis, version_01)

🌐 **Live page: [ipamamazonia.github.io/fogo-ipam/origem_fogo/](https://ipamamazonia.github.io/fogo-ipam/origem_fogo/)** (Portuguese, English and Spanish)

Where fires start, and how that compares with all satellite hotspots. The page counts **hotspots** and **origin hotspots** (the start point of each fire event) by **land cover** (MapBiomas Collection 11, legend 1.1) and **land tenure** (7 classes), by state, municipality, year and month, plus ~5 km fishnet maps (Pará first) compared with the previous year and with the mean of earlier years.

Analysis only: it reads the existing origin product [`fire_origin/version_01`](https://github.com/mapbiomas/brazil-fire/tree/main/mapbiomas_fire_monitor/fire_origin/version_01) in the mapbiomas/brazil-fire repository (`fire_monitor_trajetory_v1`) and the monthly AQUA M-T hotspot file; it does not reprocess them. Everything is a **count**, never an area.

## 🧭 What is on the page

| Tab | What it shows | Period |
|---|---|---|
| **Focos de calor** (hotspots) | Every AQUA M-T hotspot, independent of fire trajectory | 2003 – Nov/2026 |
| **Focos de origem** (origin hotspots) | One point per fire event: where it started (1 fire event = 1 origin hotspot) | Jul/2024 – Oct/2026 (Brazil), 2019+ (Pará) |
| **Fishnet (origens)** | ~5 km grid maps of origin hotspots, vs previous year and vs mean | same as origin hotspots |
| **Metodologia** | Definitions, counting rules, inputs, limitations | |

Both count tabs share one layout: numbers by month or year (year chips, dashed mean) → natural / anthropic / other (double ring, donut or 100% bars) → land cover and land tenure cards (ranking, donut, by month, by year) → cover → tenure flow (Sankey and 100% bars) → state and municipality rankings → table. Every chart can be downloaded as PNG or CSV.

**Filters (per tab):** state, municipality, biome (hotspots only), land cover (all legend 1.1 classes), land tenure, and year and month ranges.

- *Focos de calor*: biome, cover and tenure are exact in any combination, because each hotspot carries all three at the same point. The municipality ranking appears with up to 6 years selected.
- *Focos de origem*: cover and tenure are exact **alone**. Together they exist only by cover group (natural, anthropic, other); the page says so when it happens.
- The *Focos de calor* numbers were checked against the original monthly CSV under 5 filter scenarios (62 checks, 0 differences).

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
└── app/                   # static page: index.html (one file, Chart.js + Leaflet) + data/
    └── data/
        ├── focos/         # hotspots: uf.json (state x year x month x cover x tenure x biome), y_<YYYY>.json, m_<UF>.json
        ├── br/ r0/ r01/   # origin hotspots: br = Brazil; r0 / r01 = Pará by origin window (start only / first 10%): origin_data.json, cross.json, fishnet_<UF>.json
        └── munis.json, outline_<UF>.json
```

## 🔥 Definitions

| Term | Meaning |
|---|---|
| Hotspot (foco de calor) | One detection of the reference satellite (AQUA M-T, INPE) |
| Fire event | One `fire_cluster_id` (> 0): hotspots grouped in space and time (ST-DBSCAN) and crossed with monthly burn scars |
| Origin hotspot (foco de origem) | The start point of a fire event, counted once, in the first month it appears |
| Origin class | Most frequent land cover (legend 1.1) and land tenure among the origin pixels of the event; an event on a state border goes to the state with most origin pixels |
| Origin window | "Start only" (R = 0, default) or "first 10% of the event" (R ≤ 0.1) |
| Fishnet cell | 5 000 m square in Web Mercator (true side 4.92–5.00 km in Pará); value = origin hotspots that fall in it |
| vs previous year | Same months of the previous year |
| vs mean | Mean of the same months over all earlier years available (the trajectory product starts in 2019) |
| Natural / anthropic / other | Legend 1.1 classes 1–4 / 5–9 / the rest |

Land-tenure classes: Assentamento, Terra Indígena, Unidade de Conservação, FPND, outras terras públicas, imóveis rurais, outros.

## ⚠️ Known limits and pending items

- Origin hotspots end in Oct/2026 and hotspots in Nov/2026: compare only periods that are complete in both.
- Cover × tenure of **origin** hotspots is available only by cover group; an exact cover-class × tenure table needs the original origin-point CSVs (with the fire event id) for Brazil and Pará.
- The tenure overlay of the map (`tenure_PA.png`) still uses the old colour palette.
- The Fishnet tab keeps a single class filter.
- The trajectory product is version 1; ST-DBSCAN and classification parameters may still change.

## ▶️ How to run

**Hotspots tab** (all hotspots 2003+):

```
python tools/focos_all_build.py <csv-mensal-contagem-focos_de_calor_sat_ref-2003a2026.csv> app/data/focos
```

**Origin hotspots and Fishnet tabs:**

1. Export the origin points of each month (`src/origin_points.py`, `export_month(year, month)`; default output is a table asset in `FOGO/MONITORAMENTO/fire_origin_points_v1`, which works with the mbsa queue), or download them as CSV into `data_raw/`.
2. `python tools/build_from_csv.py data_raw/origin_points_*.csv` writes `app/data/` and `tables/`.

**See the page locally:** `python -m http.server` inside `app/`, then open `http://localhost:8000/`.

**Publishing:** push a branch `claude/<topic>`, open a PR to `main`; after the merge the workflow `.github/workflows/pages.yml` publishes `origem_fogo/app` to GitHub Pages.

## 📚 Data sources

- Origin: `projects/mapbiomas-workspace/FOGO/MONITORAMENTO/fire_monitor_trajetory_v1`
- Land cover: `projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3`
- Land tenure: `projects/ee-ipam/assets/IPAM/FUNDIARIO/Base_Fundiaria_v4_IPAM_semCAR_2026`
- Hotspots: monthly AQUA M-T file `csv-mensal-contagem-focos_de_calor_sat_ref-2003a2026.csv` (INPE reference satellite; BigQuery table `tensorflow-245723.tabelas.focos_calor_fogo_2003_2026`), with land cover (`nivel_1_1`) and land tenure (`fundiaria_n2`) at each point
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
- **2026-12-07** – Metodologia tab rewritten and translated (pt/en/es): two counts, how to use the filters, charts, periods, tenure mapping, limitations, validation; README rewritten (page guide, data layout, known limits).
- **2026-12-08** – Metodologia: new technical section for developers (table flow from the origin product to the page, folders and sizes, bottlenecks, how to redo each step, how to add biome to the hotspot table); simple 4-step figure of how the origin is generated; removed the sections "What the numbers count" and "Charts".
- **2026-12-09** – Focos de calor: biome filter (Amazônia, Cerrado, Mata Atlântica, Caatinga, Pantanal, Pampa) and a card "Focos de calor por bioma"; `tools/focos_all_build.py` writes the biome code as the last column of `uf.json`, `y_<YYYY>.json` and `m_<UF>.json` (`app/data/focos/` 52 → 59 MB). Checked against the CSV: 27 checks in 6 scenarios, 0 differences. Origin hotspots have no biome yet.
- **2026-12-10** – Cover → tenure Sankey (both count tabs): hover shows count and % (of the total, of the cover group and of the tenure class); hovering a flow or a node highlights it and dims the rest; node labels now carry the % of the total.
- **2026-12-11** – Focos de calor, first chart: two new views besides By month / By year: **Cumulative** (month-by-month sum) and **Lines** (not cumulative), both drawing only the years chosen in the chips. Cumulative checked against the CSV (Brazil 2026 Jan–Nov = 135,935).
- **2026-12-12** – By-month chart: a single selected year now draws thicker bars (both count tabs). Cumulative and Lines views draw only the years chosen in the chips (no grey background lines). Cover and tenure cards, views By month / By year: new **Labels and %** button that writes the % (and the value, when there is room) on each bar segment that is large enough.
- **2026-12-13** – PNG download simplified: the saved image keeps only title, subtitle, chart and legend (no view switch, year chips or CSV/PNG buttons); subtitles no longer say "above" / "below".
- **2026-12-14** – Hotspots tab: the Municipality filter now accepts several municipalities (dropdown with search, checkboxes and "clear selection"). Charts, KPIs, cover/tenure classes and the CSV/PNG file names follow the selection; with 2 or more the municipality ranking and table stay visible, restricted to the chosen ones; with exactly 1 they are hidden as before. Changing the state clears the selection. Checked against `m_<UF>.json` (3 municipalities of MT: 160 hotspots, same as the raw data).
- **2026-12-15** – Hotspots tab: new "Labels" button on the first chart (by month, cumulative, lines) that prints the abbreviated hotspot count (e.g. 4.6k, 33k) on each bar or point; narrow bars get the label rotated. Donut charts: larger text (percentages and legend) and the donut + legend block aligned to the left instead of centred.
- **2026-12-16** – Hotspots tab: filter order is now Biome, State, Municipality, Cover, Tenure.
- **2026-12-17** – PNG download in high resolution: charts are redrawn at 4x pixel density before capture (about 5000 px wide for a full card, capped at 8000 px on the longest side) and restored afterwards.
- **2026-12-18** – Hotspots PNG: the saved subtitle is now only the period and the selected territory (biome, state, or the chosen municipalities), without the filter explanations shown on screen.
- **2026-12-19** – PNG download: small arrow inside the PNG button opens a width menu (automatic high resolution, 1000/1600/2400/3200/4800 px or a custom width up to 8000 px). Choosing an option downloads right away; the choice is remembered and used by later clicks on PNG.
- **2026-12-20** – Labels: the label control now has 4 options — None, % only, Value only, or % and value (when it fits) — on the first chart (by month, cumulative, lines) and on the cover/tenure "by month / by year" bars. The % is the share of the bar total (class bars) or of the series total (first chart; cumulative uses the final value).
- **2026-12-21** – PNG width menu now sets the *layout* width of the figure (original, 600, 800, 1000, 1200 px or custom 300–2000), not the pixel count: the card is narrowed temporarily, charts are redrawn and the image is still rendered at up to 4x, so a narrower figure stays high resolution (600 px → 2400 px wide) with proportionally larger text. Map cards keep their original width.
- **2026-12-22** – Hotspots PNG: the saved subtitle now also lists the selected cut — cover and tenure classes (up to 2 names, otherwise "N classes") — after period, years and territory; the explanatory sentence ("Considera o território e o filtro…") is never in the image.
- **2026-12-23** – Colours: the cover class "Outros" (was red) is now grey like the tenure "Outros" (`#A8A8A0`), in every chart, legend and map that uses the cover palette.
- **2026-12-24** – Filters standardised across the Hotspots and Origins tabs: Biome, States (renamed from "Territory"/"State"), Municipality, Cover and Tenure now use the same multi-select (search box, count, "Clear selection"). In Hotspots, Biome and States accept several values and cascade (biomes offered = those of the chosen states, states offered = those of the chosen biomes); municipalities come from all the chosen states and need at least one state. KPIs, charts, ranking/table, CSV/PNG names and the PNG subtitle follow the selection. Checked against `uf.json` and `m_<UF>.json` (e.g. MT+PA = 49,254 hotspots; MT+PA in Amazônia = 44,708; Cuiabá+Belém in Amazônia = 2).
- **2026-12-25** – Fishnet (count mode): darker sequential palette (`#FB9C7D` … `#600806`, was `#FDE0D6` … `#7A1A10`) and a slightly larger minimum hexagon at low zoom, so single-event cells no longer fade into the basemap; legend text turns white from the 4–6 class.
- **2026-12-26** – Fishnet map PNG rewritten: the map is redrawn by hand at up to 4x (basemap tiles fetched at a deeper zoom, cells, state / biome / municipality lines and the tenure overlay, which html2canvas dropped or blurred), with a header (class + count) and a legend (colour scale + the selected cut, e.g. "Pará · Pastagem e Mosaico · out 2026 · Nº de eventos de fogo"). The width menu scales the whole map. Difference mode: the "0" class is now a visible neutral grey (`#8C8C8C`, was `#E3E3E3`).
- **2026-12-27** – Fishnet difference mode: stronger diverging palette (blues `#174A8C` / `#3B86C3` / `#86BDE2`, reds `#F9A27F` / `#E8603F` / `#A8101F`; the pale ±1–2 classes were `#C6DBEF` / `#FCCFBD`), so small differences no longer fade into the basemap.
- **2026-12-28** – Hotspots, first chart: new view "Historical band" — cumulative sum in the year with every year as a thin grey line (labelled at the end), the p10–p90 band and the median of the years before the latest highlighted one, and the chosen years (year chips) highlighted in colour. Month-by-month (the monthly table has no daily data). Follows all filters; CSV has p10, median, p90 and every year.
- **2026-12-29** – (1) First chart of Hotspots and Origins: views are now By month (with a Bars / Lines switch inside it), By year, Cumulative and Historical band — "Lines" is no longer a separate view; Cumulative and Historical band were added to Focos de origem (same code and filters). (2) PNG subtitle simplified in Focos de origem too (period · years · territory · selected cut). (3) "All maps PNG" rebuilt: the new high-resolution maps are joined in one image (up to 3 per row), each with its header and legend.
