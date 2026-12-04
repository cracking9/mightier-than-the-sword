"""Overhaul round 3: every card and token with all real rows from the sheet pulls of 4 Dec 2026.
Genre markers, character cards (+back), character tokens, Epic power-up cards (two-sided), Trojan horse tokens (two-sided),
twists, subplots, bookmarks, order numbers, Jekyll/Hyde coin (two-sided), player reference card, Inklings, Inklords.
Run with component names as arguments to build only those; no arguments = all. Round 2 copy: ../old/round2/scripts."""
import sys
sys.path.insert(0, '/Users/peterhayward/Ranch/mightier/overhaul-2026-12-04/scripts')
from oh_lib import *

GCOL = "{{ '#245887' if row.genre == 'Voyages' else ('#4A7428' if row.genre == 'Epics' else '#4A3A55') }}"
GICON = "{{ images.voyages.url if row.genre == 'Voyages' else (images.epics.url if row.genre == 'Epics' else images.gothichorror.url) }}"
GSTYLE = "{{ 'h100_' ~ replace(row.genre, ' ', '_') }}"
EPIC = "{{ 'true' if row.genre == 'Epics' else 'false' }}"
TWIST = '#6B1F3A'
ART = "{{ images[row.art].url }}"
GENRE_KEY = {'Voyages Extraordinaire': 'Voyages', 'Voyages': 'Voyages', 'Epics': 'Epics', 'Gothic Horror': 'Gothic Horror'}
only = sys.argv[1:]
IMGS = {i['name'] for i in game()['images']}
NO_ART = []


def want(k):
    return not only or k in only


def dashed_ring(d, cx, cy, r, fill, width=6, n=20):
    for k in range(n):
        a0 = 360 / n * k
        d.arc((cx - r, cy - r, cx + r, cy + r), a0, a0 + 360 / n * 0.55, fill=fill, width=width)


def scene(kind, name, first_art=None):
    """The card's own Inkling scene if uploaded, else the round-2 art (first card only), else the plain kind icon."""
    nm = 'OH scene ' + name
    if nm in IMGS:
        return nm
    NO_ART.append(f'{kind}: {name}')
    return first_art if first_art and first_art in IMGS else kind


def char_art(name):
    nm = 'Character: ' + name
    if nm not in IMGS:
        NO_ART.append('character: ' + name)
        return 'character'
    return nm


# ---------------------------------------------------------------- genre marker (Small Square Tile, 2 in)
if want('genre'):
    order = ['Voyages', 'Epics', 'Gothic Horror']
    rows = sorted(({'name': r['name'], 'genre': GENRE_KEY[r['name']], 'text': r['effect'], '_qty': qty(r)}
                   for r in sheet('Genres')), key=lambda r: order.index(r['genre']))
    ds = dataset('Overhaul: Genre marker data', ['name', 'genre', 'text'], rows)
    L = [
        box('Genre colour', 0, 0, 675, 675, GCOL),
        box('Panel', 62, 62, 551, 551, PAPER, radius=44),
        box('Header', 62, 62, 551, 150, GCOL, radius=44, border=PAPER, bw=8),
        box('Icon badge', 76, 72, 130, 130, PAPER, radius=65),
        image('Genre icon', 92, 88, 98, 98, GICON, fit='contain'),
        text('Genre name', 218, 80, 376, 114, '{{row.name}}', styles=GSTYLE, color=PAPER, align='left'),
        text('Rule', 92, 228, 491, 364, '{{row.text}}', styles='h100', fontSize='76'),
    ]
    did = design('Overhaul: Genre marker', 'SmallSquareTile', 675, 675, ds, L)
    render(did, 'genre-markers')

# ---------------------------------------------------------------- characters (card + token share one dataset)
CCOLS = ['name', 'power', 'subplots', 'ability', 'text', 'genre', 'art']
CHARS = [{'name': r['name'], 'power': r['power'], 'subplots': '', 'ability': r['ability name'], 'text': r['text'],
          'genre': r['genre'], 'art': char_art(r['name']), '_qty': qty(r)}
         for r in sheet('Characters') if r.get('genre')]
