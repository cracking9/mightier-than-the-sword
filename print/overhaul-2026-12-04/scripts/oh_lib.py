"""Shared helpers for the 4 Dec 2026 visual overhaul mock-ups.
Print Shop API (new "Overhaul: ..." designs only; never touches existing designs) + PIL drawing helpers."""
import base64, io, json, secrets, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

G = 'kx7etfzq7cqwd9b0zf8n35mdzh8j5x1n'
PS = 'http://127.0.0.1:42590'
OUT = Path('/Users/peterhayward/Ranch/mightier/overhaul-2026-12-04')
FR = OUT / 'frames'
FR.mkdir(exist_ok=True)
LIB = Path('/Users/peterhayward/Projects/print-shop/library/mightier-than-the-sword-chapters--kx7etfzq7cqwd9b0zf8n35mdzh8j5x1n')
ICONS = Path('/Users/peterhayward/Ranch/mightier/icons-2026-12-04')
TTS = Path('/Users/peterhayward/Projects/print-shop/data/tts') / G
TEMPLATE_DESIGN = 'k57d3ar8xe3ssydeen9850q1k58k7tf4'   # read only: prop templates

# ---- palette -------------------------------------------------------------
INK = '#1B2A38'
PAPER = '#F7EFE6'
PAPER2 = '#EADCC6'
GOLD = '#C9A24B'
RED = '#8E2C2C'
GENRE = {  # dark band, light tint
    'Voyages': ('#245887', '#D6E6F2'),
    'Epics': ('#4A7428', '#E1ECD3'),
    'Gothic Horror': ('#4A3A55', '#DCD5E0'),
}
GENRE_FONT = {'Voyages': 'Parisienne-Regular.ttf', 'Epics': 'ALFABET_.ttf', 'Gothic Horror': 'Jacquard24-Regular.ttf'}
GENRE_ICON = {'Voyages': 'voyages', 'Epics': 'epics', 'Gothic Horror': 'gothichorror'}
PLAYER = {'Blue': '#2F7FD1', 'Green': '#43A047', 'Purple': '#8E4EC6', 'Red': '#D8362B', 'Yellow': '#F2B705'}


def font(name='Arimo_Bold.ttf', size=40):
    return ImageFont.truetype(str(LIB / 'fonts' / name), size)


def icon(name, size):
    p = ICONS / (name + '.png')
    im = Image.open(p).convert('RGBA')
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    im.thumbnail((size, size), Image.LANCZOS)
    return im


def paste_c(base, im, cx, cy):
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def text_c(d, xy, s, f, fill=INK, anchor='mm', **kw):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, **kw)


