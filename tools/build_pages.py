"""Static pages for the most travelled direct routes, an overview and the sitemap, made from data.js."""
import datetime as D, glob, html, json, os, re, sys
E = html.escape; BASE = 'https://zugspaetze.de/'; OUT = 'strecke'
data = json.loads(open('data.js', encoding='utf-8').read().split('=', 1)[1].rstrip()[:-1]); S = data['stations']
# city: (main station, inhabitants in thousands)
C = {'Berlin':('Berlin Hbf',3700),'Hamburg':('Hamburg Hbf',1850),'München':('München Hbf',1500),'Köln':('Köln Hbf',1080),'Frankfurt':('Frankfurt(Main)Hbf',770),'Stuttgart':('Stuttgart Hbf',630),
 'Düsseldorf':('Düsseldorf Hbf',620),'Leipzig':('Leipzig Hbf',610),'Dortmund':('Dortmund Hbf',590),'Essen':('Essen Hbf',580),'Bremen':('Bremen Hbf',570),'Dresden':('Dresden Hbf',560),'Hannover':('Hannover Hbf',540),
 'Nürnberg':('Nürnberg Hbf',520),'Duisburg':('Duisburg Hbf',500),'Bonn':('Bonn Hbf',330),'Münster':('Münster(Westf)Hbf',320),'Karlsruhe':('Karlsruhe Hbf',310),'Mannheim':('Mannheim Hbf',310),'Augsburg':('Augsburg Hbf',300),
 'Kassel':('Kassel-Wilhelmshöhe',200),'Freiburg':('Freiburg(Breisgau) Hbf',230),'Mainz':('Mainz Hbf',220),'Erfurt':('Erfurt Hbf',215),'Rostock':('Rostock Hbf',210),'Würzburg':('Würzburg Hbf',130),'Ulm':('Ulm Hbf',130),'Göttingen':('Göttingen',120),'Heidelberg':('Heidelberg Hbf',160)}
WD = ['Montag','Dienstag','Mittwoch','Donnerstag','Freitag','Samstag','Sonntag']
slug = lambda t: re.sub('[^a-z]+', '-', t.lower().translate(str.maketrans({'ä':'ae','ö':'oe','ü':'ue','ß':'ss'})))
hm = lambda m: f'{m//60%24:02d}:{m%60:02d}'; nice = lambda s: re.sub(r'\s*(\([^)]*\))\s*', r' \1 ', s).strip()
def day(s): d = D.date.fromisoformat(s); return f"{d.day}. {['Januar','Februar','März','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember'][d.month-1]} {d.year}"
def direct(a, b):
    """Current direct trains with at least 30 counted trips; one per departure and arrival time."""
    rows, seen = [], set()
    for t in data['trains']:
        i = next((k for k, s in enumerate(t['s']) if S[s[0]] == a), -1); j = next((k for k, s in enumerate(t['s']) if S[s[0]] == b), -1)
        if i < 0 or j <= i or [i, j] in t.get('x', []): continue
        p, q = t['s'][i], t['s'][j]
        if p[2] is None or q[1] is None or q[1] <= p[2] or not q[8] or q[8][0] < 30: continue
        y = q[4] if sum(q[4][1:]) >= 30 else q[3]
        rows.append(dict(n=t['n'], dep=p[2]%1440, arr=q[1]%1440, dur=q[1]-p[2], avg=y[0], ok=q[8][2]/q[8][0], h=q[8][7]/q[8][0], trips=q[8][0], wk=q[7], d=t.get('d', 127)))
    rows.sort(key=lambda r: -r['trips']); out = []
    for r in rows:
        k = r['dep'], r['arr']
        if k not in seen: seen.add(k); out.append(r)
    return sorted(out, key=lambda r: r['dep'])
def mean(rows, f='avg'):
    n = sum(r['trips'] for r in rows); return sum(r['trips']*r[f] for r in rows)/n if n else 0
TREND = json.load(open('tools/trend.json', encoding='utf-8')) if os.path.exists('tools/trend.json') else {}
def trend(a, b):
    v = TREND.get(f'{a}|{b}')
    if not v: return ''
    y = sorted(v); p, q = v[y[0]][1], v[y[-1]][1]; d = q-p
    say = f'Schlechter als {y[0]}: damals {p}\u00a0%, heute {q}\u00a0%' if d <= -3 else f'Besser als {y[0]}: damals {p}\u00a0%, heute {q}\u00a0%' if d >= 3 else f'Kaum verändert seit {y[0]}: damals {p}\u00a0%, heute {q}\u00a0%'
    return f'<h2>{say}</h2><p class="nt">Fahrten, die höchstens 5 Minuten zu spät ankamen. Ausfälle zählen als verspätet.</p><div class="tr">'+''.join(f'<div><b>{v[k][1]} %</b><i style="height:{max(4, round(1.3*v[k][1]))}px"></i><span>{k}</span></div>' for k in y)+'</div><p class="nt">2022 bis 2024 aus Daten von Bahn-Vorhersage, Deutsche Bahn, OpenStreetMap, Trainline, DELFI, <a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL</a>. Alle direkten Züge, auch frühere.</p>'
