"""Load the sheet's Subplots tab (30 Nov 2026 format: copies, genre, theme, name, text) into the Print Shop
design "Subplots (30 Nov)" (GM), a copy of the "Twists (30 Nov)" layout with a genre-coloured wash.
Also makes the genre book icons epbook / ghbook / vabook (Peter 30 Nov: "each book is just a book
specifically of that genre, can be represented by color") and maps pageinkling -> page, inklings -> inkling.
Re-run after any sheet edit. Usage: subplots_2026_11_30.py [--icons-only]"""
import base64, csv, io, json, re, sys, urllib.request
from pathlib import Path
GAME = 'kx7etfzq7cqwd9b0zf8n35mdzh8j5x1n'
TWISTS = 'k572zesjc6zj8kzgmhmjbwpsgd8k72px'
NAME = 'Subplots (30 Nov)'
SHEET = '1BTtI27_6SqO6YJhufK1WaawX9lgafQbZwg-X9Dz1pJY'
API = f'http://127.0.0.1:42590/api/games/{GAME}'
H = {'Content-Type': 'application/json', 'X-PrintShop': '1'}
OUT = Path(__file__).resolve().parent / 'icons-2026-11-30'
WASH = {'Voyages': '#D6E6F2', 'Epics': '#E1ECD3', 'Gothic Horror': '#DCD5E0'}  # genre_tint.py
INK = {'Voyages': '#245887', 'Epics': '#4A7428', 'Gothic Horror': '#4A3A55'}
TAGS = {'pageinkling': 'page', 'inklings': 'inkling'}


def call(method, url, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None, H, method=method)
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def book(fill):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
            '<g stroke="#263D49" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M3 5.25c3.55-.85 6.55-.25 9 1.8v12.2c-2.45-2.05-5.45-2.65-9-1.8z" fill="{fill}"/>'
            f'<path d="M21 5.25c-3.55-.85-6.55-.25-9 1.8v12.2c2.45-2.05 5.45-2.65 9-1.8z" fill="{fill}"/>'
            '<path d="M12 7.05v12.2" fill="none"/></g></svg>')


icons = {'epbook': book(INK['Epics']), 'ghbook': book(INK['Gothic Horror']), 'vabook': book(INK['Voyages'])}
have = {i['name'] for i in call('GET', API)['images']}
for name, s in icons.items():
    (OUT / f'{name}.svg').write_text(s)
    if name not in have:
        call('POST', f'{API}/images', {'name': name, 'data': 'data:image/svg+xml;base64,' + base64.b64encode(s.encode()).decode()})
        print('icon added', name)
if '--icons-only' in sys.argv:
    sys.exit()

text = urllib.request.urlopen(f'https://docs.google.com/spreadsheets/d/{SHEET}/gviz/tq?tqx=out:csv&sheet=Subplots', timeout=30).read().decode()
rows = [r for r in csv.DictReader(io.StringIO(text)) if r.get('name', '').strip() and r.get('copies', '').strip() not in ('', '0')]
known = {i['name'] for i in call('GET', API)['images']}
fix = lambda t: re.sub(r'<([a-z_]+)/>', lambda m: f'<{TAGS.get(m.group(1), m.group(1))}/>', t.strip())
bad = sorted({t for r in rows for t in re.findall(r'<([a-z_]+)/>', fix(r['text']))} - known)
assert not bad, f'tags with no image: {bad}'

g = call('GET', API)
did = next((d['id'] for d in g['designs'] if d['name'] == NAME), None)
if not did:
    did = call('POST', f'{API}/designs/{TWISTS}/duplicate', {'name': NAME, 'data': 'copy'})['design']['id']
d = call('GET', f'{API}/designs/{did}')
ds = d['datasetId']
call('POST', f'{API}/datasets/{ds}/rename', {'name': 'Subplots (30 Nov) data'})
face = d['groups'][0]
if not any(l['name'] == 'Genre Wash' for l in face['layers']):
    pick = "{{ " + " else ".join(f"'{c}' if row.genre == '{n}'" for n, c in WASH.items()) + " else '#FFFFFF' }}"
    call('POST', f'{API}/designs/{did}/layers', {'group': face['id'], 'type': 'box', 'name': 'Genre Wash', 'index': 0, 'props': {
        'x': '0', 'y': '0', 'width': '{{ design.width }}', 'height': '{{ design.height }}', 'fillType': 'color',
        'fillColor1': pick, 'fillOpacity': '100', 'borderType': 'none', 'render': 'true'}})
old = call('GET', f'{API}/datasets/{ds}')
ids = [r['id'] for r in old['rows']]
out = []
for i, r in enumerate(rows):
    row = {'quantity': float(r['copies']), 'values': {'name': r['name'].strip(), 'genre': r['genre'].strip(), 'effect': fix(r['text'])}}
    if i < len(ids): row['id'] = ids[i]
    out.append(row)
call('PUT', f'{API}/datasets/{ds}', {'columns': ['name', 'genre', 'effect'], 'rows': out})
print(did, ds, len(out), 'subplots,', int(sum(r['quantity'] for r in out)), 'cards')
for r in out: print(' ', r['values']['genre'][:7], '|', r['values']['name'], '|', r['values']['effect'].replace('\n', '⏎'))
