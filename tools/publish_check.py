"""Compare the new data with the published one, stop if something looks wrong, then update the versions in index.html."""
import datetime as D, glob, hashlib, json, re, subprocess, sys
today = D.date.fromisoformat(sys.argv[1])
load = lambda t: json.loads(t.split('=', 1)[1].rstrip().rstrip(';'))
new = load(open('data.js', encoding='utf-8').read()); old = load(subprocess.run(['git','show','HEAD:data.js'], capture_output=True, check=True).stdout.decode())
cur = [t for t in new['trains'] if 'l' not in t]; was = [t for t in old['trains'] if 'l' not in t]
print('until', new['to'], 'stops', old['rows'], '->', new['rows'], 'trains', len(was), '->', len(cur), 'stations', len(old['stations']), '->', len(new['stations']))
bad = []
if new['rows'] < .98*old['rows']: bad.append('fewer stops than before')
if len(cur) < .8*len(was): bad.append('far fewer trains than before')
if len(new['stations']) < .9*len(old['stations']): bad.append('stations are missing')
if (today-D.date.fromisoformat(new['to'])).days > 4: bad.append('newest data is older than 4 days')
if not all(.3 <= f <= 3 for f in new['month']): bad.append('strange month factors')
if bad: sys.exit('Not published: '+', '.join(bad))
sha = lambda *f: hashlib.sha256(b''.join(open(x,'rb').read() for x in f)).hexdigest()[:8]
h = open('index.html', encoding='utf-8').read()
def put(rx, to):
    global h
    h, n = re.subn(rx, to, h); assert n == 1, rx
for f in ('data.js','old.js','history.js','lang.js'): put(re.escape(f)+r'\?v=\w+', f'{f}?v={sha(f)}')
put(r"VER='\w+'", "VER='"+sha(*sorted(glob.glob('days/*.js')))+"'")
put(r'DAYS=\d+', f'DAYS={(today-D.date(2024,7,1)).days}')
open('index.html', 'w', encoding='utf-8').write(h)
