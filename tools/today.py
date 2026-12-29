"""The most delayed trains of today, from the raw answers that have arrived so far. Writes today.json. Stops early if there is nothing new."""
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
    try: return json.loads(get(f'{BASE}api/{REPO}/tree/main/raw_data/year={d.year}/month={d.month}/day={d.day}?limit=100&expand=true'))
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
          a.get('pt') if a is not None else None, a.get('ct') if a is not None else None, a.get('cs') if a is not None else None, d.get('ppth') if d is not None else None, a.get('ppth') if a is not None else None))
    return o
if __name__ == '__main__':
    F = [x for d in (day-D.timedelta(days=1), day) for x in ls(d) if x['path'].endswith('.parquet')]; new = [x['path'].rsplit('/', 1)[1] for x in F if f'day={day.day}/' in x['path']]
    old = json.load(open('today.json', encoding='utf-8')) if os.path.exists('today.json') else {}
    if not new or old.get('day') == str(day) and old.get('v') == 2 and old.get('files') == len(new): sys.exit(print('nothing new', len(new)))
    P = {}; last = None
    with Pool() as pool:
        for x in F:
            with tempfile.NamedTemporaryFile(suffix='.parquet') as f:
                f.write(get(f'{BASE}{REPO}/resolve/main/{x["path"]}')); f.flush()
                q = duckdb.connect().sql(f"select url, response_data, timestamp from '{f.name}' where status_code=200 and (url like '%/plan/%' or url like '%/fchg/%') order by timestamp").fetchall()
            if q: last = max(last or q[-1][2], q[-1][2])
            for r in pool.imap(parse, [(u, z) for u, z, _ in q], 100):
                for i, st, tl, l, pt, ct, cs, pp, ap in r:
                    o = P.setdefault(i, {})
                    for k, v in (('st', st), ('tl', tl), ('l', l), ('pt', pt), ('ct', ct), ('cs', cs), ('pp', pp), ('ap', ap)):
                        if v: o[k] = v
    last = last.replace(tzinfo=D.timezone.utc).astimezone(ZoneInfo('Europe/Berlin')).replace(tzinfo=None); T = collections.defaultdict(list)
    # arrivals planned for today that have already happened
    for i, o in P.items():
        if o.get('pt') and o.get('ct') and o.get('tl') and o['tl'][0] and o.get('cs') != 'c' and o['tl'][0] not in NOT:
            p, c = ts(o['pt']), ts(o['ct'])
            if p.date() == day and c <= last: T[i.rsplit('-', 1)[0]].append(((c-p).total_seconds()//60, p, o))
    R = {}
    for v in T.values():
        z = max(v, key=lambda x: x[0]); m = int(z[0]); o = z[2]
        if not 5 <= m <= 600 or sum(x[0] >= m*.5 for x in v) < 2: continue  # one odd report is not enough
        k, n = o['tl']; l = o.get('l') or ''; name = l if re.match('[A-Za-z]', l) else f'{k}{l}' if l and k in ('S', 'RE', 'RB') else f'{k} {n}'
        R.setdefault((o['st'], z[1], m), [m, name, o['st'], z[1].strftime('%H:%M'), o['ap'].split('|')[0] if o.get('ap') else '', o['pp'].split('|')[-1] if o.get('pp') else o['st']])  # coupled trains count once
    R = sorted(R.values(), key=lambda r: -r[0])[:22]
    if len(R) < 8: sys.exit(print('too few trains yet', len(R)))
    json.dump({'v': 2, 'day': str(day), 'at': last.strftime('%H:%M'), 'files': len(new), 'trains': sorted(R, key=lambda r: r[3])}, open('today.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(last, len(T), 'trains; latest', R[:3])
