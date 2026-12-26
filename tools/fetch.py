"""Download long-distance stops from the full archive (huggingface.co/datasets/piebro/deutsche-bahn-data, CC BY 4.0)
into small monthly files in the folder given as argument. Finished months come from the processed files,
later days from the raw timetable answers. Files that are already there are not loaded again."""
import datetime as D, json, os, re, sys, time, urllib.error, urllib.request, xml.etree.ElementTree as ET
from multiprocessing import Pool
import duckdb, pyarrow as pa, pyarrow.parquet as pq
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
BASE = 'https://huggingface.co/'; REPO = 'datasets/piebro/deutsche-bahn-data'
LD = ('ICE','IC','EC','ECE','FLX','RJ','RJX','TGV','NJ','EN')
ALT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'station_names.json'), encoding='utf-8'))
def get(url, path=None):
    for i in range(5):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                if not path: return r.read()
                with open(path, 'wb') as f:
                    while b := r.read(1 << 20): f.write(b)
                return
        except Exception as e:
            if i == 4 or getattr(e, 'code', 0) == 404: raise
            time.sleep(10*2**i)
def ls(p):
    try: return json.loads(get(f'{BASE}api/{REPO}/tree/main/{p}?limit=1000'))
    except urllib.error.HTTPError as e:
        if e.code == 404: return []
        raise
SCHEMA = pa.schema([('id', pa.string()), ('station', pa.string()), ('train_type', pa.string()), ('train_number', pa.string()), ('dest', pa.string()),
    ('ap', pa.timestamp('s')), ('ac', pa.timestamp('s')), ('ax', pa.bool_()), ('dp', pa.timestamp('s')), ('dc', pa.timestamp('s')), ('dx', pa.bool_())])
def month(name, size):
    m = name[-15:-8]; out = f'{OUT}/month-{m}-{size}.parquet'
    if os.path.exists(out): return m
    get(f'{BASE}{REPO}/resolve/main/{name}', 'big.parquet')
    c = duckdb.connect()
    t = c.execute("""select id, coalesce(xml_station_name,station_name) as station, train_type, train_number, final_destination_station as dest,
      arrival_planned_time::timestamp as ap, arrival_change_time::timestamp as ac, coalesce(arrival_is_canceled,false) as ax,
      departure_planned_time::timestamp as dp, departure_change_time::timestamp as dc, coalesce(departure_is_canceled,false) as dx
      from 'big.parquet' where train_type in (select unnest(?))""", [list(LD)]).fetchall()
    rows = [dict(zip(SCHEMA.names, r)) for r in t]
    for r in rows: r['station'] = ALT.get(r['station'], r['station'])
    for f in os.listdir(OUT):
        if f.startswith(f'month-{m}-'): os.remove(f'{OUT}/{f}')
    pq.write_table(pa.Table.from_pylist(rows, SCHEMA), out+'.tmp'); os.replace(out+'.tmp', out); os.remove('big.parquet')
    print(m, len(rows), flush=True); return m
ts = lambda v: D.datetime.strptime(v, '%y%m%d%H%M') if v else None
IS_LD = re.compile(r'<tl [^>]*\bc=["\'](?:%s)["\']' % '|'.join(LD))
def root(x):
    try: return ET.fromstring(x)
    except ET.ParseError: return ET.Element('empty')
def plan(x):
    r = root(x); st = r.get('station'); o = []
    for s in r.findall('s'):
        tl, a, d = s.find('tl'), s.find('ar'), s.find('dp')
        if tl is None or tl.get('c') not in LD: continue
        p = d.get('ppth') if d is not None else None
        o.append((s.get('id'), ALT.get(st, st), tl.get('c'), tl.get('n'), p.split('|')[-1] if p else st,
                  a.get('pt') if a is not None else None, d.get('pt') if d is not None else None))
    return o
