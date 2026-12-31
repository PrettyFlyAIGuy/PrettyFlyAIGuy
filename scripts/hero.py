"""One animated SVG: holographic ASCII marble banner + tagline + live contribution graph, with a ripple
travelling left->right through the marble (including beneath the graph).
Stdlib only, so the hourly GitHub Action can run it.
Usage: python hero.py <username> <out.svg> [<still.svg>]   (LEVELS_FILE + TOTAL env for offline testing)"""
import datetime as dt, html, json, math, os, re, sys, urllib.request
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

USER, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
def data(name):
    for p in (os.path.join(HERE, name), os.path.join(HERE, '..', 'assets', name)):
        if os.path.exists(p): return json.load(open(p))
    raise FileNotFoundError(name)
M = data('marble.json'); FONTS = data('fonts.json')
tokscale = ElementTree.parse(Path(HERE).parent / 'assets' / 'tokscale.svg')
metrics = {node.get('id'): node.text for node in tokscale.iter() if node.get('id') in {'tokens', 'rank'}}

# ---------- contributions ----------
class P(HTMLParser):
    def __init__(s): super().__init__(); s.days = {}; s.in_h2 = False; s.h2 = ''
    def handle_starttag(s, tag, a):
        a = dict(a)
        if tag == 'td' and 'ContributionCalendar-day' in (a.get('class') or '') and a.get('data-date'):
            s.days[a['data-date']] = int(a.get('data-level') or 0)
        if tag == 'h2' and not s.h2: s.in_h2 = True
    def handle_endtag(s, tag):
        if tag == 'h2': s.in_h2 = False
    def handle_data(s, d):
        if s.in_h2: s.h2 += d
if os.environ.get('LEVELS_FILE'):
    first, lv = open(os.environ['LEVELS_FILE']).read().split()
    d0 = dt.date.fromisoformat(first)
    days = {(d0 + dt.timedelta(i)).isoformat(): int(c) for i, c in enumerate(lv)}
    total = os.environ.get('TOTAL', '')
else:
    req = urllib.request.Request(f'https://github.com/users/{USER}/contributions', headers={'User-Agent': 'Mozilla/5.0'})
    p = P(); p.feed(urllib.request.urlopen(req, timeout=30).read().decode())
    days = p.days; total = (re.search(r'([\d,]+)\s+contributions?', p.h2) or [None, ''])[1]