routes = []
for a, (sa, pa) in C.items():
    for b, (sb, pb) in C.items():
        if a == b: continue
        r = direct(sa, sb)
        if len(r) >= 5 and sum(x['trips'] for x in r) >= 1000 and min(x['dur'] for x in r) >= 50: routes.append((pa*pb/(min(x['dur'] for x in r)/60), a, b, r))
routes = {(a, b): r for _, a, b, r in sorted(routes, key=lambda x: -x[0])[:150]}
def frame(title, desc, path, body):
    u = BASE+path; up = '../' if '/' in path else ''
    return f'''<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{u}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{u}"><meta property="og:type" content="website"><meta property="og:image" content="{BASE}vorschau.png"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}favicon-32.png?v=3" sizes="32x32"><link rel="icon" href="{up}favicon.svg?v=3" type="image/svg+xml"><link rel="stylesheet" href="{up}strecke.css"></head><body>
<header><div class="w"><a href="{up or './'}"><img src="{up}logo.svg" alt="" width="54" height="54"><span><b>Zugspätze</b>Der Gipfel der Verspätung</span></a></div></header><main class="w">
{body}</main><footer><div class="w"><p>Daten: Deutsche Bahn (<a href="https://creativecommons.org/licenses/by/4.0/deed.de">CC BY 4.0</a>, aufbereitet) über <a href="https://github.com/piebro/deutsche-bahn-data">deutsche-bahn-data</a>, Stand {day(data['to'])}. Schätzung aus vergangenen Fahrten, keine Live-Auskunft, Angaben ohne Gewähr. Prüfe deine Verbindung vor der Reise bei der Bahn.</p>
<p>© 2026 Vineeth Antony. Unabhängiges Projekt, kein Angebot der Deutschen Bahn. <a href="{up}impressum.html">Impressum und Datenschutz</a></p></div></footer>
<script>window.goatcounter={{no_onload:location.hostname!=='zugspaetze.de'}}</script><script data-goatcounter="https://zugspaetze.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script></body></html>
'''
pc = lambda x: f'{round(100*x)} %'
link = lambda a, b: f'<a href="{slug(a)}-{slug(b)}">{E(a)} → {E(b)}</a>'
def page(a, b, r):
    big = [x for x in r if x['trips'] >= 100] or r; n, best, worst = len(r), max(big, key=lambda x: (x['ok'], -x['avg'])), min(big, key=lambda x: (x['ok'], -x['avg']))
    avg, ok = mean(r), mean(r, 'ok'); fast = min(x['dur'] for x in r); T = []
    wk = []
    for i in range(7):
        c = sum(x['wk'][i][0] for x in r if x['wk']); wk.append(sum(x['wk'][i][0]*x['wk'][i][1] for x in r if x['wk'])/c if c >= 30 else None)
    T.append(f'<p class="lead">Von {E(a)} nach {E(b)} fahren {n} direkte Fernzüge mit genug Daten. Im Schnitt kommen sie <b>{round(avg)} Minuten zu spät</b> an. <b>{pc(ok)}</b> der Fahrten waren höchstens 5 Minuten zu spät, Ausfälle zählen als verspätet. Gerechnet über die letzten 12 Monate.</p>')
    T.append(f'<div class="two"><div class="box good"><h2>Am zuverlässigsten</h2><p><b>{E(best["n"])}</b>, ab {hm(best["dep"])} Uhr</p><p>{pc(best["ok"])} höchstens 5 Min. zu spät, im Schnitt {round(best["avg"])} Min.</p></div><div class="box bad"><h2>Am unpünktlichsten</h2><p><b>{E(worst["n"])}</b>, ab {hm(worst["dep"])} Uhr</p><p>{pc(worst["ok"])} höchstens 5 Min. zu spät, im Schnitt {round(worst["avg"])} Min.</p></div></div>')
    T.append(f'<p><a class="go" href="../#von={E(C[a][0])}&amp;nach={E(C[b][0])}">Wann musst du losfahren? Jetzt ausrechnen</a></p>')
    v = [(x, WD[i]) for i, x in enumerate(wk) if x is not None]; parts = [(t, [x for x in r if lo <= x['dep'] < hi]) for t, lo, hi in (('vor 9 Uhr', 0, 540), ('zwischen 9 und 15 Uhr', 540, 900), ('zwischen 15 und 20 Uhr', 900, 1200), ('nach 20 Uhr', 1200, 1440))]
    parts = [(mean(x), t) for t, x in parts if x]; s = ''
    if len(parts) > 1 and round(max(parts)[0]) > round(min(parts)[0]): s += f'<li>Züge {min(parts)[1]} sind im Schnitt {round(min(parts)[0])} Min. zu spät, Züge {max(parts)[1]} {round(max(parts)[0])} Min.</li>'
    if len(v) == 7 and round(max(v)[0]) > round(min(v)[0]): s += f'<li>Über alle Daten seit Juli 2024 ist {min(v)[1]} der pünktlichste Tag mit {round(min(v)[0])} Min. Verspätung, {max(v)[1]} der schlechteste mit {round(max(v)[0])} Min.</li>'
    late = max(big, key=lambda x: 1-x['h']); s += f'<li>Mehr als eine Stunde zu spät oder ausgefallen: am häufigsten {E(late["n"])} um {hm(late["dep"])} Uhr, bei {pc(1-late["h"])} der Fahrten.</li>'
    T.append(trend(a, b))
    T.append(f'<h2>Wann fährst du am besten?</h2><ul>{s}</ul>')
    T.append(f'<h2>Alle direkten Züge von {E(a)} nach {E(b)}</h2><p class="nt">{E(nice(C[a][0]))} bis {E(nice(C[b][0]))}, schnellste Fahrzeit {fast//60} Std. {fast%60} Min. Nicht jeder Zug fährt täglich.</p><div class="scroll"><table><thead><tr><th>Ab</th><th>An</th><th>Zug</th><th>Verspätung im Schnitt</th><th>Höchstens 5 Min. zu spät</th><th>Fahrten</th></tr></thead><tbody>'
      + ''.join(f'<tr><td>{hm(x["dep"])}</td><td>{hm(x["arr"])}</td><td>{E(x["n"])}</td><td>{round(x["avg"])} Min.</td><td><i style="--w:{round(100*x["ok"])}%"></i>{pc(x["ok"])}</td><td>{x["trips"]}</td></tr>' for x in r)+'</tbody></table></div>')
    more = ([(b, a)] if (b, a) in routes else [])+[k for k in routes if k[0] == a and k[1] != b][:6]+[k for k in routes if k[1] == b and k[0] != a][:4]
    T.append('<h2>Weitere Strecken</h2><ul class="links">'+''.join(f'<li>{link(*k)}</li>' for k in more)+'<li><a href="./">Alle Strecken</a></li></ul>')
    return frame(f'{a} → {b}: Welcher Zug ist pünktlich?', f'{a} nach {b}: {n} direkte Züge im Vergleich. Am zuverlässigsten ist {best["n"]} um {hm(best["dep"])} Uhr. Im Schnitt {round(avg)} Min. Verspätung.', f'{OUT}/{slug(a)}-{slug(b)}',
      f'<nav><a href="../">Startseite</a> › <a href="./">Strecken</a></nav><h1>{E(a)} → {E(b)}: Welcher Zug ist pünktlich?</h1>'+''.join(T))
