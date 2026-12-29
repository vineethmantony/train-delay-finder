"""What does the current source hold for regional trains?"""
import duckdb, urllib.request, json, sys
B='https://huggingface.co/datasets/piebro/deutsche-bahn-data/resolve/main/'
urllib.request.urlretrieve(B+'monthly_processed_data/data-2026-11.parquet','m.parquet')
c=duckdb.connect(); q=lambda s:print(*c.sql(s).fetchall(),sep='\n')
print([ (d[0],d[1]) for d in c.sql("describe select * from 'm.parquet'").fetchall()])
q("select count(*), count(distinct coalesce(xml_station_name,station_name)), pg_size_pretty(0) from 'm.parquet'")
q("select train_type, count(*) n, count(distinct train_number) from 'm.parquet' group by 1 order by 2 desc limit 45")
q("select * from 'm.parquet' where coalesce(xml_station_name,station_name)='Karlsruhe Hbf' and train_type in ('RE','RB','S') limit 6")
q("select train_type, count(*), count(distinct train_number), avg((arrival_change_time=arrival_planned_time)::int) z from 'm.parquet' where coalesce(xml_station_name,station_name)='Karlsruhe Hbf' group by 1 order by 2 desc limit 15")
q("select distinct coalesce(xml_station_name,station_name) s from 'm.parquet' where s like 'Karlsruhe%' or s like '%Durlach%' order by 1")
q("""select train_type, round(avg((arrival_change_time=arrival_planned_time)::int),3), round(avg((arrival_change_time is null)::int),3), count(distinct regexp_replace(id,'-\\d+$','')) trips from 'm.parquet' where arrival_planned_time is not null and train_type in ('S','RB','RE','MEX','IRE','AVG') group by 1""")
def ls(p): return json.load(urllib.request.urlopen('https://huggingface.co/api/datasets/piebro/deutsche-bahn-data/tree/main/'+p+'?limit=1000'))
for d in (14,16,18,21,28): x=ls(f'raw_data/year=2026/month=12/day={d}'); print(d,len(x),sum(i['size'] for i in x)//10**6,'MB')
x=ls('raw_data/year=2026/month=12/day=18'); urllib.request.urlretrieve(B+x[len(x)//2]['path'],'r.parquet')
q("select left(response_data,900) from 'r.parquet' where url like '%/plan/8000191/%' limit 1")
q("select regexp_extract(url,'/(plan|fchg|rchg|station)/',1), count(*), min(timestamp), max(timestamp) from 'r.parquet' group by 1")
