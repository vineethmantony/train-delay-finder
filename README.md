# Zugspätze

A static website in German, live at https://vineethmantony.github.io/zugspaetze/. No server code, accounts or tracking. Open `index.html` to use it on your computer.

## Put it online

Upload everything in this folder to any static web host, such as your own web space, Netlify, Cloudflare Pages or GitHub Pages. `index.html` must be at the top level. The `tools` folder and this file are optional.

## Files

- `index.html`: the page, its styles and its code
- `data.js`: delay statistics per train, July 2024 to 25 December 2026
- `history.js`: yearly punctuality per station since 2015 and for Germany since 2010
- `fonts/`: Barlow (SIL Open Font License)
- `tools/build_data.py`: rebuilds `data.js` from newer records, using the station numbers in `tools/stations.json`

## Update the data

The numbers are a snapshot and do not update by themselves. You need Python and `pip install duckdb`.

1. Download the monthly `data-YYYY-MM.parquet` files from the `monthly_data_releases` folder of https://github.com/Statophobia/deutsche-bahn-data
2. Run `python tools/build_data.py "path/to/files/*.parquet" data.js 2027-02-01`. The date is the first day to leave out.

March 2025 is nearly empty in that source. The included `data.js` has it rebuilt from raw files, but a fresh build will not.
After a timetable change, update `NEW` in the script, `LAST` in `index.html` and the 13 December 2026 texts in `index.html`.

## Credits to keep

- Deutsche Bahn Timetables API data, CC BY 4.0, collected by the deutsche-bahn-data project
- Station figures 2015 to 2024: Bundestag document 21/2573
- Typical ticket prices: vzbv price monitoring, June 2024 to April 2026 (constants `PRICE` and `ROUTE` in `index.html`)
- National figures: Deutsche Bahn reports, compiled by rashedrana/deutsche-bahn-performance-analysis

This is not an official Deutsche Bahn product.
