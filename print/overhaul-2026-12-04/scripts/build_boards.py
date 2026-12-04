"""Overhaul mock-ups: The Bookshelf (Large Hex Mat) and the Plotline track (Half Board, landscape).
Round 2: no explaining words. Layout, numbering, arrows, icons and shape carry the meaning."""
import json, math, sys
sys.path.insert(0, '/Users/peterhayward/Ranch/mightier/overhaul-2026-12-04/scripts')
from oh_lib import *

only = sys.argv[1:]
BM = Image.open(FR / 'OH_icon_bookmark.png').convert('RGBA')


def dashed_poly(d, pts, fill, width=7, dash=26, gap=18):
    pts = list(pts) + [pts[0]]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya)
        k = 0
        while k < L:
            a, b = k / L, min(1, (k + dash) / L)
            d.line((xa + (xb - xa) * a, ya + (yb - ya) * a, xa + (xb - xa) * b, ya + (yb - ya) * b), fill=fill, width=width)
            k += dash + gap


def dashed_circle(d, cx, cy, r, fill, width=5, n=20):
    for k in range(n):
        a0 = 360 / n * k
        d.arc((cx - r, cy - r, cx + r, cy + r), a0, a0 + 360 / n * 0.55, fill=fill, width=width)


def ghost(name, size, alpha=0.25):
    im = icon(name, size)
    im.putalpha(im.getchannel('A').point(lambda a: int(a * alpha)))
    return im


# ------------------------------------------------------------------ The Bookshelf
def shelf():
    W, H, S = 2925, 2550, 2925
    oy = (S - H) // 2                       # square canvas so the corner bands can be turned about the centre
    wood = Image.open(OUT / 'art' / 'shelf-wood.png').convert('RGBA').resize((S, S), Image.LANCZOS)
    base = wood.copy()
    # one corner band, drawn along the bottom edge, facing the player sitting there
    band = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(band)
    yb, D = oy + H, 790
    k = 731 / 1275                          # slope of the hex sides
    trap = [(731 - D * k, yb - D), (2194 + D * k, yb - D), (2194, yb), (731, yb)]
    dark = Image.blend(wood, Image.new('RGBA', (S, S), INK), 0.62)
    m = Image.new('L', (S, S), 0)
    ImageDraw.Draw(m).polygon(trap, fill=255)
    band.paste(dark, (0, 0), m)
    d.line((trap[0], trap[1]), fill=GOLD, width=12)
    # Round 6 (playtest): each genre's band runs right to the board's edge, where its book pile lies flush against it
    # (the edge is the trim line, 37.5 px inside the bleed; the panel runs on into the bleed)
    y0, y1 = yb - D + 24, yb
    # genre marker slot (2 in tile): a ghost of the marker itself, no caption; its outer side on the edge
    sx, q = 900, 606
    sy_ = yb - 43 - q
    d.rounded_rectangle((sx, sy_, sx + q, sy_ + q), 30, fill=(247, 239, 230, 60))
    dashed_poly(d, [(sx, sy_), (sx + q, sy_), (sx + q, sy_ + q), (sx, sy_ + q)], PAPER, width=8)
    d.rounded_rectangle((sx + 50, sy_ + 50, sx + q - 50, sy_ + 180), 40, fill=(247, 239, 230, 110))
    d.ellipse((sx + 62, sy_ + 58, sx + 176, sy_ + 172), fill=(247, 239, 230, 190))
    d.rounded_rectangle((sx + 50, sy_ + 200, sx + q - 50, sy_ + q - 50), 40, fill=(247, 239, 230, 70))
    # backstory area for this pile's book: hourglass only
    bx = sx + q + 44
    poly = [(bx, y0), (2194 + (yb - y0) * k - 190, y0), (2194 + (yb - y1) * k - 190, y1), (bx, y1)]
    d.polygon(poly, fill=(247, 239, 230, 235), outline=INK, width=6)
    paste_c(band, ghost('backstory', 340, 0.22), bx + 330, (y0 + y1 - 37.5) / 2 + 20)
    paste_c(band, icon('backstory', 96), bx + 80, y0 + 82)
    for ang in (180, 60, -60):              # top, lower left, lower right
        base.alpha_composite(band.rotate(ang, resample=Image.BICUBIC, center=(S / 2, S / 2)))
    im = base.crop((0, oy, W, oy + H))
    d = ImageDraw.Draw(im)
    # centre panel: name, the one page design, and 7 numbered slots hanging from it
    # Round 3: the free middle of the mat is a downward triangle, so the panel is a trapezoid kept 36 px inside its sides
    # (the round-2 rectangle crossed the lower-left and lower-right bands). Smaller sockets so all 7 fit above the plank.
    xin = lambda y: 623.5 + 36 * 1.1547 + (y - 790.5) * 0.5774
    # Round 4 (playtest): the 7 page spaces now hold a real 0.75 in Inkling: 4 over 3, each a white socket with a
    # dashed ring of 0.79 in, no numbers (every shelf page is the same). The panel runs lower to take the second row.
    pt, pb = 812, 1600
    d.polygon([(xin(pt), pt), (W - xin(pt), pt), (W - xin(pb), pb), (xin(pb), pb)], fill=PAPER, outline=INK, width=8)
    d.line((950, 942, 1975, 942), fill=GOLD, width=8)
    SR, RR, SP = 124, 118, 264             # socket radius, dashed ring radius, centre spacing (px at 300 dpi)
    row1 = [(1462.5 + (i - 1.5) * SP, 1208) for i in range(4)]
    row2 = [(1462.5 + (i - 1) * SP, 1208 + SP * 0.866) for i in range(3)]
    for cx, cy in row1 + row2:
        d.ellipse((cx - SR, cy - SR, cx + SR, cy + SR), fill='#FFFFFF', outline=INK, width=6)
        dashed_circle(d, cx, cy, RR, INK, width=6, n=24)
        paste_c(im, ghost('inkling', 200, 0.22), cx, cy)
    # the Bookshelf's own backstory: hourglass only
    ya, ybm = 1640, 1990
    xl = lambda y: 912 + (y - 1275) * k + 40
    poly = [(xl(ya), ya), (W - xl(ya), ya), (W - xl(ybm), ybm), (xl(ybm), ybm)]
    d.polygon(poly, fill=(247, 239, 230, 240), outline=INK, width=8)
    paste_c(im, ghost('backstory', 240, 0.2), 1462, (ya + ybm) / 2 + 10)
    paste_c(im, icon('backstory', 96), xl(ya) + 150, ya + 86)
    upload('OH bookshelf board', im)
    raw = json.load(open('/Users/peterhayward/Ranch/mightier/sheet-Books-2026-12-04.json'))
    row = dict(zip(raw[0], next(r for r in raw[1:] if r[1] == 'Bookshelf')))
    ds = dataset('Overhaul: Bookshelf data', ['name', 'page'], [{'name': 'The Bookshelf', 'page': row['page space 1']}])
    L = [
        image('Board (corners, 7 pages, backstory)', 0, 0, W, H, "{{ images['OH bookshelf board'].url }}", fit='fill'),
        text('Title', 930, 820, 1065, 110, '{{row.name}}', styles='h100', fontName='Arimo Bold'),
        text('What every page gives', 930, 952, 1065, 116, '{{row.page}}', styles='h100', fontName='Arimo Bold'),
    ]
    did = design('Overhaul: The Bookshelf', 'LargeHexMat', W, H, ds, L)
    render(did, 'bookshelf')


