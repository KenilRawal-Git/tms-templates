# TMS Templates

Transport Made Simple's design tools in one place. Everything runs in the browser, with nothing to install.

- **`/`** – the TMS Templates home page.
- **`/route-studio/`** – Route Studio: timetables, route maps, departure boards, fare charts and bus guides in the Central Connect style.
- **`/document-builder/`** – the Document Builder: notices, letters, posters, documents, café menus and presentations for TMS, Central Connect, Simonds and Café Connect.

## Data
- `bods/` – BODS timetables for Central Connect (rebuilt weekly), plus the Hedingham and Konectbus timetables bundled in `hedingham-konectbus.json`.
- `bods-extra/` – the Hedingham and Konectbus timetables, kept outside the weekly rebuild; `tools/refresh.py` adds them back after every run.
- `naptan/` – NaPTAN stops by area. `mapdata/` – OpenStreetMap squares around every stop.

## Weekly refresh
`.github/workflows/refresh.yml` runs `tools/refresh.py` every Monday morning (or from Actions › *Refresh timetables and stops* › *Run workflow*). Settings are in `config.json`.