# ---- API -----------------------------------------------------------------
def api(method, path, body=None, timeout=300):
    req = urllib.request.Request(PS + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', 'X-PrintShop': '1'}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            t = r.read().decode()
    except urllib.error.HTTPError as e:
        raise SystemExit(f'{method} {path}: {e.code} {e.read().decode()[:500]}')
    return json.loads(t) if t.strip().startswith(('{', '[')) else t


def game():
    return api('GET', f'/api/games/{G}')


def upload(name, im):
    """name must start with 'OH ' (new picture names only)."""
    assert name.startswith('OH '), name
    if isinstance(im, (str, Path)):
        data = Path(im).read_bytes()
    else:
        b = io.BytesIO()
        im.save(b, 'PNG')
        data = b.getvalue()
        im.save(FR / (name.replace(' ', '_').replace(':', '') + '.png'))
    api('POST', f'/api/games/{G}/images', {'name': name, 'data': 'data:image/png;base64,' + base64.b64encode(data).decode()})
    return "{{ images['%s'].url }}" % name


def dataset(name, columns, rows):
    """rows: list of dicts. New 'Overhaul: ...' data only."""
    assert name.startswith('Overhaul: '), name
    g = game()
    ds = next((d for d in g['datasets'] if d['name'] == name), None)
    if not ds:
        ds = api('POST', f'/api/games/{G}/datasets', {'name': name, 'columns': columns})
        ds = ds.get('dataset', ds)
    dsid = ds['id']
    cur = api('GET', f'/api/games/{G}/datasets/{dsid}')
    cur = cur.get('dataset', cur)
    old = cur.get('rows') or []
    new = []
    for i, r in enumerate(rows):
        rid = old[i]['id'] if i < len(old) else secrets.token_hex(16)
        new.append({'id': rid, 'quantity': int(r.get('_qty', 1)), 'values': {c: str(r.get(c, '')) for c in columns}})
    api('PUT', f'/api/games/{G}/datasets/{dsid}', {'columns': columns, 'rows': new})
    return dsid


_T = {}


def _templates():
    if not _T:
        d = api('GET', f'/api/games/{G}/designs/{TEMPLATE_DESIGN}')
        d = d.get('design', d)
        for grp in d['groups']:
            for l in grp['layers']:
                _T.setdefault(l['type'], dict(l['props']))
    return _T


def box(name, x, y, w, h, fill, radius=0, border=None, bw=0, opacity=100, **kw):
    p = dict(_templates()['box'])
    p.update(x=x, y=y, width=w, height=h, fillType='color', fillColor1=fill, cornerRadius=radius,
             cornerType='round' if radius else 'square', fillOpacity=opacity,
             borderType='color' if border else 'none', borderColor=border or '#000000', borderThickness=bw, zIndexEnabled='false')
    p.update(kw)
    return {'type': 'box', 'name': name, 'props': {k: str(v) for k, v in p.items()}}


def image(name, x, y, w, h, src, fit='cover', radius=0, pos='middle-center', **kw):
    p = dict(_templates()['image'])
    p.update(x=x, y=y, width=w, height=h, image=src, objectFit=fit, objectPosition=pos, cornerRadius=radius,
             cornerType='round' if radius else 'square', zIndexEnabled='false')
    p.update(kw)
    return {'type': 'image', 'name': name, 'props': {k: str(v) for k, v in p.items()}}


def text(name, x, y, w, h, txt, styles='h100', color=INK, align='center', valign='middle', fontName=None, fontSize=None, **kw):
    p = dict(_templates()['text'])
    p.update(x=x, y=y, width=w, height=h, text=txt, styles=styles, color=color, horizontalAlignment=align,
             verticalAlignment=valign, fitToSize='true', heightBoundary='defined', widthBoundary='defined',
             fontName=fontName or '-inherit-', fontSize=fontSize or '-inherit-', lineSpacing='0', zIndexEnabled='false')
    p.update(kw)
    return {'type': 'text', 'name': name, 'props': {k: str(v) for k, v in p.items()}}


def grid_for(dsid):
    """TTS grid that fits the dataset's cards (quantities counted), at most 10 x 7."""
    cur = api('GET', f'/api/games/{G}/datasets/{dsid}')
    cur = cur.get('dataset', cur)
    n = sum(int(r.get('quantity', 1) or 0) for r in cur.get('rows') or []) or 1
    cols = min(10, n)
    rows = min(7, -(-n // cols))
    return cols, rows


def design(name, comp, w, h, dsid, face, back=None, turn=False, ncols=None, back_type='single', max_px=8192):
    """Create or refresh a NEW 'Overhaul: ...' design. comp = CS3/TGC identity, w x h = its upright bleed pixels."""
    assert name.startswith('Overhaul: '), name
    g = game()
    d0 = next((d for d in g['designs'] if d['name'] == name), None)
    if not d0:
        r = api('POST', f'/api/games/{G}/designs', {'name': name, 'component': 'PokerDeck'})
        d0 = r.get('design', r)
    did = d0['id']
    d = api('GET', f'/api/games/{G}/designs/{did}')
    d = d.get('design', d)
    ds = next(x for x in game()['datasets'] if x['id'] == dsid)
    cid = 'oh-' + comp.lower()
    d['component'] = {'_id': cid, 'identity': comp, 'name': comp, 'width': w, 'height': h, 'sizeKnown': True,
                      'size': {'pixels': [w, h]}}
    d['componentId'] = cid
    d['turn'] = bool(turn)
    d['datasetId'], d['dataset'] = dsid, ds['name']
    d['backType'] = back_type
    cols, rows = grid_for(dsid)
    d['cs3'] = {'preferences': {'exportPreferences': {'ttsXItems': cols, 'ttsYItems': rows, 'ttsMaxImageSize': max_px}}}
    for grp in d['groups']:
        grp['layers'] = []
    api('PUT', f'/api/games/{G}/designs/{did}', d)
    gids = {grp['name']: grp['id'] for grp in d['groups']}
    for side, layers in (('Face', face), ('Back', back or [])):
        for l in layers:
            api('POST', f'/api/games/{G}/designs/{did}/layers', {'group': gids[side], **l})
    return did


REN = OUT / 'renders'


def slug(s):
    import re
    return re.sub(r'[^a-z0-9]+', '-', s.lower().replace('’', '').replace("'", '')).strip('-')


def render(did, folder, back_name=None):
    """Render the design's TTS sheets and cut one PNG per data row (first copy) into renders/<folder>/NN-<name>.png;
    unique backs go beside as NN-<name>-back.png, a single shared back as <back_name>.png. Returns the face paths."""
    r = api('POST', f'/api/games/{G}/tts-sheets', {'design': did}, timeout=900)
    if r.get('formula_errors'):
        print('FORMULA ERRORS', r['formula_errors'])
    od = REN / folder
    od.mkdir(parents=True, exist_ok=True)
    ims, out, seen = {}, [], set()
    for c in r['cards']:
        if c['row_id'] in seen:
            continue
        seen.add(c['row_id'])
        sh = r['sheets'][c['sheet']]
        sides = [('face', '')] + ([('back', '-back')] if sh.get('unique_back') and sh['back'] != sh['face'] else [])
        for side, suf in sides:
            key = sh[side]
            if key not in ims:
                ims[key] = Image.open(key).convert('RGBA')
            im = ims[key]
            cw, ch = im.width // sh['num_width'], im.height // sh['num_height']
            x, y = c['slot'] % sh['num_width'], c['slot'] // sh['num_width']
            p = od / ('%02d-%s%s.png' % (len(seen), slug(c['name'] or 'row'), suf))
            im.crop((x * cw, y * ch, (x + 1) * cw, (y + 1) * ch)).save(p)
            if side == 'face':
                out.append(p)
    if back_name and r['sheets'] and not r['sheets'][0].get('unique_back'):
        Image.open(r['sheets'][0]['back']).save(od / (back_name + '.png'))
    print(did, r.get('grid'), r.get('count'), 'cards,', len(out), 'rows ->', od)
    return out


# ---- sheet data (Google Sheet pulls of 4 Dec 2026; the sheet itself is never edited) ------------------------------
SHEET = Path('/Users/peterhayward/Ranch/mightier')
TAG_FIX = {'<combat/>': '<conflict/>', '<pageinklings/>': '<pageinkling/>'}


def fix_tags(s):
    for a, b in TAG_FIX.items():
        s = s.replace(a, b)
    return s.strip()


def sheet(tab):
    raw = json.load(open(SHEET / ('sheet-%s-2026-12-04.json' % tab)))
    hdr = raw[0]
    return [{h: fix_tags(v) if isinstance(v, str) else v for h, v in zip(hdr, list(r) + [''] * (len(hdr) - len(r)))}
            for r in raw[1:] if any(str(x).strip() for x in r)]


def qty(r):
    try:
        return max(1, int(float(r.get('copies') or 1)))
    except ValueError:
        return 1