if not days: sys.exit('no contribution data found')
dates = sorted(days)
start = dt.date.fromisoformat(dates[0]); end = dt.date.fromisoformat(dates[-1])
start -= dt.timedelta((start.weekday() + 1) % 7)
weeks = ((end - start).days // 7) + 1

# ---------- layout (character grid, 10 x 19 px cells) ----------
COLS, CW, CH = 120, 10, 19
ROWS = len(M['v'])
W, H = COLS * CW, ROWS * CH
TR = 16                      # tagline row
G_BOX = 20 * CH + 6          # graph box top (title sits just above)
PITCH, CELL = 19, 15
L0, L1 = 7, COLS - 7
GLYPHS = " .,:;-~=+*x%#&8@"

# dim the marble behind the tagline band and the graph block (soft edges)
def dimk(r, c):
    def band(r0, r1, k):
        dr = max(r0 - r, 0, r - r1)
        dc = max(L0 - 2 - c, 0, c - (L1 + 1))
        t = max(0.0, 1 - dr / 1.6) * max(0.0, 1 - dc / 4)
        return 1 - (1 - k) * t
    return min(band(TR, TR + 1, 0.12), band(18.8, 30.6, 0.15), band(33, 35, 0.12))

def marble(r, c):
    return M['v'][r][c] * dimk(r, c)

PALETTE = dict(
    bg='#040507', panel='#090b11', title='#f3f5ff', tag='#ceddf6',
    rule='#59667e', stroke='#3f4b61', label='#c2cede', label2='#96a7c2', lv0s='#283244',
    lv=['#171c28', '#374a6b', '#536aaa', '#8c91eb', '#d6f6fb'],
)
GLYPH_OPACITY = (0.603, 0.686, 0.756, 0.808, 0.838, 0.852, 0.858, 0.859, 0.86, 0.86, 0.86, 0.86, 0.94, 1)
FOIL_STOPS = (
    ('0', '#505b70'), ('0.057', '#68798d'), ('0.1', '#7c8bb0'), ('0.143', '#9d9bea'),
    ('0.174', '#c6b1ff'), ('0.204', '#edaefa'), ('0.228', '#fff0fe'), ('0.247', '#fafcff'),
    ('0.264', '#d8f6ff'), ('0.293', '#78e0ff'), ('0.329', '#80f0dc'), ('0.366', '#87adc7'),
    ('0.414', '#59667f'), ('0.478', '#65728a'), ('0.527', '#8e8bac'), ('0.559', '#cf9cdb'),
    ('0.588', '#ffb9d8'), ('0.616', '#fed1b5'), ('0.643', '#ffe8be'), ('0.666', '#fff8e5'),
    ('0.683', '#fffdf5'), ('0.714', '#cdfaff'), ('0.743', '#84d9ff'), ('0.778', '#8aa9e4'),
    ('0.821', '#9196c0'), ('0.867', '#a58cc9'), ('0.921', '#767d9d'), ('1', '#505b70'),
)

def foil(id_, animated=False):
    stops = ''.join(f'<stop offset="{offset}" stop-color="{color}"/>' for offset, color in FOIL_STOPS)
    travel = '<animateTransform attributeName="gradientTransform" type="translate" values="0 0;536 236" dur="8s" repeatCount="indefinite"/>' if animated else ''
    return (f'<linearGradient id="{id_}" gradientUnits="userSpaceOnUse" x1="-108" y1="50" x2="428" y2="286" '
            f'spreadMethod="repeat" gradientTransform="translate(156 68.6865671642)">{stops}{travel}</linearGradient>')

def render(out, animated=True):
    P = PALETTE
    # ---------- svg ----------
    NCLS = len(GLYPH_OPACITY)
    PER = 8.0
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    css = [f"@font-face{{font-family:HM;src:url(data:font/{FONTS['reg']['fmt']};base64,{FONTS['reg']['b64']}) format('{FONTS['reg']['fmt']}')}}",
           f"@font-face{{font-family:HM;font-weight:bold;src:url(data:font/{FONTS['bold']['fmt']};base64,{FONTS['bold']['b64']}) format('{FONTS['bold']['fmt']}')}}",
           "text{font-family:HM,ui-monospace,Menlo,Consolas,monospace;font-size:16.6px}",
           ".b{font-weight:bold}",
           f".w{{animation:rip {PER}s linear infinite}}" if animated else "",
           # one wave packet per loop; it leaves on the right exactly as the next enters on the left
           "@keyframes rip{0%{transform:translate(0,0);animation-timing-function:ease-in-out}"
           "4%{transform:translate(1.4px,-3.2px);animation-timing-function:ease-in-out}"
           "8%{transform:translate(-1.4px,3.2px);animation-timing-function:ease-in-out}"
           "12%{transform:translate(.7px,-1.4px);animation-timing-function:ease-in-out}"
           "16%,100%{transform:translate(0,0)}}"]
    for i, opacity in enumerate(GLYPH_OPACITY):
        css.append(f'.c{i}{{fill:url(#foil);fill-opacity:{opacity:g}}}')
    if animated:
        still = ''.join(f'.c{i}{{fill:url(#foil-still)}}' for i in range(NCLS))
        css.append('@media(prefers-reduced-motion:reduce){.w{animation:none}' + still + '}')
    o.append('<style>' + ''.join(css) + '</style>')
    o.append('<defs><clipPath id="clip"><path d="M0 8a8 8 0 0 1 8-8H%d a8 8 0 0 1 8 8V%dH0z"/></clipPath>'
             '<filter id="g" x="-80%%" y="-80%%" width="260%%" height="260%%"><feGaussianBlur stdDeviation="2.4" result="b"/>'
             '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
             '<linearGradient id="bev" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/>'
             '<stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".25"/></linearGradient>'
             % (W - 8, H) + foil('foil', animated) + (foil('foil-still') if animated else '') + '</defs>')
    o.append('<g clip-path="url(#clip)">')
    o.append(f'<rect width="{W}" height="{H}" fill="{P["bg"]}"/>')

    # marble glyphs, grouped by column and 4-row band so each group can ride the wave
    BAND = 4
    for c in range(COLS):
        for b0 in range(0, ROWS, BAND):
            items = []
            for r in range(b0, min(ROWS, b0 + BAND)):
                v = marble(r, c)
                gi = min(15, int(v * 16))
                if gi == 0: continue
                cls = min(NCLS - 1, int(max(v, 0.2) * NCLS))
                items.append(f'<text x="{c*CW}" y="{r*CH+15}" class="c{cls}">{html.escape(GLYPHS[gi])}</text>')
            if not items: continue
            delay = -(PER * (1 - c / COLS)) + 0.35 * math.sin(b0 * 0.45)
            o.append(f'<g class="w" style="animation-delay:{delay:.3f}s">' + ''.join(items) + '</g>')

    # tagline
    def T(x, y, s, fill, bold=False, size=None, extra=''):
        st = f' style="font-size:{size}px"' if size else ''
        return f'<text x="{x}" y="{y}" fill="{fill}"{st}{" class=\"b\"" if bold else ""}{extra}>{html.escape(s)}</text>'
    title = 'PRETTY FLY FOR AN AI GUY.'
    tag = 'zero-to-one builder'
    title_size, tag_size = 27, 19
    # DejaVu Sans Mono uses a 0.602em advance.
    title_width = math.ceil(len(title) * title_size * .602)
    tag_width = math.ceil(len(tag) * tag_size * .602)
    baseline = TR * CH + 15
    o.append(f'<rect x="{L0*CW - 10}" y="{baseline - 28}" width="{title_width + 20}" height="37" rx="6" fill="{P["panel"]}" fill-opacity=".94"/>')
    o.append(f'<rect x="{L1*CW - tag_width - 10}" y="{baseline - 21}" width="{tag_width + 20}" height="29" rx="6" fill="{P["panel"]}" fill-opacity=".92"/>')
    o.append(T(L0*CW, baseline, title, P['title'], True, title_size))
    o.append(T(L1*CW - tag_width, baseline, tag, P['tag'], True, tag_size))
    o.append(T(L0*CW, (TR+1)*CH+15, '═' * (L1 - L0), P['rule']))

    # ---- contribution graph, laid out like GitHub's own (title, bordered box, months, days, Less/More) ----
    SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
    def S(x, y, s, fill, size, anchor='start', weight='400'):
        return (f'<text x="{x}" y="{y}" fill="{fill}" text-anchor="{anchor}" '
                f'style="font-family:{SANS};font-size:{size}px;font-weight:{weight}">{html.escape(s)}</text>')
    LV = P['lv']
    BX, BY = L0*CW, G_BOX
    BW, BH = (L1 - L0)*CW, 214
    _tw = int(len(f'{total} contributions in the last year') * 8.6) + 24
    o.append(f'<rect x="{BX - 10}" y="{BY - 34}" width="{_tw}" height="30" rx="6" fill="{P["panel"]}" fill-opacity=".92"/>')
    o.append(S(BX, BY - 13, f'{total} contributions in the last year', P['title'], 17, weight='600'))
    o.append(f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="6" fill="{P["panel"]}" fill-opacity=".9" stroke="{P["stroke"]}" stroke-width="1"/>')
    GX = BX + 46; GT = BY + 40
    last = -9
    for w in range(weeks):
        d = start + dt.timedelta(w * 7)
        firsts = [d + dt.timedelta(i) for i in range(7) if (d + dt.timedelta(i)).day == 1]
        if firsts and w - last >= 3 and w < weeks - 2:
            o.append(S(GX + w*PITCH, GT - 10, firsts[0].strftime('%b'), P['label'], 13)); last = w
    for i, nm in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')):
        o.append(S(BX + 14, GT + i*PITCH + 12, nm, P['label'], 13))
    def sq(x, y, lv, size=CELL):
        extra = f' stroke="{P["lv0s"]}" stroke-width=".8"' if lv == 0 else ''
        return f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="3" fill="{LV[lv]}"{extra}/>'
    d = start
    while d <= end:
        k = d.isoformat()
        if k in days:
            w = (d - start).days // 7; r = (d.weekday() + 1) % 7
            o.append(sq(GX + w*PITCH, GT + r*PITCH, days[k]))
        d += dt.timedelta(1)
    fy = GT + 7*PITCH + 22
    lx = BX + BW - 18 - 34 - 5*(CELL+4) - 40
    o.append(S(lx, fy + 11, 'Less', P['label2'], 13))
    for i in range(5): o.append(sq(lx + 36 + i*(CELL+4), fy, i))
    o.append(S(lx + 36 + 5*(CELL+4) + 4, fy + 11, 'More', P['label2'], 13))

    # The ASCII field and ripple run continuously behind the Tokscale footer.
    footer_y = 34 * CH
    usage = f"{metrics['tokens']} tokens | {metrics['rank']} global rank by tokens"
    o.append(T(L0 * CW, footer_y - 13, '═' * (L1 - L0), P['rule']))
    o.append(T(L0 * CW, footer_y + 14, 'TOKSCALE / AI CODING USAGE', P['title'], True, 19))
    o.append(T(L0 * CW, footer_y + 40, usage, P['tag'], False, 18))
    o.append('</g></svg>')
    Path(out).write_text('\n'.join(o), encoding='utf-8')
    print(out, W, H, weeks, 'weeks', total, os.path.getsize(out), 'bytes')

render(OUT)
if len(sys.argv) > 3: render(sys.argv[3], animated=False)
