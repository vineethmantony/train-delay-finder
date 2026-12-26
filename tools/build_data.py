"""Build data.js from monthly stop-level parquet files (DB Timetables API, CC BY 4.0)."""
import os, duckdb, json, sys, itertools, collections
src, out, today = sys.argv[1], sys.argv[2], sys.argv[3]
NEW = '2026-12-13'          # timetable change
c = duckdb.connect()
c.sql(f"""create table s as select station, train_name as nm, coalesce(final_destination_station,'') as dest, is_canceled as x, train_line_ride_id as rid,
  arrival_planned_time as ap, arrival_change_time as ac, departure_planned_time as dp,
  coalesce(arrival_planned_time,departure_planned_time) as t, delay_in_min as d,
  regexp_extract(train_line_ride_id,'^(-?\\d+)-(\\d{{10}})$',1) as h,
  try_strptime('20'||regexp_extract(train_line_ride_id,'-(\\d{{10}})$',1),'%Y%m%d%H%M') as st
  from read_parquet('{src}',union_by_name=true)
  where train_type in ('ICE','IC','EC','ECE','FLX','RJ','RJX','TGV','NJ','EN') and time < '{today}'""")
# hours in which most trains show exactly 0 min delay = delay updates were never collected
c.sql("""create table bad as select t::date as d0, hour(t) as h0 from s group by 1,2
  having count(*)>=25 and avg((d=0)::int)>=0.6""")
tot = c.sql("select count(*) from s").fetchall()[0][0]
# The source stores "0 min late" when no live report was collected. A stop only counts if the source checked
# the live feed within 9 hours after it (tools/checks.csv: date, hour, stations checked).
checks = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'checks.csv')
c.sql(f"create table k as select d::date::timestamp+to_hours(h) as at from read_csv('{checks}') where n>=40 order by 1")
# trips with four or more stops, all exactly on time to the minute, are missing reports too
c.sql("""create table zero as select rid from (select rid, x, d, ap, ac from s) group by 1 having count(*)>=4 and not bool_or(x) and bool_and(d=0 and (ac is null or ac=ap))""")
c.sql("""create table g as select s.*, bad.d0 is not null or z.rid is not null or k.at is null or date_diff('minute',s.t,k.at)>=540 as skip
  from s asof left join k on s.t<k.at left join bad on s.t::date=d0 and hour(s.t)=h0 left join zero z on z.rid=s.rid where s.st is not null order by nm""")