os.makedirs(OUT, exist_ok=True)
for f in glob.glob(OUT+'/*.html'): os.remove(f)
for (a, b), r in routes.items(): open(f'{OUT}/{slug(a)}-{slug(b)}.html', 'w', encoding='utf-8').write(page(a, b, r))
rank = sorted(routes, key=lambda k: -mean(routes[k], 'ok')); row = lambda k: f'<li>{link(*k)} <span>{pc(mean(routes[k], "ok"))}</span></li>'
body = f'<nav><a href="../">Startseite</a></nav><h1>Wie pünktlich ist deine Strecke?</h1><p class="lead">{len(routes)} beliebte ICE- und IC-Strecken im Vergleich. Die Prozentzahl zeigt, wie viele Fahrten höchstens 5 Minuten zu spät ankamen. Ausfälle zählen als verspätet.</p><div class="two"><div><h2>Die pünktlichsten</h2><ol class="links">{"".join(map(row, rank[:10]))}</ol></div><div><h2>Die unpünktlichsten</h2><ol class="links">{"".join(map(row, rank[::-1][:10]))}</ol></div></div>'
for a in C:
    l = [k for k in routes if k[0] == a]
    if l: body += f'<h2>Ab {E(a)}</h2><ul class="links">{"".join(map(row, l))}</ul>'
open(f'{OUT}/index.html', 'w', encoding='utf-8').write(frame('Wie pünktlich ist deine Strecke? ICE und IC im Vergleich', f'{len(routes)} Strecken im Vergleich: Wo kommen ICE und IC pünktlich an, und wo nicht? Täglich aktualisiert.', f'{OUT}/', body))
urls = ['', 'nahverkehr', f'{OUT}/']+[f'{OUT}/{slug(a)}-{slug(b)}' for a, b in routes]
open('sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{BASE}{u}</loc><lastmod>{data["to"]}</lastmod></url>\n' for u in urls)+'</urlset>\n')
if len(routes) < 100: sys.exit('Not published: too few route pages')
print(len(routes), 'route pages; best', rank[0], pc(mean(routes[rank[0]], 'ok')), 'worst', rank[-1], pc(mean(routes[rank[-1]], 'ok')))
