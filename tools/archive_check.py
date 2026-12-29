"""Compare the Bahn-Vorhersage archive with the current source where both exist, and look for gaps in the archive.
Usage: archive_check.py <archive folder> <folder with month-*.parquet>. Also writes stops.json: hashed stop id -> station name."""
import duckdb, json, sys
A, B = sys.argv[1:3]; c = duckdb.connect(); show = lambda t, q: print('\n'+t, *c.sql(q).fetchall(), sep='\n')
c.sql("set timezone='UTC'")
c.sql(f"""create table a as select category||' '||number nm, category k, (time_schedule::timestamptz at time zone 'Europe/Berlin')::timestamp t, delay/60.0 z, is_cancelled x, stop_id, trip_id
  from read_parquet('{A}/archive-*.parquet') where is_arrival""")
c.sql(f"""create table b as select train_type||' '||train_number nm, station, ap t, (epoch(ac)-epoch(ap))/60.0 z, ax x, ac is null and not ax miss from read_parquet('{B}/month-*.parquet') where ap is not null and ap<'2026-01-01'""")
# the same gap rules as build_data.py
c.sql("create table bad as select t::date d, hour(t) h from b where not x and not miss group by 1,2 having (count(*)>=25 and avg((z=0)::int)>=.6) or (count(*)>=50 and avg((z=0)::int)>=.45)")
c.sql("create table bada as select t::date d, hour(t) h from a where not x group by 1,2 having (count(*)>=25 and avg((z=0)::int)>=.6) or (count(*)>=50 and avg((z=0)::int)>=.45)")
show('archive by quarter: arrivals, cancelled, exactly 0, no delay, up to 5 min late, mean delay, share in hours full of zeros', """select date_trunc('quarter',t)::date::varchar, count(*), round(avg(x::int),3), round(avg((z=0)::int) filter(not x),3), round(avg((z is null)::int),3),
  round(avg((z<6)::int) filter(not x),3), round(avg(greatest(z,0)) filter(not x),2), round(avg((bada.d is not null)::int),3) from a left join bada on t::date=d and hour(t)=h group by 1 order by 1""")
show('archive, ICE by hour of day in 2023: arrivals, exactly 0', "select hour(t), count(*), round(avg((z=0)::int),3) from a where k='ICE' and not x and year(t)=2023 group by 1 order by 1")
show('current source by quarter: arrivals, cancelled, missing, exactly 0, up to 5 min late', "select date_trunc('quarter',t)::date::varchar, count(*), round(avg(x::int),3), round(avg(miss::int),3), round(avg((z=0)::int) filter(not x),3), round(avg((z<6)::int) filter(not x),3) from b group by 1 order by 1")
c.sql("""create table m as select a.*, b.station, b.z bz, b.x bx, b.miss, bad.d is not null gap, bada.d is not null gapa from a join b using(nm,t) left join bad on b.t::date=bad.d and hour(b.t)=bad.h left join bada on a.t::date=bada.d and hour(a.t)=bada.h
  qualify count(*) over (partition by a.nm,a.t)=1""")
show('matched arrivals', "select count(*) from m")
show('same train, same stop, hours without gaps, by quarter: n, same within 1 min, within 3 min, archive minus current (mean), archive 0 and current 6+, current 0 and archive 6+, cancelled agrees', """select date_trunc('quarter',t)::date::varchar, count(*), round(avg((abs(z-bz)<=1)::int),3), round(avg((abs(z-bz)<=3)::int),3), round(avg(z-bz),2), round(avg((z=0 and bz>=6)::int),4), round(avg((bz=0 and z>=6)::int),4), round(avg((x=bx)::int),4)
  from m where not miss and not gap and not gapa group by 1 order by 1""")
show('hours that look like gaps in the current source: n, archive exactly 0, archive 6+ late', "select date_trunc('quarter',t)::date::varchar, count(*), round(avg((z=0)::int),3), round(avg((z>=6)::int),3) from m where gap and not x and not bx group by 1 order by 1")
r = c.sql("select stop_id, station, count(*) n from m group by 1,2 qualify row_number() over (partition by stop_id order by n desc)=1 and n>=5").fetchall()
json.dump({str(i): s for i, s, _ in r}, open(A+'/stops.json', 'w'), ensure_ascii=False); c.execute("create table s(i bigint)"); c.executemany("insert into s values (?)", [[i] for i, _, _ in r])
show('stops with a name, share of arrivals with a name per year', "select year(t), round(avg((i is not null)::int),3) from a left join s on stop_id=i group by 1 order by 1")