FLIPS = [r for r in sheet('Characters') if not r.get('genre') and r['name'].endswith(' cards')]
HAS_SUB = "{{ 'true' if row.subplots else 'false' }}"
if want('character'):
    ds = dataset('Overhaul: Characters data', CCOLS, CHARS)
    L = [
        image('Art', 0, 0, 825, 1125, ART, pos='top-center'),
        box('Epic gold frame', 50, 50, 725, 1025, PAPER, fillType='none', radius=30, border=GOLD, bw=12, render=EPIC),
        box('Name ribbon', -60, 78, 700, 136, GCOL, radius=68, border=PAPER, bw=6),
        text('Name', 70, 90, 540, 112, '{{row.name}}', styles=GSTYLE, color=PAPER, align='left'),
        box('Genre badge', 640, 72, 148, 148, PAPER, radius=74, border=GCOL, bw=7),
        image('Genre icon', 664, 96, 100, 100, GICON, fit='contain'),
        box('Power plate', 62, 236, 196, 130, PAPER, radius=30, border=INK, bw=6),
        text('Power', 74, 244, 172, 114, '<power/> {{row.power}}', styles='h100', fontName='Arimo Bold', color=INK),
        box('Subplot plate', 62, 384, 196, 130, PAPER, radius=30, border=INK, bw=6, render=HAS_SUB),
        text('Subplot limit', 74, 392, 172, 114, '<subplot/> {{row.subplots}}', styles='h100', fontName='Arimo Bold',
             color=INK, render=HAS_SUB),
        box('Ability panel', 62, 690, 701, 373, PAPER, radius=30, border=GCOL, bw=7, fillOpacity=95),
        text('Ability name', 92, 702, 641, 84, '{{row.ability}}', styles=GSTYLE, color=GCOL),
        box('Rule line', 122, 790, 581, 5, GCOL),
        text('Ability text', 92, 804, 641, 244, '{{row.text}}', styles='h100', fontSize='68'),
    ]
    B = [image('Card back', 0, 0, 825, 1125, "{{ images['OH back character'].url }}", fit='cover')]
    did = design('Overhaul: Character card', 'PokerDeck', 825, 1125, ds, L, B)
    render(did, 'character-cards', back_name='character-card-back')

if want('token'):
    ds = dataset('Overhaul: Characters data', CCOLS, CHARS)
    L = [
        box('Genre ring', 0, 0, 450, 450, GCOL),
        box('Epic gold ring', 44, 44, 362, 362, GOLD, radius=181, render=EPIC),
        image('Art', 58, 58, 334, 334, ART, pos='top-center', radius=167),
        box('Power plate', 150, 268, 150, 130, PAPER, radius=34, border=INK, bw=7),
        text('Power', 158, 270, 134, 126, '{{row.power}}', styles='h100', fontName='Arimo Bold', color=INK),
        image('Power icon', 262, 250, 74, 74, "{{ images.power.url }}", fit='contain'),
    ]
    did = design('Overhaul: Character token', 'MiniCircleTile', 450, 450, ds, L)
    render(did, 'character-tokens')

# ---------------------------------------------------------------- Epic power-up card (Mini card): start side face, powered side back
if want('powerup'):
    who = {'Odysseus cards': 'Odysseus', 'Trojan Horse cards': 'Epeius', 'Achilles cards': 'Achilles'}
    rows = []
    for r in FLIPS:
        nm = who.get(r['name'], r['name'].replace(' cards', ''))
        rows.append({'name': nm, 'start': '<completesubplot/> → ' + r['text'], 'powered': r['text'],
                     'art': char_art(nm), '_qty': qty(r)})
    ds = dataset('Overhaul: Epic power-up data', ['name', 'start', 'powered', 'art'], rows)

    def side(bg, fg, col):
        return [
            box('Side colour', 0, 0, 600, 825, bg),
            box('Inner line', 56, 56, 488, 713, PAPER, fillType='none', radius=26, border=fg, bw=6),
            box('Portrait ring', 205, 84, 190, 190, GOLD, radius=95, border=fg, bw=6),
            image('Portrait', 215, 94, 170, 170, ART, pos='top-center', radius=85),
            text('Character', 90, 310, 420, 110, '{{row.name}}', styles='h100_Epics', color=fg),
            box('Text panel', 84, 452, 432, 290, PAPER, radius=24, border=fg, bw=5),
            text('Text', 104, 466, 392, 262, '{{row.%s}}' % col, styles='h100', fontSize='80'),
        ]
    did = design('Overhaul: Epic power-up card', 'MiniDeck', 600, 825, ds, side(INK, PAPER, 'start'),
                 side(GOLD, INK, 'powered'), back_type='unique')
    render(did, 'epic-power-ups')

