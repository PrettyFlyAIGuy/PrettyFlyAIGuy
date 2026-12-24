"""The lower part of the profile banner: the same holographic ASCII marble, carried on below hero.svg, with one card per
half so that each card can be its own link. README.md puts the two halves right under the banner, without a gap.
Stdlib only. Usage: python cards.py   (writes assets/cards-left.svg, cards-right.svg and their -still versions)
Run it again after changing a card picture; the hourly banner job does not touch these files."""
import base64, html, json, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, '..', 'assets')
M = json.load(open(os.path.join(A, 'marble.json')))['v']; FONTS = json.load(open(os.path.join(A, 'fonts.json')))
src = open(os.path.join(HERE, 'hero.py'), encoding='utf-8').read()          # one look: the banner's own colors
ns = {}; exec(re.search(r'^PALETTE = .*?^\)\nGLYPH_OPACITY.*?^FOIL_STOPS = .*?^\)', src, re.S | re.M).group(0), ns)
PAL, OPA, STOPS = ns['PALETTE'], ns['GLYPH_OPACITY'], ns['FOIL_STOPS']
GLYPHS = " .,:;-~=+*x%#&8@"
COLS, CW, CH, TOP, ROWS, PER = 120, 10, 19, len(M), 19, 8.0
W, H, OY = COLS * CW // 2, ROWS * CH, TOP * CH
CARD_W, CARD_H, CARD_Y = 518, 272, 42

def marble(r, c):                      # rows below the banner mirror the ones above, so the marble runs on without a seam
    return M[TOP - 2 - (r - TOP) % (TOP - 1)][c]

def render(side, pic, alt, animated):
    ox, x0 = (0, 70) if side == 'left' else (W, 12)
    def foil(i, anim):
        t = '<animateTransform attributeName="gradientTransform" type="translate" values="0 0;536 236" dur="8s" repeatCount="indefinite"/>' if anim else ''
        return (f'<linearGradient id="{i}" gradientUnits="userSpaceOnUse" x1="{-108-ox}" y1="{50-OY}" x2="{428-ox}" y2="{286-OY}" spreadMethod="repeat" '
                f'gradientTransform="translate(156 68.6865671642)">' + ''.join(f'<stop offset="{a}" stop-color="{b}"/>' for a, b in STOPS) + t + '</linearGradient>')
    n = len(OPA); css = [f"@font-face{{font-family:HM;src:url(data:font/{FONTS['reg']['fmt']};base64,{FONTS['reg']['b64']}) format('{FONTS['reg']['fmt']}')}}",
        'text{font-family:HM,ui-monospace,Menlo,Consolas,monospace;font-size:16.6px}']
    if animated: css.append(re.search(r'"(@keyframes rip\{0%.*?)"', src).group(1) + ''.join(re.findall(r'^\s+"((?:4|8|12|16)%.*?)"', src, re.M)) + f'.w{{animation:rip {PER}s linear infinite}}')
    css += [f'.c{i}{{fill:url(#foil);fill-opacity:{o:g}}}' for i, o in enumerate(OPA)]
    if animated: css.append('@media(prefers-reduced-motion:reduce){.w{animation:none}' + ''.join(f'.c{i}{{fill:url(#foil-still)}}' for i in range(n)) + '}')
    edge = f'M0 0H{W}V{H}H8a8 8 0 0 1-8-8z' if side == 'left' else f'M0 0H{W}V{H-8}a8 8 0 0 1-8 8H0z'
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(alt)}">', '<style>' + ''.join(css) + '</style>',
         f'<defs><clipPath id="clip"><path d="{edge}"/></clipPath><clipPath id="card"><rect x="{x0}" y="{CARD_Y}" width="{CARD_W}" height="{CARD_H}" rx="8"/></clipPath>' + foil('foil', animated) + (foil('foil-still', False) if animated else '') + '</defs>',
         f'<g clip-path="url(#clip)"><rect width="{W}" height="{H}" fill="{PAL["bg"]}"/>']
    for c in range(ox // CW, (ox + W) // CW):
        x = c * CW - ox; bands = {}
        for r in range(TOP, TOP + ROWS):
            y = (r - TOP) * CH
            if 60 <= c * CW < COLS * CW - 60 and y + CH > CARD_Y - 2 and y < CARD_Y + CARD_H + 4: continue      # whole characters only: none behind or cut by a card
            v = marble(r, c); g = min(15, int(v * 16))
            if g: bands.setdefault(r // 4 * 4, []).append(f'<text x="{x}" y="{y+15}" class="c{min(n-1, int(max(v, .2)*n))}">{html.escape(GLYPHS[g])}</text>')
        for b, items in bands.items():
            st = f' class="w" style="animation-delay:{-(PER*(1-c/COLS))+.35*math.sin(b*.45):.3f}s"' if animated else ''
            o.append(f'<g{st}>' + ''.join(items) + '</g>')
    img = base64.b64encode(open(os.path.join(A, pic), 'rb').read()).decode()
    o.append(f'<image href="data:image/jpeg;base64,{img}" x="{x0}" y="{CARD_Y}" width="{CARD_W}" height="{CARD_H}" preserveAspectRatio="xMidYMid slice" clip-path="url(#card)"/>')
    o.append(f'<rect x="{x0}" y="{CARD_Y}" width="{CARD_W}" height="{CARD_H}" rx="8" fill="none" stroke="{PAL["stroke"]}" stroke-width="1.5"/></g></svg>')
    f = os.path.join(A, f'cards-{side}{"" if animated else "-still"}.svg'); open(f, 'w', encoding='utf-8').write('\n'.join(o)); print(os.path.basename(f), os.path.getsize(f) // 1024, 'KB')

for side, pic, alt in (('left', 'card-harnes.jpg', 'harNES, an 8-bit agent console for Claude Code and Codex'), ('right', 'card-mochisoft.jpg', 'mochisoft studio. Software that sticks.')):
    for anim in (True, False): render(side, pic, alt, anim)
