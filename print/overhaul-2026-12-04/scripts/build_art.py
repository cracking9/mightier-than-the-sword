"""Upload Chatty's art batch as new 'OH ...' pictures, and build the Inkling / Inklord pieces in player colours."""
import colorsys, sys
sys.path.insert(0, '/Users/peterhayward/Ranch/mightier/overhaul-2026-12-04/scripts')
from oh_lib import *
from PIL import ImageColor, ImageChops

ART = OUT / 'art'


def trimmed(p, pad=0):
    im = Image.open(p).convert('RGBA')
    bb = im.getbbox()
    return im.crop(bb) if bb else im


def circle_crop(p):
    """Coin art has a white surround: keep the round coin only."""
    im = Image.open(p).convert('RGB')
    bg = Image.new('RGB', im.size, (255, 255, 255))
    bb = ImageChops.difference(im, bg).point(lambda v: 255 if v > 24 else 0).getbbox()
    im = im.crop(bb).convert('RGBA')
    s = max(im.size)
    sq = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
    m = Image.new('L', (s, s), 0)
    ImageDraw.Draw(m).ellipse((2, 2, s - 3, s - 3), fill=255)
    sq.putalpha(m)
    return sq


def tint(im, hexcol):
    """Colour only the white/grey body; the outline, eyes, crown and cape keep their own colours."""
    r, g, b = ImageColor.getrgb(hexcol)
    px = im.load()
    out = im.copy()
    op = out.load()
    for y in range(im.height):
        for x in range(im.width):
            pr, pg, pb, pa = px[x, y]
            if not pa:
                continue
            h, s, v = colorsys.rgb_to_hsv(pr / 255, pg / 255, pb / 255)
            if s < 0.16 and v > 0.45:
                op[x, y] = (int(r * v), int(g * v), int(b * v), pa)
    return out


upload('OH card back', Image.open(ART / 'card-back.png').convert('RGBA'))
upload('OH art twist Betray', Image.open(ART / 'twist-betray.png').convert('RGBA'))
upload('OH art subplot Stranger', Image.open(ART / 'subplot-stranger.png').convert('RGBA'))
upload('OH coin Jekyll', circle_crop(ART / 'coin-jekyll.png'))
upload('OH coin Hyde', circle_crop(ART / 'coin-hyde.png'))
upload('OH icon bookmark', trimmed(ART / 'icon-bookmark.png'))
upload('OH icon inklord', trimmed(ART / 'icon-inklord.png'))
upload('OH shelf wood', Image.open(ART / 'shelf-wood.png').convert('RGBA'))

rows = {'Inkling': [], 'Inklord': []}
for piece, src, size in (('Inkling', 'inkling-white.png', 300), ('Inklord', 'inklord-white.png', 375)):
    base = trimmed(ART / src)
    base.thumbnail((640, 640), Image.LANCZOS)
    for colour, hexcol in PLAYER.items():
        fig = tint(base, hexcol)
        fig.save(FR / f'figure_{piece}_{colour}.png')
        chit = Image.new('RGBA', (size, size), PAPER)
        d = ImageDraw.Draw(chit)
        d.ellipse((38, 38, size - 38, size - 38), fill=PAPER, outline=hexcol, width=14)
        f2 = fig.copy()
        f2.thumbnail((size - 120, size - 120), Image.LANCZOS)
        paste_c(chit, f2, size / 2, size / 2)
        name = f'OH {piece} {colour}'
        upload(name, chit)
        rows[piece].append({'name': f'{colour} {piece}', 'colour': colour, 'art': name})

for piece, comp, size in (('Inkling', 'MediumCircleChit', 300), ('Inklord', 'LargeCircleChit', 375)):
    ds = dataset(f'Overhaul: {piece}s data', ['name', 'colour', 'art'], rows[piece])
    L = [image('Piece', 0, 0, size, size, "{{ images[row.art].url }}", fit='fill')]
    did = design(f'Overhaul: {piece}s', comp, size, size, ds, L, ncols=5)
    render(did, [f'{piece.lower()}-{c.lower()}' for c in PLAYER])
