"""Read one year of the Bahn-Vorhersage archive (Mobilithek offer 938616012299546624, ODbL) as a stream and keep only
final reports of long-distance trains. The large file is never stored. Usage: archive.py <year> <look|keep> <folder>
The login comes from the environment (GitHub secrets) and is never printed."""
import collections, json, os, re, sys, tarfile, tempfile, urllib.error, urllib.parse, urllib.request
import pyarrow.compute as pc, pyarrow.parquet as pq
year, mode, out = sys.argv[1:4]
if not re.fullmatch(r'20\d\d', year) or mode not in ('look', 'keep'): sys.exit('Wrong input')
HOST = os.environ.get('MOBILITHEK_HOST', 'https://mobilithek.info')
COLS = ['trip_id','time_schedule','time_real','delay','is_arrival','is_cancelled','category','number','operator','stop_id','lat','lon','initial_scheduled_departure','stop_sequence','trip_headsign','service_date']
def token():
    u, p = os.environ.get('MOBILITHEK_USER', '').strip(), os.environ.get('MOBILITHEK_PASSWORD', '').strip()
    print('::add-mask::'+p if p else '')
    if not u or not p: sys.exit('The secrets MOBILITHEK_USER and MOBILITHEK_PASSWORD are missing')
    q = urllib.parse.urlencode(dict(grant_type='password', client_id='Platform', scope='openid', username=u, password=p)).encode()
    try: t = json.load(urllib.request.urlopen(HOST+'/auth/realms/MDP/protocol/openid-connect/token', q, timeout=60))['access_token']
    except urllib.error.HTTPError as e:
        try: j = json.load(e); why = j.get('error', '')+', '+j.get('error_description', '')
        except Exception: why = ''
        sys.exit(f'Login refused: {e.code} {why}')
    print('::add-mask::'+t, flush=True); return t
q = urllib.request.Request(f'{HOST}/mdp-api/files/aux/938616012299546624/{year}.tar', headers={'Authorization': 'Bearer '+token()})
try: r = urllib.request.urlopen(q, timeout=300)
except urllib.error.HTTPError as e: sys.exit(f'Download refused: {e.code}')
print('size', r.headers.get('Content-Length'), 'type', r.headers.get('Content-Type'), flush=True)
os.makedirs(out, exist_ok=True); cnt = collections.Counter(); days = []; w = None; n = kept = files = 0; tmp = f'{out}/archive-{year}.tmp'
with tarfile.open(fileobj=r, mode='r|*') as tar:
    for m in tar:
        if mode == 'look': print(m.name, m.size, flush=True)
        if not m.isfile() or not m.name.endswith('.parquet'): continue
        files += 1; days.append(m.name[-18:-8])
        with tempfile.NamedTemporaryFile(suffix='.parquet') as f:
            s = tar.extractfile(m)
            while b := s.read(1 << 22): f.write(b)
            f.flush(); P = pq.ParquetFile(f.name); names = P.schema_arrow.names
            if mode == 'look':
                print(P.metadata.num_rows, 'rows,', P.num_row_groups, 'groups'); print(P.schema_arrow.remove_metadata())
                if files == 3: break
                continue
            use = [c for c in COLS if c in names]
            for i in range(P.num_row_groups):
                t = P.read_row_group(i, columns=use+['is_regional', 'is_final']); n += len(t)
                a = t.filter(pc.and_(t['is_final'], t['is_arrival']))
                for k, c in zip(*(x.to_pylist() for x in pc.value_counts(a['category'].combine_chunks()).flatten())): cnt[k] += c
                cnt['* arrivals'] += len(a); cnt['* cancelled'] += pc.sum(a['is_cancelled']).as_py() or 0; cnt['* delay empty'] += a['delay'].null_count
                f = a.filter(pc.invert(a['is_regional'])); cnt['* long-distance arrivals'] += len(f); cnt['* long-distance delay empty'] += f['delay'].null_count; cnt['* long-distance exactly 0'] += pc.sum(pc.equal(f['delay'], 0)).as_py() or 0
                t = t.filter(pc.and_(pc.invert(t['is_regional']), t['is_final'])).select(use); kept += len(t)
                if w is None: w = pq.ParquetWriter(tmp, t.schema, compression='zstd')
                if len(t): w.write_table(t.cast(w.schema))
        if files % 25 == 0: print(files, 'files', n, 'rows', kept, 'kept', flush=True)
if mode == 'keep':
    print('days', min(days), 'to', max(days), len(days)); print(cnt.most_common(45))
    if not kept: sys.exit('Nothing kept')
    w.close(); os.replace(tmp, f'{out}/archive-{year}.parquet'); print('done', files, 'files', n, 'rows', kept, 'kept', os.path.getsize(f'{out}/archive-{year}.parquet')//10**6, 'MB')