# ---------------------------------------------------------------- Trojan horse tokens (Large Circle Chit, 1 in): horse face, hidden back
if want('trojan'):
    rows = [{'name': 'Marked horse', 'bg': '#C9A24B', 'text': '<inkling/><inkling/>', '_qty': 1},
            {'name': 'Empty horse', 'bg': '#EADCC6', 'text': '', '_qty': 2}]
    ds = dataset('Overhaul: Trojan horse data', ['name', 'bg', 'text'], rows)
    F = [box('Wood', 0, 0, 375, 375, '#8A5A2B'),
         box('Disc', 52, 52, 271, 271, PAPER, radius=136, border=INK, bw=7),
         text('Picture', 86, 96, 203, 183, '<TrojanHorse/>', styles='h100')]
    B = [box('Wood', 0, 0, 375, 375, '{{row.bg}}'),
         box('Disc', 52, 52, 271, 271, PAPER, radius=136, border=INK, bw=7),
         text('Picture', 86, 96, 203, 183, '{{row.text}}', styles='h100', render="{{ 'true' if row.text else 'false' }}")]
    did = design('Overhaul: Trojan horse tokens', 'LargeCircleChit', 375, 375, ds, F, B, back_type='unique')
    render(did, 'trojan-horses')

# ---------------------------------------------------------------- twist card (Poker)
if want('twist'):
    im = Image.new('RGBA', (825, 1125), PAPER)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 825, 232), fill=TWIST)
    d.rectangle((0, 232, 825, 244), fill=GOLD)
    d.ellipse((596, 62, 776, 242), fill=PAPER, outline=TWIST, width=8)      # order-number landing spot (a 1 in chit)
    dashed_ring(d, 686, 152, 72, TWIST, width=5)
    paste_c(im, icon('twist', 120), 122, 142)
    d.rounded_rectangle((58, 266, 767, 700), 26, outline=INK, width=7)
    d.rectangle((0, 1050, 825, 1125), fill=TWIST)
    upload('OH twist frame', im)
    rows = [{'name': r['name'], 'text': r['text'], '_qty': qty(r),
             'art': scene('twist', r['name'], 'OH art twist Betray' if r['name'] == 'Betray' else None)}
            for r in sheet('Twists')]
    ds = dataset('Overhaul: Twist data', ['name', 'text', 'art'], rows)
    L = [
        image('Frame', 0, 0, 825, 1125, "{{ images['OH twist frame'].url }}", fit='fill'),
        image('Art', 65, 273, 695, 420, ART, fit='contain', radius=20),
        text('Name', 196, 86, 390, 116, '{{ row.name | upper }}', styles='h100', fontName='Arimo Bold', color=PAPER, align='left'),
        text('Ability', 76, 722, 673, 306, '{{row.text}}', styles='h100', fontSize='84'),
    ]
    B = [image('Card back', 0, 0, 825, 1125, "{{ images['OH back twist'].url }}", fit='cover')]
    did = design('Overhaul: Twist card', 'PokerDeck', 825, 1125, ds, L, B)
    render(did, 'twists', back_name='twist-card-back')

# ---------------------------------------------------------------- subplot card (Poker, landscape)
if want('subplot'):
    W, H = 1125, 825
    im = Image.new('RGBA', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 212), fill=INK)
    d.rectangle((0, 212, W, 224), fill=GOLD)
    paste_c(im, icon('subplot', 116), 124, 132)
    d.rounded_rectangle((58, 250, 566, 760), 26, outline=INK, width=7)
    upload('OH subplot frame', im)
    rows = [{'name': r['name'], 'text': r['text'], '_qty': qty(r),
             'art': scene('subplot', r['name'], 'OH art subplot Stranger' if r['name'] == 'A Stranger Comes to Town' else None)}
            for r in sheet('Subplots')]
    ds = dataset('Overhaul: Subplot data', ['name', 'text', 'art'], rows)
    L = [
        image('Frame', 0, 0, W, H, "{{ images['OH subplot frame'].url }}", fit='fill'),
        image('Art', 65, 257, 494, 496, ART, fit='contain'),
        text('Name', 204, 76, 846, 116, '{{row.name}}', styles='h100', fontName='Arimo Bold', color=PAPER, align='left'),
        text('Goal', 596, 262, 470, 486, '{{row.text}}', styles='h100', fontSize='84'),
    ]
    B = [image('Card back', 0, 0, W, H, "{{ images['OH back subplot'].url }}", fit='cover')]
    did = design('Overhaul: Subplot card', 'PokerDeck', 825, 1125, ds, L, B, turn=True)
    render(did, 'subplots', back_name='subplot-card-back')

