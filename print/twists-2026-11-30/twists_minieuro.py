"""Twists (30 Nov) design -> mini euro (44 x 68 mm), no background colour (Peter, 30 Nov 2026, GM).
Print Shop prints at the true mini euro size; CS3 has no mini euro component, so the design is sent there
as its Mini Deck (1.75 x 2.5 in), the closest it has. The text fills the safe area, so it reflows on either.
Usage: twists_minieuro.py"""
import json, urllib.request
from pathlib import Path
GAME = 'kx7etfzq7cqwd9b0zf8n35mdzh8j5x1n'
DID = 'ps118d266c71ef8b7f113a489078f616'
API = f'http://127.0.0.1:42590/api/games/{GAME}'
H = {'Content-Type': 'application/json', 'X-PrintShop': '1'}
MM = 300 / 25.4
COMP = {'_id': 'psminieuro44x68deck00000000000000', 'name': 'MiniDeck', 'label': 'Mini euro 44 x 68 mm',
        'width': round(44 * MM + 75), 'height': round(68 * MM + 75), 'bleed': 37.5, 'sizeKnown': True}

def call(method, url, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None, H, method=method)
    return json.loads(urllib.request.urlopen(req, timeout=60).read())

d = call('GET', f'{API}/designs/{DID}')
d['component'], d['componentId'] = COMP, COMP['_id']
for g in d['groups']:
    for l in g['layers']:
        if l['name'] == 'Header Band':
            l['trashed'] = True          # the lilac background
        if l['name'] == 'Effect':
            l['props'].update({'x': '{{ design.safe.left }}', 'y': '{{ design.safe.top }}',
                               'width': '{{ design.safe.width }}', 'height': '{{ design.safe.height }}'})
call('PUT', f'{API}/designs/{DID}', d)
# the game lists its card sizes too
gj = next(Path('/Users/peterhayward/Projects/print-shop/library').glob(f'*--{GAME}')) / 'game.json'
g = json.loads(gj.read_text())
if not any(c.get('_id') == COMP['_id'] for c in g.get('components', [])):
    g['components'].append(COMP)
    gj.write_text(json.dumps(g, indent=1, ensure_ascii=False) + '\n')
print('size', COMP['width'], 'x', COMP['height'], 'px with bleed')
