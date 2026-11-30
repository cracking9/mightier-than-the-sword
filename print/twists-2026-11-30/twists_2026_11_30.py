"""Load the sheet's Twists tab (30 Nov 2026 format: copies, name, text) into the Print Shop design "Twists (30 Nov)" (GM).
Re-run after any sheet edit. Usage: twists_2026_11_30.py"""
import csv, io, json, urllib.request
GAME = 'kx7etfzq7cqwd9b0zf8n35mdzh8j5x1n'
DS = 'psd958452a6025463758e7a1c773c94b'
SHEET = '1BTtI27_6SqO6YJhufK1WaawX9lgafQbZwg-X9Dz1pJY'
API = f'http://127.0.0.1:42590/api/games/{GAME}'
H = {'Content-Type': 'application/json', 'X-PrintShop': '1'}

def call(method, url, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None, H, method=method)
    return json.loads(urllib.request.urlopen(req, timeout=60).read())

text = urllib.request.urlopen(f'https://docs.google.com/spreadsheets/d/{SHEET}/gviz/tq?tqx=out:csv&sheet=Twists', timeout=30).read().decode()
rows = [r for r in csv.DictReader(io.StringIO(text)) if r.get('name', '').strip() and r.get('copies', '').strip() not in ('', '0')]
old = call('GET', f'{API}/datasets/{DS}')
ids = [r['id'] for r in old['rows']]
out = []
for i, r in enumerate(rows):
    rid = ids[i] if i < len(ids) else None
    row = {'quantity': float(r['copies']), 'values': {'name': r['name'].strip(), 'effect': r['text'].strip()}}
    if rid: row['id'] = rid
    out.append(row)
call('PUT', f'{API}/datasets/{DS}', {'columns': ['name', 'effect'], 'rows': out})
call('POST', f'{API}/designs/ps118d266c71ef8b7f113a489078f616/rename', {'name': 'Twists (30 Nov)'})
print(len(out), 'twists,', int(sum(r['quantity'] for r in out)), 'cards')
