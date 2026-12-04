"""Round 3 card backs, one per deck, in the round-2 back style (dark field, gold rails with side diamonds and corner
flourishes, one big icon in the middle): character (navy, character icon), twist (maroon, twist icon),
subplot (navy, subplot icon, landscape). Uploaded as 'OH back <kind>'; also saved to art/back-<kind>.png."""
import sys, shutil
sys.path.insert(0, '/Users/peterhayward/Ranch/mightier/overhaul-2026-12-04/scripts')
from oh_lib import *

NAVY = '#0F1B3D'
TWIST = '#6B1F3A'
YEL = '#E9B52E'


def back(kind, bg, w, h, ic, size):
    im = Image.new('RGBA', (w, h), bg)
    d = ImageDraw.Draw(im)
    m = 60                                                   # rails sit inside the trim (bleed 37.5 px)
    d.rounded_rectangle((m, m, w - m, h - m), 34, outline=YEL, width=8)
    d.rounded_rectangle((m + 22, m + 22, w - m - 22, h - m - 22), 24, outline=YEL, width=3)
    for cx, cy in ((m, h / 2), (w - m, h / 2), (w / 2, m), (w / 2, h - m)):      # side diamonds
        s = 26
        d.polygon([(cx, cy - s), (cx + s, cy), (cx, cy + s), (cx - s, cy)], fill=YEL, outline=bg)
    for cx, cy in ((m, m), (w - m, m), (m, h - m), (w - m, h - m)):                # corner flourishes
        d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=YEL)
        d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=bg)
    r = size // 2 + 46
    d.ellipse((w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r), fill=PAPER, outline=YEL, width=10)
    paste_c(im, icon(ic, size), w / 2, h / 2)
    p = OUT / 'art' / ('back-%s.png' % kind)
    if p.exists():
        (OUT / 'old').mkdir(exist_ok=True)
        shutil.copy2(p, OUT / 'old' / p.name)
    im.save(p)
    upload('OH back ' + kind, im)
    print(kind, p)


back('character', NAVY, 825, 1125, 'character', 420)
back('twist', TWIST, 825, 1125, 'twist', 400)
back('subplot', NAVY, 1125, 825, 'subplot', 400)
