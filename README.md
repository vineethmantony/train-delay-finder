# Zugspätze

A static website in German, English and French, live at https://vineethmantony.github.io/zugspaetze/. No server code, accounts or tracking. Open `index.html` to use it on your computer.

## Put it online

Upload everything in this folder to any static web host, such as your own web space, Netlify, Cloudflare Pages or GitHub Pages. `index.html` must be at the top level. The `tools` folder and this file are optional.

## Files

- `index.html`: the page, its styles and its code
- `lang.js`: all texts in German, English and French; add `?lang=en` or `?lang=fr` to the address to link to a language
- `data.js`: delay statistics per train, July 2024 to 25 December 2026
- `days/`: one file per destination with daily average delays of every direct connection
- `history.js`: yearly punctuality per station since 2015 and for Germany since 2010
- `fonts/`: Barlow (SIL Open Font License)
- `logo.svg`, `favicon.svg`, `favicon-32.png`, `icon-180.png`: logo and icons
- `tools/checks.csv`: when the source checked the live feed (date, hour, number of stations)
- `tools/build_data.py`: rebuilds `data.js` from newer records

## Update the data

The numbers are a snapshot and do not update by themselves. You need Python and `pip install duckdb`.

1. Download the monthly `data-YYYY-MM.parquet` files from the `monthly_data_releases` folder of https://github.com/Statophobia/deutsche-bahn-data
2. Run `python tools/build_data.py "path/to/files/*.parquet" data.js 2027-02-01`. The date is the first day to leave out. This also rebuilds `days/`. First add the new check times to `tools/checks.csv`; they are in the names of the `data/<date>/*_fchg_<hour>.xml` files of the same repository. Days without an entry are left out. Then, in `index.html`, change the `?v=` value after `data.js` and `VER` so browsers load the new files (the same goes for `lang.js`), and set `DAYS` to the number of days from 1 July 2024 up to the date you used.

March 2025 is nearly empty in that source. The included `data.js` has it rebuilt from raw files, but a fresh build will not.
After a timetable change, update `NEW` in the script, `LAST` in `index.html` and the 13 December 2026 texts in `index.html`.

## How the numbers are made

- About 5.6 million stops of long-distance trains at about 100 larger stations, 1 July 2024 to 25 December 2026. March 2025 was rebuilt from raw files, December 2026 is patchy, and hours without delay updates are left out.
- The source stores "0 minutes late" when it never collected a live report. A stop therefore only counts if the source checked the live feed within 9 hours after it (`tools/checks.csv`), and trips with four or more stops that are all exactly on time are left out.
- A train's history counts only while it kept the same number and ran within 45 minutes of its latest known time. Early arrivals count as 0 minutes. Cancelled trips are counted separately.
- Weekdays on which a train runs come from the last four months. Trains with fewer than five trips are hidden when better-documented ones exist.
- Chance of arriving in time: share of trips in the last 12 months (all trips if there are fewer than 30) that arrived by then. Cancelled trips count as not arrived. Tested on September to November 2026 with earlier data only: where 90 to 95% was shown, 93% arrived in time.
- Calendar: past days are real averages of the direct trains on the chosen connection. Future days are the weekday average of its current trains with half of the usual month effect. In a 12-month test the weekday helped a little and the month only slightly.
- Refund share: 25% from 60 minutes and 50% from 120 minutes, averaged over all trips. Exceptions such as storms and the 4 euro minimum are not included.

## Credits to keep

- Deutsche Bahn Timetables API data, CC BY 4.0, collected by [deutsche-bahn-data](https://github.com/piebro/deutsche-bahn-data) and its [fork](https://github.com/Statophobia/deutsche-bahn-data)
- Station figures 2015 to 2024: [Bundestag document 21/2573](https://dserver.bundestag.de/btd/21/025/2102573.pdf)
- National figures: Deutsche Bahn reports, compiled by [rashedrana](https://github.com/rashedrana/deutsche-bahn-performance-analysis)

This is not an official Deutsche Bahn product.
