"""Regional trains (S, RB, RE and others, no buses): one small file per station.
Usage: nahverkehr.py <cache folder> <out folder>. Source: huggingface.co/datasets/piebro/deutsche-bahn-data (DB Timetables API, CC BY 4.0)
Delays: finished months of the last year. Timetable: planned trains since the timetable change, from the raw answers."""
import collections, datetime as D, gzip, json, os, re, sys, time, urllib.request, xml.etree.ElementTree as ET
from multiprocessing import Pool
import duckdb, pyarrow as pa, pyarrow.parquet as pq
CACHE, OUT = sys.argv[1:3]; os.makedirs(CACHE, exist_ok=True); os.makedirs(OUT, exist_ok=True)
BASE = 'https://huggingface.co/'; REPO = 'datasets/piebro/deutsche-bahn-data'; NEW = D.date(2026, 12, 13)
NOT = ('ICE','IC','EC','ECE','FLX','RJ','RJX','TGV','NJ','EN','EST','WB','UEX','DZ','Bus','STR','U','SEV','THA')
def get(url, path=None):
    for i in range(6):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                if not path: return r.read()
                with open(path, 'wb') as f:
                    while b := r.read(1 << 22): f.write(b)
                return
        except Exception as e:
            if i == 5 or getattr(e, 'code', 0) == 404: raise
            time.sleep(8*2**i)
def ls(p):
    try: return json.loads(get(f'{BASE}api/{REPO}/tree/main/{p}?limit=1000'))
    except Exception as e:
        if getattr(e, 'code', 0) == 404: return []
        raise
