"""New inline icons for the 30 Nov 2026 Twists tab (GM). Same look as backstory/card icons.
Uploads each to the Chapters Print Shop game. Usage: twist_icons.py [--dry] (dry writes SVGs only)."""
import base64, json, sys, urllib.request
from pathlib import Path
OUT = Path('/Users/peterhayward/Ranch/mightier/icons-2026-11-30'); OUT.mkdir(exist_ok=True)
MEEPLE = 'M14 11a6 6 0 1 1 12 0v3l10 6-4 7-7-4 7 17H22l-2-10-2 10H8l7-17-7 4-4-7 10-6Z'
INK = '#243A47'
def meeple(tx, ty, s, fill='#1F7D70'):
    return f'<g transform="translate({tx} {ty}) scale({s})"><path d="{MEEPLE}" fill="{fill}" stroke="{INK}" stroke-width="{round(0.85/s,2)}" stroke-linejoin="round"/></g>'
def card(fill, inner=''):
    return f'<rect x="5.75" y="2.5" width="12.5" height="19" rx="2" fill="{fill}" stroke="{INK}" stroke-width="1.6"/>{inner}'
def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">{body}</svg>'
BUFF = ('M9.4 9C9.2 5.6 6.8 5.4 6.6 7.4L6.7 5.9C7.6 4.6 7 2.4 4.9 2.4C2.9 2.4 2.1 4.3 2.8 5.9L2.6 9.8C2.6 11.6 3.8 12.4 5.4 12.4'
        'L8.9 12.4L8.6 15.6L6.4 22H11.3L12 18.8L12.7 22H17.6L15.4 15.6L15.1 12.4L18.6 12.4C20.2 12.4 21.4 11.6 21.4 9.8L21.2 5.9'
        'C21.9 4.3 21.1 2.4 19.1 2.4C17 2.4 16.4 4.6 17.3 5.9L17.4 7.4C17.2 5.4 14.8 5.6 14.6 9Z')
STAR ='<path d="M12 7.2 L13.4 10.6 L16.8 12 L13.4 13.4 L12 16.8 L10.6 13.4 L7.2 12 L10.6 10.6 Z" fill="#FFFFFF"/>'
S_TEXT = '<text x="12" y="16.6" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-weight="bold" font-size="12" fill="#FFFFFF">S</text>'
ICONS = {
    # one of your inklings anywhere
    'inkling': svg(meeple(2, 0.75, 0.5)),
    # one of your inklings on a page space (Peter: <page/>)
    'page': svg('<rect x="2" y="2" width="20" height="20" rx="3" fill="#FFFFFF" stroke="#243A47" stroke-width="1.6"/>' + meeple(4.6, 3.4, 0.37)),
    # buff meeple (Peter 30 Nov: a meeple with biceps): gold inkling flexing both arms
    'buff': svg(f'<path d="{BUFF}" fill="#E0A526" stroke="{INK}" stroke-width="0.85" stroke-linejoin="round"/>'
                f'<circle cx="12" cy="5.9" r="3" fill="#E0A526" stroke="{INK}" stroke-width="0.85"/>'),
    # twist card (Peter 30 Nov: a card with a capital T)
    'twist': svg(card('#79539A', '<path d="M8.4 6.6h7.2v2.3h-2.45v9.3h-2.3V8.9H8.4Z" fill="#FFFFFF"/>')),
    # face-down twist: the card back
    'face_down_twist': svg(card('#4A2F63', '<rect x="8" y="4.8" width="8" height="14.4" rx="1" fill="none" stroke="#C9B4DC" stroke-width="1"/><path d="M12 8.5 L14 12 L12 15.5 L10 12 Z" fill="#C9B4DC"/>')),
    # a subplot of any genre (subplot green, star = any)
    'anysubplot': svg(card('#207E71', STAR)),
    # subplot (Peter 30 Nov: a card with an S)
    'subplot': svg(card('#207E71', S_TEXT)),
    # complete a subplot: the subplot card with a gold tick badge
    'completesubplot': svg(card('#207E71', S_TEXT) +
                           '<circle cx="17.6" cy="17.6" r="5" fill="#E0A526" stroke="#243A47" stroke-width="1.2"/>'
                           '<path d="M15.3 17.7l1.6 1.6 3.1-3.3" fill="none" stroke="#243A47" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'),
}
for name, s in ICONS.items():
    (OUT / f'{name}.svg').write_text(s)
    if '--dry' in sys.argv: continue
    body = json.dumps({'name': name, 'data': 'data:image/svg+xml;base64,' + base64.b64encode(s.encode()).decode()}).encode()
    req = urllib.request.Request('http://127.0.0.1:42590/api/games/kx7etfzq7cqwd9b0zf8n35mdzh8j5x1n/images', body,
                                 {'Content-Type': 'application/json', 'X-PrintShop': '1'})
    print(name, urllib.request.urlopen(req, timeout=30).read()[:150])
# contact sheet for checking
sheet = ''.join(f'<g transform="translate({10+i*80} 10) scale(2.5)">{s[s.index(">")+1:-6]}</g><text x="{10+i*80}" y="90" font-size="11" font-family="Arial">{n}</text>' for i, (n, s) in enumerate(ICONS.items()))
(OUT / 'sheet.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{20+80*len(ICONS)}" height="100"><rect width="100%" height="100%" fill="#F3EFE6"/>{sheet}</svg>')
