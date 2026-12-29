"""Punctuality per route and year. 2022 to 2024 from the Bahn-Vorhersage archive (ODbL), 2025 and 2026 from the current source.
Usage: trend.py <archive folder> <folder with month-*.parquet> (needs stops.json from archive_check.py). Writes tools/trend.json"""
import duckdb, json, sys
import pyarrow as pa
A, B = sys.argv[1:3]
C = {'Berlin':('Berlin Hbf',3700),'Hamburg':('Hamburg Hbf',1850),'München':('München Hbf',1500),'Köln':('Köln Hbf',1080),'Frankfurt':('Frankfurt(Main)Hbf',770),'Stuttgart':('Stuttgart Hbf',630),
 'Düsseldorf':('Düsseldorf Hbf',620),'Leipzig':('Leipzig Hbf',610),'Dortmund':('Dortmund Hbf',590),'Essen':('Essen Hbf',580),'Bremen':('Bremen Hbf',570),'Dresden':('Dresden Hbf',560),'Hannover':('Hannover Hbf',540),
 'Nürnberg':('Nürnberg Hbf',520),'Duisburg':('Duisburg Hbf',500),'Bonn':('Bonn Hbf',330),'Münster':('Münster(Westf)Hbf',320),'Karlsruhe':('Karlsruhe Hbf',310),'Mannheim':('Mannheim Hbf',310),'Augsburg':('Augsburg Hbf',300),
 'Kassel':('Kassel-Wilhelmshöhe',200),'Freiburg':('Freiburg(Breisgau) Hbf',230),'Mainz':('Mainz Hbf',220),'Erfurt':('Erfurt Hbf',215),'Rostock':('Rostock Hbf',210),'Würzburg':('Würzburg Hbf',130),'Ulm':('Ulm Hbf',130),'Göttingen':('Göttingen',120),'Heidelberg':('Heidelberg Hbf',160)}
c = duckdb.connect(); c.sql("set timezone='UTC'")
names = json.load(open(A+'/stops.json')); nametab = pa.table({'i': [int(k) for k in names], 'st': list(names.values())})
city = pa.table({'city': list(C), 'st': [v[0] for v in C.values()]}); c.sql("create table ci as select * from city"); c.sql("create table nm as select * from nametab")
c.sql(f"""create table a as select category||' '||number k, trip_id::varchar r, st, is_arrival arr, (time_schedule::timestamptz at time zone 'Europe/Berlin')::timestamp t, delay/60.0 z, is_cancelled x from read_parquet('{A}/archive-*.parquet') join nm on stop_id=i""")
c.sql(f"""create table b as select train_type||' '||train_number k, regexp_replace(id,'-\\d+$','') r, station st, unnest([true,false]) arr, unnest([ap,dp]) t, unnest([(epoch(ac)-epoch(ap))/60.0, 0]) z, unnest([ax,dx]) x from read_parquet('{B}/month-*.parquet')""")
def run(t):
    c.sql(f"create or replace table bad as select t::date d, hour(t) h from {t} where arr and t is not null and not x group by 1,2 having (count(*)>=25 and avg((z=0)::int)>=.6) or (count(*)>=50 and avg((z=0)::int)>=.45)")
    c.sql(f"create or replace table dep as select k, r, city, t from {t} join ci using(st) where not arr and t is not null")
    c.sql(f"create or replace table ar as select k, r, city, t, z, x from {t} join ci using(st) left join bad on t::date=d and hour(t)=h where arr and t is not null and d is null")
    return c.sql("""select o, d, year(t), count(*), round(avg((not x and z<6)::int),4), count(distinct date_trunc('month',t)) from (
      select distinct dep.city o, ar.city d, dep.k, dep.t dt, ar.t, ar.z, ar.x from dep join ar on dep.k=ar.k and dep.r=ar.r and ar.t>dep.t and ar.t<dep.t+interval 14 hour and dep.city<>ar.city) group by 1,2,3""").fetchall()
old, new = run('a'), run('b'); O = {(o, d, y): (n, p, m) for o, d, y, n, p, m in old}; N = {(o, d, y): (n, p, m) for o, d, y, n, p, m in new}
out = {}
for o, d in sorted({k[:2] for k in O} | {k[:2] for k in N}):
    v = {}; p, q = O.get((o, d, 2025)), N.get((o, d, 2025))
    if not p or not q or abs(p[1]-q[1]) > .04: continue  # the sources must agree where both exist
    for y in range(2022, 2027):
        r = (N if y >= 2025 else O).get((o, d, y))
        if r and r[0] >= 300 and r[2] >= 9: v[y] = [r[0], round(100*r[1])]
    if len(v) >= 3: out[f'{o}|{d}'] = v
json.dump(out, open('tools/trend.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
both = [(O[k], N[k]) for k in O if k in N and k[2] == 2025 and O[k][0] >= 300 and N[k][0] >= 300]
print(len(out), 'routes; both sources in 2025:', len(both), 'routes, mean difference in points', round(100*sum(a[1]-b[1] for a, b in both)/max(1, len(both)), 2), 'largest', round(100*max(abs(a[1]-b[1]) for a, b in both), 1), 'trips', sum(a[0] for a, _ in both), sum(b[0] for _, b in both))
for k in ('München|Hamburg', 'Berlin|Köln', 'Dresden|Leipzig', 'Karlsruhe|Berlin', 'Berlin|München', 'Hamburg|Berlin'): print(k, out.get(k), [N.get((*k.split('|'), y)) for y in (2024, 2025)])