def month(name, size):
    """Per station, train and planned arrival: trips, up to 5 / 10 / 20 min late, cancelled, sum of minutes."""
    m = name[-15:-8]; out = f'{CACHE}/agg-{m}-{size}.parquet'
    if os.path.exists(out): return out
    get(f'{BASE}{REPO}/resolve/main/{name}', 'big.parquet'); c = duckdb.connect(); c.execute("set memory_limit='11GB'")
    c.execute(f"""create table g as select ltrim(eva,'0')::int e, train_type k, coalesce(line_number,'') l, coalesce(train_number,'') n, regexp_replace(id,'-\\d+$','') rid,
      arrival_planned_time::timestamp ap, datediff('second',arrival_planned_time::timestamp,arrival_change_time::timestamp)/60 z, coalesce(arrival_is_canceled,false) x
      from 'big.parquet' where train_type is not null and train_type not in {NOT} and arrival_planned_time is not null and not coalesce(is_replacement_train,false)""")
    # a missing report is stored as "on time": drop hours at a station group (same operator type) that are nearly all zero, and long trips without any deviation
    c.execute("create table bad as select ap::date d, hour(ap) h, k from g where not x group by all having count(*)>=30 and avg((z=0)::int)>=.8")
    c.execute("create table zero as select rid, count(*) c from g group by 1 having count(*)>=8 and not bool_or(x) and bool_and(z=0)")
    tot = c.execute("select count(*), avg((z=0)::int), (select count(*) from g semi join bad on g.ap::date=bad.d and hour(g.ap)=bad.h and g.k=bad.k), (select sum(c) from zero) from g").fetchall()
    c.execute(f"""copy (select e,k,l,n,hour(ap)*60+minute(ap) mi, count(*) c, count(*) filter(not x and z<6) a5, count(*) filter(not x and z<11) a10, count(*) filter(not x and z<21) a20, count(*) filter(x) cx,
      sum(greatest(z,0)) filter(not x) s from g anti join bad on g.ap::date=bad.d and hour(g.ap)=bad.h and g.k=bad.k anti join zero using(rid) group by all) to '{out}' (format parquet, compression zstd)""")
    os.remove('big.parquet'); print(m, 'arrivals, share exactly 0, in empty hours, in trips without any deviation', tot, os.path.getsize(out)//10**6, 'MB', flush=True); return out
def root(x):
    try: return ET.fromstring(x)
    except ET.ParseError: return ET.Element('empty')
ts = lambda v: D.datetime.strptime(v, '%y%m%d%H%M') if v else None
def plan(a):
    u, x = a; r = root(x); st = r.get('station'); e = int(u.split('/plan/')[1].split('/')[0]); o = []
    for s in r.findall('s'):
        tl, a, d = s.find('tl'), s.find('ar'), s.find('dp')
        if tl is None or tl.get('c') in NOT or tl.get('c') is None or tl.get('t') == 'e': continue
        q = d if d is not None else a
        if q is None: continue
        p = d.get('ppth') if d is not None else None
        o.append((s.get('id'), e, st, tl.get('c'), q.get('l') or '', tl.get('n') or '', p.split('|')[-1] if p else st, a.get('pt') if a is not None else None, d.get('pt') if d is not None else None, q.get('pp') or ''))
    return o
def raw(path, size, pool):
    out = f'{CACHE}/plan-{path.split("day=")[1].split("/")[0].zfill(2)}-{os.path.basename(path)[:-8]}-{size}.json.gz'
    if not os.path.exists(out):
        get(f'{BASE}{REPO}/resolve/main/{path}', 'big.parquet')
        t = duckdb.connect().sql("select url, response_data from 'big.parquet' where status_code=200 and url like '%/plan/%'").fetchall(); os.remove('big.parquet')
        P = [r for q in pool.imap(plan, t, 100) for r in q]
        with gzip.open(out+'.tmp', 'wt', encoding='utf-8', compresslevel=4) as f: json.dump(P, f, ensure_ascii=False)
        os.replace(out+'.tmp', out); print(os.path.basename(out), len(t), 'answers', len(P), 'stops', flush=True)
    return json.load(gzip.open(out, 'rt', encoding='utf-8'))
if __name__ == '__main__':
    files = sorted((x['path'], x['size']) for x in ls('monthly_processed_data') if re.search(r'data-\d{4}-\d\d\.parquet$', x['path']))[-12:]
    agg = [month(*f) for f in files]
    for f in os.listdir(CACHE):
        if f.startswith('agg-') and f'{CACHE}/{f}' not in agg: os.remove(f'{CACHE}/{f}')
        if f.startswith('plan-') and time.time()-os.path.getmtime(f'{CACHE}/{f}') > 40*86400: os.remove(f'{CACHE}/{f}')
    S = {}
    with Pool() as pool:
        d = D.date.today()-D.timedelta(days=1); days = [NEW+D.timedelta(days=i) for i in range((d-NEW).days+1)][-28:]
        for d in days:
            for x in ls(f'raw_data/year={d.year}/month={d.month}/day={d.day}'):
                if x['path'].endswith('.parquet'):
                    for r in raw(x['path'], x['size'], pool): S[r[0]] = r
    trips = collections.defaultdict(list); name = {}
    for r in S.values():
        m = re.match(r'(.*)-(\d{10})-(\d+)$', r[0])
        if m and NEW <= ts(m[2]).date(): trips[m[1], m[2]].append((int(m[3]), *r[1:])); name[r[1]] = r[2]
    seen = {ts(b).date() for _, b in trips}; hol = {D.date(2026,12,24), D.date(2026,12,25), D.date(2026,12,26), D.date(2026,12,31), D.date(2027,1,1), D.date(2027,1,6)}
    per = collections.Counter(ts(b).date() for _, b in trips); print('trips per day', sorted((str(k), v) for k, v in per.items()))
    # same train, same times = one pattern; remember the days it ran
    pat = collections.defaultdict(set)
    for (_, b), v in trips.items():
        v.sort(); t0 = ts(b).replace(hour=0, minute=0); mi = lambda z: int((ts(z)-t0).total_seconds()//60) if z else None
        q = tuple((x[1], mi(x[7]), mi(x[8])) for x in v)
        if len(q) >= 2: pat[v[0][3], v[-1][4] or v[0][4], v[0][5], v[0][6], q].add(ts(b).date())
    print(len(trips), 'trips', len(pat), 'patterns', len(name), 'stations')
    c = duckdb.connect(); c.execute(f"create table a as select e,k,l,n,mi,sum(c) c,sum(a5) a5,sum(a10) a10,sum(a20) a20,sum(cx) cx,sum(s) s from read_parquet({agg}) group by all")
    rows = [(i, j, e, p[0], p[1], p[2], (ar if ar is not None else 0)%1440) for i, p in enumerate(pat) for j, (e, ar, _) in enumerate(p[4]) if ar is not None]
    pq.write_table(pa.table(dict(zip(('i','j','e','k','l','n','mi'), map(list, zip(*rows))))), 'want.parquet')
    # 1. same train number, planned within 10 minutes; 2. same line at that station within the hour
    A = c.execute("""select w.i, w.j, sum(c), sum(a5), sum(a10), sum(cx), sum(s) from 'want.parquet' w join a on a.e=w.e and a.k=w.k and a.n=w.n and abs(a.mi-w.mi)<=10 group by 1,2 having sum(c)>=20""").fetchall()
    R = {(i, j): (int(n), int(a), int(b), int(x), float(s or 0), 0) for i, j, n, a, b, x, s in A}; own = len(R)
    c.execute("create table h as select e,k,l,mi//60 h,sum(c) c,sum(a5) a5,sum(a10) a10,sum(cx) cx,sum(s) s from a where l<>'' group by all having sum(c)>=60")
    for i, j, n, a, b, x, s in c.execute("select w.i,w.j,c,a5,a10,cx,s from 'want.parquet' w join h on h.e=w.e and h.k=w.k and h.l=w.l and h.h=w.mi//60").fetchall():
        R.setdefault((i, j), (int(n), int(a), int(b), int(x), float(s or 0), 1))
    print('arrivals wanted', len(rows), 'same train', round(own/len(rows), 3), 'or same line and hour', round(len(R)/len(rows), 3))
    order = sorted(name, key=lambda e: name[e]); ix = {e: i for i, e in enumerate(order)}; by = collections.defaultdict(list)
    # a train with changed times (construction, holidays): each weekday counts for the times it had most recently
    last = {}; key = lambda p: (p[0], p[1], p[2], p[4][0][0], (p[4][0][2] or 0)//120)
    for p, ds in pat.items():
        for d in ds-hol or ds: last[key(p), d.weekday()] = max(last.get((key(p), d.weekday()), D.date.min), d)
    for i, (p, ds) in enumerate(pat.items()):
        ok = ds-hol or ds; bits = sum(1 << w for w in {d.weekday() for d in ok if last[key(p), d.weekday()] == d})
        if not bits: continue
        k, l, n, dest, q = p
        lab = l if re.match(r'[A-Za-z]', l) else (k+l if k in ('S','RE','RB') else (k+' '+(l or n)).strip())
        tail = []
        for j, (e, ar, dp) in enumerate(q):
            r = R.get((i, j)); tail.append([ix[e], ar, dp]+([r[0], round(100*r[1]/r[0]), round(100*r[2]/r[0]), round(10*r[4]/max(1, r[0]-r[3])), round(1000*r[3]/r[0]), r[5]] if r else []))
        for j, (e, ar, dp) in enumerate(q[:-1]):
            if dp is None: continue
            z = dp//1440%7; by[e].append([lab, n, (bits << z | bits >> 7-z) & 127, dp%1440, [[t[0], t[1]-dp, *t[3:]] for t in tail[j+1:] if t[1] is not None], tail[j][3:]])
    if len(by) < 4500 or len(R) < .85*len(rows): sys.exit('Not published: too few stations or ratings')
    tot = 0
    for e, v in by.items():
        v.sort(key=lambda x: x[3]); s = json.dumps(v, separators=(',', ':'), ensure_ascii=False); tot += len(gzip.compress(s.encode()))
        open(f'{OUT}/{ix[e]}.json', 'w', encoding='utf-8').write(s)
    json.dump({'to': str(max(seen)), 'months': [os.path.basename(a)[4:11] for a in agg], 'names': [name[e] for e in order], 'has': [int(e in by) for e in order]}, open(f'{OUT}/stations.json', 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
    z = sorted(((os.path.getsize(f'{OUT}/{ix[e]}.json'), name[e]) for e in by), reverse=True); print(len(by), 'station files', sum(x for x, _ in z)//10**6, 'MB, compressed', tot//10**6, 'MB; largest', z[:4])
    k = next(e for e in order if name[e] == 'Karlsruhe Hbf')
    for x in by[k][60:75]: print(x[0], x[1], bin(x[2]), f'{x[3]//60}:{x[3]%60:02}', len(x[4]), [name[order[y[0]]] if h == 0 else y for y in x[4][-1:] for h in (0, 1)])