# ------------------------------------------------------------------ Plotline track
def plotline(three=False):
    W, H = 3075, 1575
    im = Image.new('RGBA', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    for y in range(120, H, 86):              # ruled manuscript paper
        d.line((0, y, W, y), fill='#E3D6C0', width=3)
    d.rectangle((0, 0, W, H), outline=PAPER2, width=60)
    sx, sy, oxx, oyy = 4.72, 3.55, 130, 170

    def P(x, y):
        return (oxx + x * sx, oyy + y * sy)
    # Matt's layout (his 610 x 366 drawing), node = (x, y, kind, count)
    N = {
        't1': (112, 182, 'pageinkling', 3), 't2': (181, 150, 'buffinkling', 1), 't3': (248, 118, 'bookmark', 1),
        't4': (323, 92, 'twist', 3), 't5': (402, 88, 'pageinkling', 4), 't6': (486, 28, 'bookmark', 1), 't7': (560, 68, 'book', 1),
        's0': (30, 252, 'start', 0), 'm1': (98, 255, 'buffinkling', 1), 'm2': (163, 258, 'pageinkling', 3), 'm3': (234, 248, 'buffinkling', 1),
        'm4': (283, 228, 'twist', 2), 'm5': (345, 212, 'buffinkling', 1), 'm6': (410, 196, 'pageinkling', 3), 'm7': (482, 177, 'buffinkling', 1),
        'm8': (560, 170, 'book', 1),
        'b1': (66, 330, 'twist', 2), 'b2': (136, 337, 'bookmark', 1), 'b3': (198, 340, 'twist', 2),
        'b4': (265, 332, 'bookmark', 1), 'b5': (327, 316, 'pageinkling', 3), 'b6': (406, 294, 'bookmark', 1), 'b7': (472, 287, 'twist', 3),
        'b8': (560, 288, 'book', 1),
        'f1': (236, 176, 'face_down_twist', 1), 'f2': (306, 270, 'face_down_twist', 1),
    }
    lines = [['s0', 't1', 't2', 't3', 't4', 't5', 't7'], ['t5', 't6', 't7'], ['s0', 'm1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'm8'],
             ['s0', 'b1', 'b2', 'b3', 'b4', 'b5', 'b6', 'b7', 'b8']]
    hops = [('b1', 'm1'), ('m1', 't1'), ('t1', 'm2'), ('m2', 'b2'), ('m4', 'f1'), ('f1', 't3'), ('b5', 'f2'), ('f2', 'm4')]
    for ln in lines:
        pts = [P(*N[k][:2]) for k in ln]
        d.line(pts, fill=INK, width=14, joint='curve')
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):      # a chevron on every link: you travel left to right
            L = math.hypot(xb - xa, yb - ya)
            ux, uy = (xb - xa) / L, (yb - ya) / L
            mx, my = (xa + xb) / 2, (ya + yb) / 2
            d.polygon([(mx + ux * 26, my + uy * 26), (mx - ux * 14 - uy * 24, my - uy * 14 + ux * 24),
                       (mx - ux * 14 + uy * 24, my - uy * 14 - ux * 24)], fill=INK)
    for a, b in hops:
        (xa, ya), (xb, yb) = P(*N[a][:2]), P(*N[b][:2])
        L = math.hypot(xb - xa, yb - ya)
        t = 0
        while t < L:
            p, q = t / L, min(1, (t + 26) / L)
            d.line((xa + (xb - xa) * p, ya + (yb - ya) * p, xa + (xb - xa) * q, ya + (yb - ya) * q), fill=RED, width=9)
            t += 44
        ux, uy = (xb - xa) / L, (yb - ya) / L           # arrow head just short of the target node
        rt = {'book': 112, 'face_down_twist': 62, 'start': 64}.get(N[b][2], 88)
        hx, hy = xb - ux * (rt + 40), yb - uy * (rt + 40)
        d.polygon([(hx + ux * 34, hy + uy * 34), (hx - uy * 22, hy + ux * 22), (hx + uy * 22, hy - ux * 22)], fill=RED)
    R = 88
    for key, (x, y, kind, cnt) in N.items():
        cx, cy = P(x, y)
        if kind == 'start':
            d.ellipse((cx - 64, cy - 64, cx + 64, cy + 64), fill=INK, outline=GOLD, width=10)   # one start for all 3 lines
            continue
        big = kind == 'book'
        r = 112 if big else (62 if kind == 'face_down_twist' else R)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill='#FFFFFF', outline=GOLD if big else INK, width=12 if big else 8)
        ic = BM.copy() if kind == 'bookmark' else None
        size = (90 if kind == 'face_down_twist' else {1: 118, 2: 92, 3: 78, 4: 66}[cnt]) if not big else 150
        if ic is not None:
            ic.thumbnail((size, size), Image.LANCZOS)
        else:
            ic = icon(kind, size)
        if three and cnt == 3:   # variant for Peter's choice: numeral 3 and one icon, as the book pages write counts
            ic = icon(kind, 86)
            text_c(d, (cx - 32, cy + 2), '3', font('Arimo_Bold.ttf', 116))
            paste_c(im, ic, cx + 28, cy)
            continue
        step = ic.width * 0.62
        for j in range(cnt):
            paste_c(im, ic, cx + (j - (cnt - 1) / 2) * step, cy + (j - (cnt - 1) / 2) * 8)
    if three:   # never uploaded: a picture for the choice only, the live design is left alone
        return im, {k: P(*v[:2]) for k, v in N.items() if v[3] == 3}
    upload('OH plotline board', im)
    ds = dataset('Overhaul: Plotline data', ['name'], [{'name': 'Plotline'}])
    L = [
        image('Board (lines and rewards)', 0, 0, W, H, "{{ images['OH plotline board'].url }}", fit='fill'),
        box('Title plate', 130, 110, 760, 210, INK, radius=40, border=GOLD, bw=8),
        text('Title', 170, 128, 680, 174, '{{row.name}}', styles='h100_Voyages', color=PAPER),
    ]
    did = design('Overhaul: Plotline track', 'HalfBoard', 1575, 3075, ds, L, turn=True)
    render(did, 'plotline')


