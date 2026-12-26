"""How good are the shown chances? Predict each of the last full months with earlier data only and compare."""
import datetime as D, duckdb, sys
src, today = sys.argv[1], D.date.fromisoformat(sys.argv[2])
c = duckdb.connect()
c.sql(f"""create table j as select distinct on (id) station as s, train_type||' '||train_number as nm, ap, case when ax then 9999 else greatest(0,date_diff('minute',ap,ac)) end as d,
  hour(ap)*60+minute(ap) as md from read_parquet('{src}') where ap is not null and (ax or ac is not null) order by id""")
c.sql("""delete from j using (select ap::date as d0, hour(ap) as h0 from j where d<9999 group by 1,2 having (count(*)>=25 and avg((d=0)::int)>=0.6) or (count(*)>=50 and avg((d=0)::int)>=0.45)) b
  where ap::date=d0 and hour(ap)=h0 and d=0""")
c.sql("create table res(mo date, m int, p double, hit int)")
m = today.replace(day=1)
for _ in range(6):
    m = (m-D.timedelta(days=1)).replace(day=1); e = (m+D.timedelta(days=32)).replace(day=1)
    c.sql(f"""insert into res with h as (select * from j where ap<'{m}' and ap>='{m}'::date-365), l as (select nm,s,arg_max(md,ap) as md from h group by 1,2),
      p as (select h.nm,h.s,any_value(l.md) as md,m,avg((d<=m)::int) as p from h join l using(nm,s),(select unnest([5,10,15,20,30,45,60,90]) as m) where abs(h.md-l.md)<=45 group by 1,2,4 having count(*)>=30)
      select '{m}',m,p,(d<=m)::int from j join p using(nm,s) where ap>='{m}' and ap<'{e}' and abs(j.md-p.md)<=45""")
print('shown vs arrived in time', c.sql("""select case when p>=.95 then 95 when p>=.9 then 90 when p>=.8 then 80 when p>=.7 then 70 when p>=.5 then 50 else 0 end as at_least, count(*), round(100*avg(p),1), round(100*avg(hit),1) from res group by 1 order by 1""").fetchall())
print('per month', c.sql("select mo::varchar, count(*), round(100*avg(p),1), round(100*avg(hit),1) from res group by 1 order by 1").fetchall())
g = c.sql("select 100*avg(p)-100*avg(hit) from res where p>=.9 and p<.95").fetchall()[0][0]
print('90 to 95% group off by', round(g, 1)); sys.exit(abs(g) > 5)