# ---------------------------------------------------------------- bookmark (Domino card, 1.75 x 3.5 in)
if want('bookmark'):
    W, H = 600, 1125
    im = Image.new('RGBA', (W, H), INK)
    d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (W, 0), (W, H), (W / 2, 968), (0, H)], fill=(0, 0, 0, 0))   # ribbon left clear: its colour is a layer
    for x in (58, W - 58):       # stitched edges
        y = 60
        while y < (H - 120):
            d.line((x, y, x, y + 22), fill=GOLD, width=5)
            y += 40
    d.ellipse((268, 66, 332, 130), fill=INK, outline=GOLD, width=6)   # tassel hole
    d.line((300, 0, 300, 70), fill=GOLD, width=8)
    upload('OH bookmark ribbon', im)
    bgen = {r['name']: r['genre'] for r in sheet('Books')}
    rows = []
    for r in sheet('Bookmarks'):
        book = '' if r['Book'] == 'Default' else r['Book']
        col = GENRE[bgen[book]][0] if book else RED     # per-book bookmarks in their book's genre colour; defaults stay red
        rows.append({'name': r['name'], 'book': book, 'text': r['text'], 'colour': col, '_qty': qty(r)})
    ds = dataset('Overhaul: Bookmark data', ['name', 'book', 'text', 'colour'], rows)
    RIB = [box('Ribbon colour', 0, 0, W, H, '{{row.colour}}'),
           image('Ribbon', 0, 0, W, H, "{{ images['OH bookmark ribbon'].url }}", fit='fill')]
    L = RIB + [
        text('Name', 86, 150, 428, 170, '{{row.name}}', styles='h100', fontName='Arimo Bold', color=PAPER),
        box('Panel', 82, 336, 436, 500, PAPER, radius=24, border=GOLD, bw=6),
        text('Ability', 102, 352, 396, 468, '{{row.text}}', styles='h100', fontSize='80'),
    ]
    B = RIB + [   # the book's name on the back only (defaults: plain ribbon)
        text('Book', 100, 300, 400, 520, '{{row.book}}', styles='h100', fontName='Arimo Bold', color=PAPER, fontSize='76',
             render="{{ 'true' if row.book else 'false' }}"),
    ]
    did = design('Overhaul: Bookmark', 'DominoDeck', 600, 1125, ds, L, B, back_type='unique')
    render(did, 'bookmarks')

# ---------------------------------------------------------------- order numbers 1-6 (Large Circle Chit, 1 in)
if want('order'):
    ds = dataset('Overhaul: Order numbers data', ['name'], [{'name': str(i)} for i in range(1, 7)])
    L = [
        box('Twist colour', 0, 0, 375, 375, TWIST),
        box('Disc', 50, 50, 275, 275, PAPER, radius=138, border=GOLD, bw=8),
        text('Number', 88, 66, 199, 200, '{{row.name}}', styles='h100', fontName='Arimo Bold', color=TWIST),
        box('Underline (tells 6 from 9)', 138, 272, 99, 12, TWIST, radius=6),
    ]
    did = design('Overhaul: Order numbers', 'LargeCircleChit', 375, 375, ds, L)
    render(did, 'order-numbers')

# ---------------------------------------------------------------- Jekyll / Hyde coin (Mini Circle Tile, 1.25 in): heads face, tails back
if want('coin'):
    ds = dataset('Overhaul: Coin data', ['name', 'heads', 'tails'],
                 [{'name': 'Jekyll and Hyde coin', 'heads': 'OH coin Jekyll', 'tails': 'OH coin Hyde'}])
    F = [box('Rim', 0, 0, 450, 450, '#D8C690'), image('Face', 50, 50, 350, 350, "{{ images[row.heads].url }}", radius=175)]
    B = [box('Rim', 0, 0, 450, 450, '#4A3A55'), image('Face', 50, 50, 350, 350, "{{ images[row.tails].url }}", radius=175)]
    did = design('Overhaul: Jekyll and Hyde coin', 'MiniCircleTile', 450, 450, ds, F, B, back_type='unique')
    render(did, 'coin')

