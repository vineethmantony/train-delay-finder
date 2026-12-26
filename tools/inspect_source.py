import json, urllib.request as u, duckdb
B='https://huggingface.co/'; R='datasets/piebro/deutsche-bahn-data'
def ls(p):
    try: return json.load(u.urlopen(f'{B}api/{R}/tree/main/{p}?limit=1000'))
    except Exception as e: return [{'path':f'{p}: {e}','size':0}]
for p in ('','monthly_processed_data','raw_data','raw_data/year=2026/month=11/day=18','raw_data/year=2026/month=12/day=24','raw_data/year=2024/month=7/day=10','raw_data/year=2025/month=10/day=10'):
    r=ls(p); print('==',p,len(r)); [print(x['path'],x.get('size')) for x in r[:60]]
c=duckdb.connect()
for m in ('2024-07','2025-09','2026-11','2026-12'):
    f=f'{m}.parquet'
    try:
        u.urlretrieve(f'{B}{R}/resolve/main/monthly_processed_data/data-{m}.parquet',f)
        print('==',m); print(c.sql(f"describe select * from '{f}'").df().to_string())
        L="train_type in ('ICE','IC','EC','ECE','FLX','RJ','RJX','TGV','NJ','EN')"
        cols=[x[0] for x in c.sql(f"describe select * from '{f}'").fetchall()]
        print(c.sql(f"select count(*) n,count(distinct station_name) st,min(time),max(time) from '{f}'").df().to_string())
        print(c.sql(f"select * from '{f}' where {L} limit 6").df().T.to_string())
        for k in ('train_number','line_number','train_line_ride_id','arrival_change_time','id'):
            if k in cols: print(k, c.sql(f"select train_type,count(*) n,count({k}) filled,any_value({k}) ex from '{f}' where {L} group by 1 order by 2 desc").df().to_string())
        print(c.sql(f"select coalesce(arrival_planned_time,departure_planned_time)::date d,count(*) n,count(distinct hour(coalesce(arrival_planned_time,departure_planned_time))) h,count(distinct station_name) st,round(100*avg((arrival_planned_time=arrival_change_time)::int),1) z from '{f}' where {L} group by 1 order by 1").df().to_string())
    except Exception as e: print(m,'ERR',repr(e))