def changes(x):
    o = []
    for s in root(x).findall('s'):
        a, d = s.find('ar'), s.find('dp'); g = lambda e, k: e.get(k) if e is not None else None
        c = lambda e: (g(e,'cs') == 'c') if g(e,'cs') else (True if g(e,'clt') else None)
        v = (g(a,'ct'), c(a), g(d,'ct'), c(d))
        if any(z is not None for z in v): o.append((s.get('id'), *v))
    return o
def raw(path, size, pool, rides):
    """One raw file -> plan rows and changes of long-distance trains."""
    key = os.path.basename(path)[:-8].replace('date_', ''); day = path.split('day=')[1].split('/')[0]
    out = f'{OUT}/raw-{path[14:18]}-{path.split("month=")[1][:2].strip("/").zfill(2)}-{day.zfill(2)}-{key}-{size}.json'
    if not os.path.exists(out):
        get(f'{BASE}{REPO}/resolve/main/{path}', 'big.parquet')
        t = duckdb.connect().sql("select url, response_data from 'big.parquet' where status_code=200 and (url like '%/plan/%' or url like '%/fchg/%') order by timestamp").fetchall()
        os.remove('big.parquet')
        pl = [(u, x) for u, x in t if '/plan/' in u and IS_LD.search(x)]
        P = [r for q in pool.imap(plan, [x for _, x in pl], 50) for r in q]
        now = rides | {r[0].rsplit('-', 1)[0] for r in P}
        # a changed id belongs to a long-distance train if the same trip was planned somewhere
        C = {r[0]: r for q in pool.imap(changes, [x for u, x in t if '/fchg/' in u], 20) for r in q if r[0].rsplit('-', 1)[0] in now}
        json.dump({'plan': P, 'chg': list(C.values())}, open(out+'.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(out+'.tmp', out)
        print(key, len(t), 'answers', len(P), 'plan', len(C), 'changes', flush=True)
    j = json.load(open(out, encoding='utf-8')); rides |= {r[0].rsplit('-', 1)[0] for r in j['plan']}
    return j
if __name__ == '__main__':
    done = [month(x['path'], x['size']) for x in ls('monthly_processed_data') if re.search(r'data-\d{4}-\d\d\.parquet$', x['path'])]
    last = D.date.fromisoformat(max(done)+'-01'); first = (last+D.timedelta(days=32)).replace(day=1)
    P, C, rides = {}, {}, set()
    with Pool() as pool:
        d = first-D.timedelta(days=1); keep = set()
        while d <= D.date.today():
            for x in sorted((x for x in ls(f'raw_data/year={d.year}/month={d.month}/day={d.day}') if x['path'].endswith('.parquet')), key=lambda x: x['path']):
                j = raw(x['path'], x['size'], pool, rides)
                for r in j['plan']: P[r[0]] = r
                for i, ac, ax, dc, dx in j['chg']:
                    o = C.get(i, (None,)*4); C[i] = tuple(n if n is not None else b for n, b in zip((ac, ax, dc, dx), o))
            d += D.timedelta(days=1)
    rows = []
    for i, st, ty, nr, dest, ap, dp in P.values():
        ac, ax, dc, dx = C.get(i, (None,)*4); ap, dp = ts(ap), ts(dp)
        if not (ap or dp) or (ap or dp).date() < first: continue
        rows.append(dict(id=i, station=st, train_type=ty, train_number=nr, dest=dest, ap=ap, ac=ts(ac) if ap else None, ax=bool(ax), dp=dp, dc=ts(dc) if dp else None, dx=bool(dx)))
    pq.write_table(pa.Table.from_pylist(rows, SCHEMA), f'{OUT}/current.parquet')
    for f in os.listdir(OUT):                  # raw files of months that are finished now
        if f.startswith('raw-') and f[4:14] < str(first-D.timedelta(days=1)): os.remove(f'{OUT}/{f}')
    print('since', first, len(rows), 'stops, reported', sum(r['ac'] is not None for r in rows))
