"""Overhaul: Book tile. Domino Board (4 x 8 in, 1275 x 2475 px) used landscape."""
import json, math, sys
sys.path.insert(0, '/Users/peterhayward/Ranch/mightier/overhaul-2026-12-04/scripts')
from oh_lib import *

W, H = 2475, 1275
X0, X1, GAP = 112, 2363, 40
PY, PH = 700, 495          # page slots: top, height (round 5: taller, for a 0.8 in Inkling circle)
CR = 120                   # Inkling circle radius (240 px = 0.8 in; an Inkling is 0.75 in)
CY_UP = 130                # circle centre above the page box's bottom edge
BMX, BMW, BMH = 1838, 525, 560   # bookmark slot (a 1.75 in wide card tucked in, top half hanging off the tile)


def slots(n):
    w = (X1 - X0 - GAP * (n - 1)) / n
    return [(round(X0 + i * (w + GAP)), round(w)) for i in range(n)]


def dashed_circle(d, cx, cy, r, fill, width=5, n=22):
    for k in range(n):
        a0 = 360 / n * k
        d.arc((cx - r, cy - r, cx + r, cy + r), a0, a0 + 360 / n * 0.55, fill=fill, width=width)


def frame(n):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    # darken the lower part of the art so the pages stand out
    grad = Image.new('L', (1, H), 0)
    for y in range(H):
        t = max(0, (y - 560) / (H - 560))
        grad.putpixel((0, y), int(215 * min(1, t * 1.6)))
    shade = Image.new('RGBA', (W, H), INK)
    shade.putalpha(grad.resize((W, H)))
    im.alpha_composite(shade)
    d = ImageDraw.Draw(im)
    ink = icon('inkling', 200)
    ghost = ink.copy()
    ghost.putalpha(ghost.getchannel('A').point(lambda a: a * 0.22))
    for i, (x, w) in enumerate(slots(n)):
        d.rounded_rectangle((x, PY, x + w, PY + PH), 26, fill=(247, 239, 230, 246), outline=INK, width=6)
        # inkling footprint at the bottom of the page
        cy = PY + PH - CY_UP
        d.line((x + 26, PY + PH - 255, x + w - 26, PY + PH - 255), fill=PAPER2, width=4)
        dashed_circle(d, x + w / 2, cy, CR, INK, width=6, n=30)
        paste_c(im, ghost, x + w / 2, cy)
        # (round 4: no page-number tab; the chevrons and left-to-right position carry the order)
        if i < n - 1:   # chevron to the next page
            gx = x + w + GAP / 2
            d.polygon([(gx - 13, PY + 105), (gx + 15, PY + 130), (gx - 13, PY + 155)], fill=PAPER)
    # bookmark slot: tail of a bookmark hanging over the top edge
    bx, by = BMX, BMH
    shape = [(bx, -10), (bx + BMW, -10), (bx + BMW, by), (bx + BMW / 2, by - 70), (bx, by)]
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon(shape, fill=(247, 239, 230, 150))
    im.alpha_composite(ov)
    pts = shape[1:] + [shape[0]]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya)
        k = 0
        while k < L:
            a, b = k / L, min(1, (k + 26) / L)
            d.line((xa + (xb - xa) * a, ya + (yb - ya) * a, xa + (xb - xa) * b, ya + (yb - ya) * b), fill=INK, width=7)
            k += 44
    bm = Image.open(FR / 'OH_icon_bookmark.png').convert('RGBA') if (FR / 'OH_icon_bookmark.png').exists() else None
    if bm:
        bm.thumbnail((230, 230))
        paste_c(im, bm, bx + BMW / 2, 250)
    return im


def pick(n_to_val):
    """Print Shop expression choosing by the row's page count."""
    return "{{ '%s' if row.pages == '6' else ('%s' if row.pages == '5' else '%s') }}" % (n_to_val[6], n_to_val[5], n_to_val[4])


IMGS = {i['name'] for i in game()['images']}


def main():
    rows = []
    for b in sheet('Books'):
        if b['name'] == 'Bookshelf':
            continue
        pages = [b.get('page space %d' % i, '') or '' for i in range(1, 7)]
        n = len([p for p in pages if p.strip()])
        art = 'Book: ' + b['name']
        if art not in IMGS:
            print('NO ART', art)
        rows.append({'name': b['name'], 'genre': b['genre'], 'pages': n, **{'page%d' % (i + 1): pages[i] for i in range(6)},
                     'art': art, '_qty': qty(b)})
    cols = ['name', 'genre', 'pages'] + ['page%d' % i for i in range(1, 7)] + ['art']
    dsid = dataset('Overhaul: Book tile data', cols, rows)
    for n in (6, 5, 4):
        upload('OH book frame %d' % n, frame(n))
    gcol = "{{ '#245887' if row.genre == 'Voyages' else ('#4A7428' if row.genre == 'Epics' else '#4A3A55') }}"
    gicon = "{{ images.voyages.url if row.genre == 'Voyages' else (images.epics.url if row.genre == 'Epics' else images.gothichorror.url) }}"
    fexpr = "{{ images['OH book frame 6'].url if row.pages == '6' else (images['OH book frame 5'].url if row.pages == '5' else images['OH book frame 4'].url) }}"
    L = [
        box('Paper', 0, 0, W, H, PAPER),
        image('Art', 0, 0, W, H, "{{ images[row.art].url }}", fit='cover', pos='middle-center'),
        image('Frame (pages, bookmark slot)', 0, 0, W, H, fexpr, fit='fill'),
        box('Title ribbon', -40, 96, 1500, 190, gcol, radius=95, border=PAPER, bw=6),
        box('Genre badge', 86, 78, 226, 226, PAPER, radius=113, border=gcol, bw=8),
        image('Genre icon', 116, 108, 166, 166, gicon, fit='contain'),
        text('Title', 336, 108, 1090, 166, '{{row.name}}', styles="{{ 'h100_' ~ replace(row.genre, ' ', '_') }}",
             color=PAPER, align='left'),
        box('Genre tab', 336, 292, 420, 62, PAPER, radius=31, border=gcol, bw=5),
        text('Genre name', 356, 298, 380, 50, '{{ row.genre | upper }}', styles='h100', fontName='Arimo Bold', color=gcol),
    ]
    for i in range(6):
        xs = {n: (slots(n)[i] if i < n else (0, 10)) for n in (6, 5, 4)}
        L.append(text('Page %d' % (i + 1), pick({n: xs[n][0] + 22 for n in xs}), PY + 24,
                      pick({n: xs[n][1] - 44 for n in xs}), 206, '{{row.page%d}}' % (i + 1), styles='h100',
                      fontName='Arimo Bold', fontSize='120',
                      render="{{ 'true' if row.page%d else 'false' }}" % (i + 1)))
    did = design('Overhaul: Book tile', 'DominoBoard', 1275, 2475, dsid, L, turn=True, ncols=len(rows))
    render(did, 'book-tiles')


main()
