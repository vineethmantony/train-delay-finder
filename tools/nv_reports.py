"""How often does a planned regional arrival get no report at all? Uses the raw answers of three days."""
import collections, glob, gzip, json, os, re, sys
sys.argv = ['x', 'nvcache', 'nv']
from nahverkehr import *
def ch(x):
    o = []
    for s in root(x).findall('s'):
        a = s.find('ar')
        if a is not None: o.append((s.get('id'), a.get('ct'), a.get('cs')))
    return o
if __name__ == '__main__':
    C = {}; P = {}
    with Pool() as pool:
        for d in (16, 17, 18, 19):
            for x in ls(f'raw_data/year=2026/month=12/day={d}'):
                if d < 19 or 'hour_00' in x['path'] or 'hour_23' in x['path']:
                    for r in raw(x['path'], x['size'], pool): P[r[0]] = r
                get(f'{BASE}{REPO}/resolve/main/{x["path"]}', 'big.parquet')
                t = duckdb.connect().sql("select response_data from 'big.parquet' where status_code=200 and url like '%/fchg/%'").fetchall()
                for q in pool.imap(ch, [y for y, in t], 50):
                    for i, ct, cs in q: C[i] = (ct or C.get(i, (None,))[0], cs)
    n = collections.defaultdict(lambda: [0]*6); trip = collections.defaultdict(list)
    for i, r in P.items():
        if not r[7] or not ('2612170400' <= r[7] < '2612182200'): continue
        ct, cs = C.get(i, (None, None)); k = n[r[3]]; k[0] += 1; k[1] += ct is None and cs != 'c'; k[2] += cs == 'c'; k[3] += ct == r[7]
        if ct and cs != 'c': k[4] += 1; k[5] += (ts(ct)-ts(r[7])).total_seconds() < 360
        trip[i.rsplit('-', 1)[0]].append((ct, cs, r[7], r[3], r[1]))
    print('type: arrivals, no report, cancelled, reported exactly on time, up to 5 min late among reported')
    for k, v in sorted(n.items(), key=lambda x: -x[1][0])[:45]: print(k, v[0], *(round(z/v[0], 3) for z in v[1:4]), round(v[5]/max(1, v[4]), 3))
    T = [v for v in trip.values() if len(v) >= 4]; f = [sum(c is None and s != 'c' for c, s, *_ in v)/len(v) for v in T]
    print('trips with 4+ arrivals', len(T), 'all missing', round(sum(x == 1 for x in f)/len(T), 3), 'none missing', round(sum(x == 0 for x in f)/len(T), 3))
    for m in (4, 6, 8, 12):
        z = [v for v in trip.values() if len(v) >= m and all(s != 'c' and (c is None or c == p) for c, s, p, *_ in v)]
        print('trips with', m, 'or more arrivals that look exactly on time everywhere:', len(z), 'really without any report', round(sum(all(c is None for c, *_ in v) for v in z)/max(1, len(z)), 3))