# ---------------------------------------------------------------- player reference card (Poker): turn side face, icons side back
if want('reference'):
    turn = ('<b>1</b>  Move your <character/> to any <book/> or to the <bookshelf/>.\n'
            '<b>2</b>  Place 1 <inkling/> on a <page/> there. Gain what the <page/> shows.\n'
            '<b>3</b>  Every <page/> full? <conflict/>\n\n'
            '<b><conflict/></b>  Pages resolve left to right. Most <power/> wins: 1 per <inkling/>, plus <character/> and <twist/>.\n'
            'Winner takes the bookmark. No bookmark? Take the <book/>.')
    icons = ('<inkling/> Inkling    <inklord/> Inklord\n<pageinkling/> Inkling on a page\n<backstoryinkling/> Inkling in backstory\n'
             '<backstory/> Gain backstory    <power/> Power\n<twist/> Twist    <playtwist/> Play a twist\n'
             '<subplot/> Subplot    <completesubplot/> Complete one\n<conflict/> Conflict    <movestobook/> Moves to a book\n'
             '<advanceonplotline/> Advance on the Plotline\n<flipcoin/> Flip the coin    <nonmatching/> Not matching')
    ds = dataset('Overhaul: Reference card data', ['name', 'back', 'text', 'icons'],
                 [{'name': 'YOUR TURN', 'back': 'ICONS', 'text': turn, 'icons': icons, '_qty': 5}])

    def side(title, col):
        return [
            box('Paper', 0, 0, 825, 1125, PAPER),
            box('Band', 0, 0, 825, 214, INK),
            box('Gold line', 0, 214, 825, 12, GOLD),
            text('Title', 80, 84, 665, 110, '{{row.%s}}' % title, styles='h100', fontName='Arimo Bold', color=PAPER),
            text('Body', 80, 250, 665, 790, '{{row.%s}}' % col, styles='h100', align='left', valign='top', fontSize='60'),
        ]
    did = design('Overhaul: Player reference card', 'PokerDeck', 825, 1125, ds, side('name', 'text'), side('back', 'icons'),
                 back_type='unique')
    render(did, 'reference-card')

# ---------------------------------------------------------------- Inklings / Inklords: built by build_art.py; re-render only
if want('pieces'):
    for nm, folder in (('Overhaul: Inklings', 'inklings'), ('Overhaul: Inklords', 'inklords')):
        d0 = next(d for d in game()['designs'] if d['name'] == nm)
        d = api('GET', f'/api/games/{G}/designs/{d0["id"]}')
        d = d.get('design', d)
        cols, rws = grid_for(d['datasetId'])
        d['cs3'] = {'preferences': {'exportPreferences': {'ttsXItems': cols, 'ttsYItems': rws, 'ttsMaxImageSize': 8192}}}
        api('PUT', f'/api/games/{G}/designs/{d0["id"]}', d)
        render(d0['id'], folder)

# ---------------------------------------------------------------- Plotline marker (0.5 in disc, one per player colour, no words)
# Fits one Plotline space (a 0.59 in circle on the 10.25 in board). 225 px = 0.5 in trim + 1/8 in bleed each side.
if want('plotmarker'):
    rows = [{'name': c, 'colour': PLAYER[c], '_qty': 1} for c in ('Blue', 'Green', 'Purple', 'Red', 'Yellow')]
    ds = dataset('Overhaul: Plotline marker data', ['name', 'colour'], rows)
    L = [
        box('Player colour', 0, 0, 225, 225, '{{row.colour}}'),
        box('Edge ring', 47, 47, 131, 131, PAPER, fillType='none', radius=66, border=PAPER, bw=7),
        box('Inner dot', 92, 92, 41, 41, INK, radius=21, opacity=55),
    ]
    did = design('Overhaul: Plotline marker', 'SmallCircleChit', 225, 225, ds, L)
    render(did, 'plotline-markers')

if NO_ART:
    print('NO ART YET:', NO_ART)