import datetime as D
print('rows', tot, 'skipped', c.sql("select count(*) from g where skip").fetchall()[0][0])
end = D.datetime.fromisoformat(today); newd = D.datetime.fromisoformat(NEW)
P = [D.datetime(2000,1,1), end-D.timedelta(days=365), end-D.timedelta(days=90)]
M0 = (2024, 7); mi = lambda d: (d.year-M0[0])*12+d.month-M0[1]; NM = mi(end)+1
stations = {}; sid = lambda n: stations.setdefault(n, len(stations)); trains = []
mode = lambda v: collections.Counter(v).most_common(1)[0][0]
mins = lambda x, m0: int((x-m0).total_seconds()//60)
def stat(v):                                   # v: (delay or None if cancelled)
    q = [z for z in v if z is not None]
    return [round(sum(q)/len(q),1) if q else 0]+[sum(lo<=z<hi for z in q) for lo,hi in ((0,6),(6,20),(20,60),(60,120),(120,1e9))]+[len(v)-len(q)]
def weekdays(v):                               # per weekday the trip started (Monday first): trips, average delay
    w = [[z for _, z, d in v if d == i and z is not None] for i in range(7)]
    return [[len(q), round(sum(q)/len(q)) if q else 0] for q in w]
STEPS = [0, 5, 10, 15, 20, 30, 45, 60, 90, 120]
def reach(v):                                  # trips counted (last 12 months if at least 30, else all), then how many were at most STEPS minutes late; cancelled trips never count as arrived
    y = [z for d, z, _ in v if d >= P[1]]
    y = y if len(y) >= 30 else [z for _, z, _ in v]
    return [len(y)] + [sum(z is not None and z <= s for z in y) for s in STEPS]
def runs_on(rs):                               # weekdays the train ran in the last 120 days as bits, Monday = 1; None if unclear
    days = {r[3].date() for r in rs if r[3] >= end-D.timedelta(days=120)}
    if len(days) < 20: return None
    k = [sum(d.weekday() == i for d in days) for i in range(7)]
    return sum(1 << i for i in range(7) if k[i] >= .2*max(k))
names = [r[0] for r in c.sql("select distinct nm from g order by 1").fetchall()]
for nm in names:
    rs = c.execute("select nm,strftime(st,'%H%M')||dest,rid,st,station,ap,dp,ac,x,skip from g where nm=? order by st,t",[nm]).fetchall()
    rides = {r[2] for r in rs}; days = {r[3].date() for r in rs}
    groups = {nm: rs}
    if len(rides) > 1.3*len(days):             # name is a line, not one train: split by start time and destination
        groups = collections.defaultdict(list)
        for r in rs: groups[r[1]].append(r)
    for rs in groups.values():
        last = max(r[3] for r in rs); cur = last >= newd
        lim = newd if cur else last-D.timedelta(days=120)
        ref = [r for r in rs if r[3] >= lim]
        info = collections.defaultdict(lambda: [[], [], set()])
        for r in ref:
            o = info[r[4]]; m0 = r[3].replace(hour=0, minute=0)
            if r[5]: o[0].append(mins(r[5],m0))
            if r[6]: o[1].append(mins(r[6],m0))
            o[2].add(r[2])
        need = .15*len({r[2] for r in ref})
        stops = {k: (mode(v[0]) if v[0] else None, mode(v[1]) if v[1] else None) for k, v in info.items() if len(v[2]) >= need}
        if len(stops) < 2: continue
        order = sorted(stops, key=lambda k: stops[k][0] if stops[k][0] is not None else stops[k][1])
        hist = {k: [] for k in order}; runs = collections.defaultdict(set)
        for r in rs:
            k = r[4]
            if k not in stops: continue
            if r[3] >= lim: runs[k].add(r[2])
            if r[9] or not r[5] or stops[k][0] is None: continue
            # same number at a very different time is a different train: ignore
            if abs(mins(r[5], r[3].replace(hour=0, minute=0))-stops[k][0]) > 45: continue
            if r[8]: hist[k].append((r[5], None, r[3].weekday()))
            elif r[7]: hist[k].append((r[5], max(0, mins(r[7], r[5])), r[3].weekday()))
        if max(len(v) for v in hist.values()) < 5: continue
        L = []
        for k in order:
            mon = [[] for _ in range(NM)]
            for d, z, _ in hist[k]:
                if z is not None and 0 <= mi(d) < NM: mon[mi(d)].append(z)
            L.append([sid(k), *stops[k], *[stat([z for d, z, _ in hist[k] if d >= p]) for p in P],
                      [round(sum(v)/len(v)) if len(v) >= 3 else -1 for v in mon] if hist[k] else 0,
                      weekdays(hist[k]) if cur and hist[k] else 0,
                      reach(hist[k]) if cur and hist[k] else 0])
        bad = [[i, j] for (i, a), (j, b) in itertools.combinations(enumerate(order), 2) if not runs[a] & runs[b]]
        t = {'n': nm, 's': L}
        if cur and (m := runs_on(rs)) is not None and m != 127: t['d'] = m
        if not cur: t['l'] = last.strftime('%Y-%m')
        if bad: t['x'] = bad
        trains.append(t)
def month_factors():
    """Factor per calendar month for all stations together, every year counting the same."""
    q = "from g where not skip and not x and ap is not null and ac is not null and ap >= '2024-07-01'"
    m = c.sql(f"select mo, avg(a) from (select month(ap) as mo, year(ap) as y, avg(least(180, greatest(0, date_diff('minute', ap, ac)))) as a {q} group by 1,2) group by 1 order by 1").fetchall()
    g = sum(a for _, a in m)/12
    return [round(a/g, 2) for _, a in m]
def route_calendars(names, folder):
    """One file per destination: for every direct origin the average arrival delay of each day since 1 July 2024,
    one character per day ('#' = 0 min, blank = no train recorded)."""
    day0 = D.date(2024, 7, 1); n = (end.date()-day0).days; idx = {s: i for i, s in enumerate(names)}
    os.makedirs(folder, exist_ok=True)
    c.sql("""create table legs as select a.station as o, b.station as z, a.dp::date as d, avg(least(180, greatest(0, date_diff('minute', b.ap, b.ac)))) as v
      from g a join g b on a.rid = b.rid and a.dp < b.ap where not a.x and not b.x and not b.skip and b.ac is not null and a.dp >= '2024-07-01' group by 1,2,3""")
    out = collections.defaultdict(dict)
    for o, z, d, v in c.sql("select * from legs").fetchall():
        k = (d-day0).days
        if o in idx and z in idx and 0 <= k < n:
            out[idx[z]].setdefault(idx[o], [' ']*n)[k] = chr(35+min(56, round(v)))
    for z in range(len(names)):
        rows = {o: ''.join(s) for o, s in sorted(out[z].items()) if n-s.count(' ') >= 20}
        open(os.path.join(folder, f'{z}.js'), 'w', encoding='utf-8').write(f'(window.CAL??={{}})[{z}]='+json.dumps(rows, separators=(',', ':'))+';\n')
    print(sum(len(v) for v in out.values()), 'direct connections with daily values')
mm = c.sql("select min(t)::date, max(t)::date from g where t>='2024-07-01'").fetchall()[0]
used = c.sql("select count(*) from g where not skip").fetchall()[0][0]
data = {'from': str(mm[0]), 'to': str(mm[1]), 'rows': used, 'stations': list(stations), 'month': month_factors(), 'trains': trains}
open(out, 'w', encoding='utf-8').write('window.DATA='+json.dumps(data, ensure_ascii=False, separators=(',', ':'))+';\n')
print(len(trains), 'trains', len(stations), 'stations', 'old', sum('l' in t for t in trains), 'rows', used)
route_calendars(list(stations), os.path.join(os.path.dirname(os.path.abspath(out)), 'days'))
