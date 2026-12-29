"""Does data from before the last 12 months make better predictions? Usage: archive_value.py <archive folder> (needs stops.json)"""
import duckdb, json, sys
A = sys.argv[1]; c = duckdb.connect(); show = lambda t, q: print('\n'+t, *c.sql(q).fetchall(), sep='\n')
c.sql("set timezone='UTC'"); names = json.load(open(A+'/stops.json')); c.execute("create table s(i bigint, st varchar)")
import pyarrow as pa
nametab = pa.table({'i': [int(k) for k in names], 'st': list(names.values())}); c.sql("insert into s select * from nametab")
c.sql(f"""create table a as select category||' '||number nm, category k, st, (time_schedule::timestamptz at time zone 'Europe/Berlin')::timestamp t, delay/60.0 z, is_cancelled x
  from read_parquet('{A}/archive-*.parquet') join s on stop_id=i where is_arrival""")
c.sql("create table bad as select t::date d, hour(t) h from a where not x group by 1,2 having (count(*)>=25 and avg((z=0)::int)>=.6) or (count(*)>=50 and avg((z=0)::int)>=.45)")
c.sql("create table g as select a.*, (not x and z<6)::int ok, date_trunc('month',t)::date mon from a left join bad on t::date=d and hour(t)=h where d is null and t<'2026-01-01' and not (t>='2025-09-01' and t<'2025-10-01')")
show('stations in the current source: arrivals, on time (cancelled = late), cancelled, 60+ min, mean delay', "select year(t), count(*), round(avg(ok),3), round(avg(x::int),3), round(avg((z>=60)::int) filter(not x),4), round(avg(greatest(z,0)) filter(not x),2) from g group by 1 order by 1")
show('ICE only', "select year(t), count(*), round(avg(ok),3) from g where k='ICE' group by 1 order by 1")
c.sql("create table q as select nm, st, mon, hour(t) h, count(*) n, sum(ok) ok from g group by 1,2,3,4")
c.sql("create table h0 as select nm, st, mon, sum(n) n, sum(ok) ok from q group by 1,2,3")
c.sql("""create table p as select e.nm, e.st, e.mon, e.n, e.ok, coalesce(sum(h.n) filter(h.mon>=e.mon-interval 12 month),0) n1, coalesce(sum(h.ok) filter(h.mon>=e.mon-interval 12 month),0) k1,
  coalesce(sum(h.n) filter(h.mon<e.mon-interval 12 month),0) n2, coalesce(sum(h.ok) filter(h.mon<e.mon-interval 12 month),0) k2
  from h0 e join h0 h on h.nm=e.nm and h.st=e.st and h.mon<e.mon and h.mon<e.mon-interval 0 month where e.mon>='2024-01-01' group by 1,2,3,4,5""")
b = lambda q: f"round(sum(ok*(1-{q})*(1-{q})+(n-ok)*{q}*{q})/sum(n),5)"
show('error score (lower is better), trains with 30+ trips in the last 12 months and 30+ before: trips, last 12 months, all years, older at half weight, older at 1/5',
  f"select case when mon<'2025-01-01' then 2024 else 2025 end, sum(n), {b('(k1/n1)')}, {b('((k1+k2)/(n1+n2))')}, {b('((k1+.5*k2)/(n1+.5*n2))')}, {b('((k1+.2*k2)/(n1+.2*n2))')} from p where n1>=30 and n2>=30 group by 1 order by 1")
show('few recent trips (5 to 29) and 30+ older ones: trips, recent only, all years', f"select sum(n), {b('(k1/n1)')}, {b('((k1+k2)/(n1+n2))')} from p where n1 between 5 and 29 and n2>=30")
show('no recent trips, only older ones: share of all trips; and in that group: older data, average of all trains', f"select round(sum(n) filter(n1<5 and n2>=30)/sum(n),4) from p")
show('score there', f"select {b('(k2/n2)')}, {b('.6')} from p where n1<5 and n2>=30")
