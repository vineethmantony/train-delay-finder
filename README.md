# Zugspätze

A static website in German and English, live at https://zugspaetze.de/. No server code, accounts or tracking. Open `index.html` to use it on your computer.

## Put it online

Upload everything in this folder to any static web host, such as your own web space, Netlify, Cloudflare Pages or GitHub Pages. `index.html` must be at the top level. The `tools` folder and this file are optional.

## Files

- `index.html`: the page, its styles and its code
- `impressum.html`: legal notice and privacy
- `lang.js`: all texts in German and English; add `?lang=en` or `?lang=de` to the address to link to a language
- `data.js`: delay statistics per train since July 2024
- `days/`: one file per destination with daily average delays of every direct connection
- `old.js`: the same for trains that no longer run, loaded only when needed
- `history.js`: yearly punctuality per station since 2015 and for Germany since 2010
- `fonts/`: Barlow (SIL Open Font License)
- `logo.svg`, `favicon.svg`, `favicon-48.png`, `favicon-192.png`, `favicon.ico`, `icon-180.png`: logo and icons
- `tools/`: scripts for the daily update

## Update the data

`.github/workflows/update.yml` does this every morning (and on demand under Actions, "Update data"):

1. `tools/fetch.py` loads new records from the full archive. Finished months come from its processed files, the current month from its raw timetable answers.
2. `tools/build_data.py` rebuilds `data.js`, `days/` and the 2025 and 2026 station figures in `history.js`.
3. `tools/accuracy.py`, `tools/publish_check.py` and `tools/page_test.py` check the forecast, compare the new data with the published data and open the page. If one of them fails, nothing is published.

The result of the last run is in `tools/last_run.txt`. To switch the job off, open Actions, "Update data", and choose "Disable workflow".

After a timetable change, update `NEW` in `tools/build_data.py` and `LAST` in `index.html`.

## How the numbers are made

- Connections with two changes are only searched where there are fewer than four other connections. They use the same method; both changes together were not tested separately.
- Connections with one change: the past arrival delays of the first train and the past departure delays of the second give the chance of making the change (with the chosen minimum time). A missed train counts with up to five later ones within 4 hours. A cancelled first train counts as not arrived. Tested on about 42,000 journeys in September 2026 with earlier data only: where 85% was predicted, 85% of the changes worked.
- About 7 million stops of long-distance trains since 1 July 2024: about 100 larger stations at first, all stations since November 2025. Hours in which the archive has no records are missing; in early December 2026 these are many.
- The source partly stores "0 minutes late" when a live report is missing. Hours full of exact zeros and trips with four or more stops that are all exact zeros are left out.
- A train's history counts only while it kept the same number and ran within 45 minutes of its latest known time. Early arrivals count as 0 minutes. Cancelled trips are counted separately.
- Weekdays on which a train runs come from the last four months. Trains with fewer than five trips are hidden when better-documented ones exist.
- Chance of arriving in time: share of trips in the last 12 months (all trips if there are fewer than 30) that arrived by then. Cancelled trips count as not arrived. Every run tests this on the last six full months with earlier data only; see `tools/last_run.txt`.
- Calendar: past days are real averages of the direct trains on the chosen connection. Future days are the weekday average of its current trains with half of the usual month effect. In a 12-month test the weekday helped a little and the month only slightly.
- Refund share: 25% from 60 minutes and 50% from 120 minutes, averaged over all trips. Exceptions such as storms and the 4 euro minimum are not included.

## Credits to keep

- Deutsche Bahn Timetables API data, CC BY 4.0, collected by [deutsche-bahn-data](https://github.com/piebro/deutsche-bahn-data)
- Station figures 2015 to 2024: [Bundestag document 21/2573](https://dserver.bundestag.de/btd/21/025/2102573.pdf)
- National figures: Deutsche Bahn reports, compiled by [rashedrana](https://github.com/rashedrana/deutsche-bahn-performance-analysis)

This is not an official Deutsche Bahn product.