if not only or 'shelf' in only:
    shelf()
if not only or 'plotline' in only:
    plotline()
if 'plotline3' in only:   # round 6 choice: "3 [reward]" in place of the reward three times; files only, no upload
    CH = Path('/Users/peterhayward/Ranch/mightier/overhaul-2026-12-04/choices/plotline-three')
    CH.mkdir(parents=True, exist_ok=True)
    var, nodes = plotline(three=True)
    live = Image.open(OUT / 'renders' / 'plotline' / '01-plotline.png').convert('RGBA')   # the live render, trimmed
    out = live.copy()
    for k, (cx, cy) in nodes.items():   # only the changed spaces are taken from the variant board
        box_ = (round(cx - 100), round(cy - 100), round(cx + 100), round(cy + 100))
        out.paste(var.crop(box_), (box_[0] - 37, box_[1] - 37))
    live.save(CH / 'plotline-current.png')
    out.save(CH / 'plotline-3-reward.png')
    cx, cy = nodes['t1']
    for nm, src in (('current', live), ('3-reward', out)):   # close crop: the first three-Inkling space and its neighbours
        src.crop((round(cx - 37 - 330), round(cy - 37 - 230), round(cx - 37 + 330), round(cy - 37 + 230))).save(CH / f'crop-{nm}.png')
    print(sorted(nodes), CH)
