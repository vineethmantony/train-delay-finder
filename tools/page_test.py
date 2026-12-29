"""Open the page like a visitor and check that it works in every language."""
import os, sys
from playwright.sync_api import sync_playwright
url = 'file://'+os.path.abspath('index.html'); bad = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for l in ('de','en'):
        for w in (1100, 360):
            g = b.new_page(viewport={'width': w, 'height': 800}); g.on('pageerror', lambda e: bad.append(f'{l}: {e}'))
            g.goto(f'{url}?lang={l}'); g.wait_for_timeout(1500)
            if not g.locator('#list > *').count() or not g.locator('#must').inner_text().strip(): bad.append(f'{l} {w}: empty page')
            g.fill('#from', 'Karlsruhe Hbf'); g.fill('#to', 'Rostock Hbf'); g.click('#go'); g.wait_for_timeout(300)
            g.evaluate("document.querySelectorAll('.fold').forEach(e=>e.open=true)")
            if not (g.locator('#list > *').count() or g.locator('#chg1 article').first.is_visible()): bad.append(f'{l} {w}: no connections with a change')
            if g.evaluate('document.documentElement.scrollWidth') > w: bad.append(f'{l} {w}: too wide')
    g = b.new_page(viewport={'width': 360, 'height': 800}); g.on('pageerror', lambda e: bad.append(f'route page: {e}'))
    g.goto('file://'+os.path.abspath('nahverkehr.html')); g.wait_for_timeout(300)
    if g.evaluate('document.documentElement.scrollWidth') > 360 or not g.inner_text('.tabs').strip(): bad.append('regional page broken')
    for f in ('index', 'muenchen-hamburg'):
        g.goto('file://'+os.path.abspath(f'strecke/{f}.html')); g.wait_for_timeout(200)
        if g.evaluate('document.documentElement.scrollWidth') > 360: bad.append(f'{f}: too wide')
    g.goto(url+'#von=Köln Hbf&nach=München Hbf'); g.wait_for_timeout(1500)
    if g.locator('.tr').count() > 8:
        g.click('#all'); g.wait_for_timeout(100)
        if g.locator('.tr:visible').count() != g.locator('.tr').count(): bad.append('show all trains does not work')
    if g.input_value('#from') != 'Köln Hbf' or g.input_value('#to') != 'München Hbf': bad.append('link from a route page does not fill in the route')
print(bad or 'page works'); sys.exit(bool(bad))
