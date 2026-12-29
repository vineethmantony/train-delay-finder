"""The most delayed trains of today, from the raw answers that have arrived so far. Writes today.json. Usage: today.py [look]"""
import collections, datetime as D, json, os, re, sys, tempfile, time, urllib.request, xml.etree.ElementTree as ET
from multiprocessing import Pool
from zoneinfo import ZoneInfo
import duckdb
BASE = 'https://huggingface.co/'; REPO = 'datasets/piebro/deutsche-bahn-data'; now = D.datetime.now(ZoneInfo('Europe/Berlin')).replace(tzinfo=None); day = now.date()
NOT = ('Bus','STR','U','SEV','DZ')
def get(u):
    for i in range(5):
        try: return urllib.request.urlopen(u, timeout=300).read()
        except Exception as e:
            if i == 4 or getattr(e, 'code', 0) == 404: raise
            time.sleep(5*2**i)
def ls(d):
    try: return json.loads(get(f'{BASE}api/{REPO}/tree/main/raw_data/year={d.year}/month={d.month}/day={d.day}?limit=1000&expand=true'))
    except Exception as e:
        if getattr(e, 'code', 0) == 404: return []
        raise
ts = lambda v: D.datetime.strptime(v, '%y%m%d%H%M') if v else None
def parse(a):
    u, x = a; o = []
    try: r = ET.fromstring(x)
    except ET.ParseError: return o
    st = r.get('station')
    for s in r.findall('s'):
        t, a, d = s.find('tl'), s.find('ar'), s.find('dp')
        o.append((s.get('id'), st, (t.get('c'), t.get('n')) if t is not None else None, (a if a is not None else d).get('l') if a is not None or d is not None else None,
          a.get('pt') if a is not None else None, a.get('ct') if a is not None else None, a.get('cs') if a is not None else None, d.get('ppth') if d is not None else None))
    return o
if __name__ == '__main__':
    look = 'look' in sys.argv; F = [x for d in (day-D.timedelta(days=1), day) for x in ls(d) if x['path'].endswith('.parquet')]
    if look:
        for x in F: print(x['path'][-70:], x['size']//10**6, 'MB', (x.get('lastCommit') or {}).get('date'))
        print('now', now)
    P = {}; last = None
    with Pool() as pool:
        for x in F:
            with tempfile.NamedTemporaryFile(suffix='.parquet') as f:
                f.write(get(f'{BASE}{REPO}/resolve/main/{x["path"]}')); f.flush()
                q = duckdb.connect().sql(f"select url, response_data, timestamp from '{f.name}' where status_code=200 and (url like '%/plan/%' or url like '%/fchg/%') order by timestamp").fetchall()
            if q: last = max(last or q[-1][2], q[-1][2])
            for r in pool.imap(parse, [(u, z) for u, z, _ in q], 100):
                for i, st, tl, l, pt, ct, cs, pp in r:
                    o = P.setdefault(i, {})
                    for k, v in (('st', st), ('tl', tl), ('l', l), ('pt', pt), ('ct', ct), ('cs', cs), ('pp', pp)):
                        if v: o[k] = v
    print('last answer', last, 'stops', len(P))
    T = collections.defaultdict(list)
    for i, o in P.items():
        if o.get('pt') and o.get('ct') and o.get('tl') and o.get('cs') != 'c' and o['tl'][0] not in NOT:
            p, c = ts(o['pt']), ts(o['ct'])
            if p.date() == day and c <= last.replace(tzinfo=None)+D.timedelta(hours=1): T[i.rsplit('-', 1)[0]].append((int((c-p).total_seconds()//60), p, o))
    R = []
    for t, v in T.items():
        v.sort(key=lambda x: x[1]); z = max(v, key=lambda x: x[0]); R.append((z[0], sum(x[0] >= z[0]*.5 for x in v), len(v), z[2]['tl'], z[2].get('l'), z[2]['st'], z[1]))
    R.sort(key=lambda x: -x[0])
    for r in R[:40]: print(*r[:6], r[6].strftime('%H:%M'))
