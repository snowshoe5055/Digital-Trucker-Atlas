# Run by hand: prints the placard SVGs pasted into rules.html (Placards card).
# Draws the DOT placards (49 CFR 172.519-172.560) as small inline SVGs for rules.html.
import math
RED, ORANGE, GREEN, YELLOW, BLUE, BLACK, WHITE = '#d71920', '#f58220', '#00a651', '#ffd200', '#0072bc', '#111', '#fff'
D = 'M50 2 L98 50 L50 98 L2 50 Z'
INNER = 'M50 6.5 L93.5 50 L50 93.5 L6.5 50 Z'

def flame(c, cx=50, top=13, scale=1.0):
    s = scale
    p = lambda x, y: '%.1f %.1f' % (cx + x * s, top + y * s)
    return ('<path fill="%s" d="M%s C%s %s %s C%s %s %s C%s %s %s L%s C%s %s %s C%s %s %s C%s %s %s Z"/>'
            '<rect fill="%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f"/>') % (
        c, p(0, 0), p(-6, 7), p(-10, 12), p(-8, 20), p(-12, 18), p(-13, 14), p(-12, 11),
        p(-17, 16), p(-17, 25), p(-11, 29), p(11, 29), p(17, 25), p(17, 16), p(12, 11),
        p(13, 14), p(12, 18), p(8, 20), p(10, 12), p(6, 7), p(0, 0),
        c, cx - 12 * s, top + 30 * s, 24 * s, 2.2 * s)

def skull(c):
    bones = ''.join('<rect fill="%s" x="34" y="30" width="32" height="4" rx="2" transform="rotate(%d 50 32)"/>' % (c, a) for a in (30, -30))
    ends = ''.join('<circle fill="%s" cx="%.1f" cy="%.1f" r="2.4"/>' % (c, 50 + dx * 15.5 * math.cos(math.radians(30)) + dx2, 32 + dy * 15.5 * math.sin(math.radians(30)) + dy2)
                   for dx, dy in ((1, 1), (-1, -1), (1, -1), (-1, 1)) for dx2, dy2 in ((0, 0),))
    return (bones + ends + '<circle fill="%s" cx="50" cy="24" r="8"/><rect fill="%s" x="45" y="27" width="10" height="7" rx="2"/>'
            '<circle fill="#fff" cx="47" cy="23" r="2.2"/><circle fill="#fff" cx="53" cy="23" r="2.2"/>'
            '<path fill="#fff" d="M50 26.5 l-1.2 2.4 h2.4z"/>') % (c, c)

def burst(c):
    rays = ''.join('<line stroke="%s" stroke-width="1.6" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (
        c, 50 + 7 * math.cos(a), 28 + 7 * math.sin(a), 50 + 15 * math.cos(a), 28 + 15 * math.sin(a))
        for a in [math.radians(d) for d in range(0, 360, 30)])
    bits = ''.join('<circle fill="%s" cx="%.1f" cy="%.1f" r="1.3"/>' % (c, 50 + 17.5 * math.cos(a), 28 + 17.5 * math.sin(a))
                   for a in [math.radians(d + 15) for d in range(0, 360, 60)])
    return '<circle fill="%s" cx="50" cy="28" r="5.5"/>' % c + rays + bits

def cylinder(c):
    return ('<g fill="%s" transform="rotate(-35 50 30)"><rect x="45.5" y="20" width="9" height="22" rx="4"/>'
            '<rect x="47.8" y="16.5" width="4.4" height="4.5"/><rect x="46" y="14.5" width="8" height="2.4"/></g>') % c

def flame_circle(c):
    return flame(c, top=10, scale=0.75) + '<circle fill="none" stroke="%s" stroke-width="2.6" cx="50" cy="38.5" r="5.5"/>' % c

def trefoil(c):
    out = '<circle fill="%s" cx="50" cy="27" r="2.6"/>' % c
    for a in (270, 30, 150):
        a1, a2 = math.radians(a - 30), math.radians(a + 30)
        r1, r2 = 4.2, 13
        pts = (50 + r1 * math.cos(a1), 27 + r1 * math.sin(a1), 50 + r2 * math.cos(a1), 27 + r2 * math.sin(a1),
               r2, r2, 50 + r2 * math.cos(a2), 27 + r2 * math.sin(a2), 50 + r1 * math.cos(a2), 27 + r1 * math.sin(a2), r1, r1,
               50 + r1 * math.cos(a1), 27 + r1 * math.sin(a1))
        out += '<path fill="%s" d="M%.2f %.2f L%.2f %.2f A%.1f %.1f 0 0 1 %.2f %.2f L%.2f %.2f A%.1f %.1f 0 0 0 %.2f %.2f Z"/>' % ((c,) + pts)
    return out

def corrosive():
    k = BLACK
    return ('<g fill="%s"><rect x="33" y="13" width="5" height="14" rx="1.5" transform="rotate(-50 35.5 20)"/>'
            '<rect x="62" y="13" width="5" height="14" rx="1.5" transform="rotate(50 64.5 20)"/>'
            '<path d="M41 26 q1.5 3 0 5 q-1.5-2 0-5z M59 26 q1.5 3 0 5 q-1.5-2 0-5z"/>'
            '<path d="M33 40 h13 l-2 -4 h-3 l-1.5 -3 l-1.5 3 h-5 z"/>'
            '<path d="M54 40 h13 v-3 h-13z M57 37 l2 -2 l2 2z"/></g>') % k

def text(t, y, c, size=7.6, w=None):
    tl = ' textLength="%d" lengthAdjust="spacingAndGlyphs"' % w if w else ''
    return '<text x="50" y="%.1f" fill="%s" font-size="%.1f" font-weight="800" text-anchor="middle" font-family="Arial, Helvetica, sans-serif"%s>%s</text>' % (y, c, size, tl, t)

def num(n, c, size=11):
    return text(n, 87 if size >= 10 else 86, c, size)

def placard(bg, inner, body, extra_bg=''):
    return ('<svg viewBox="0 0 100 100" role="img" aria-hidden="true"><path d="%s" fill="%s" stroke="#666" stroke-width=".6"/>%s'
            '<path d="%s" fill="none" stroke="%s" stroke-width="1.4"/>%s</svg>') % (D, bg, extra_bg, INNER, inner, body)

def half(top, bottom):
    # top colour over a bottom colour, split at the horizontal centre line
    return '<path d="M50 2 L98 50 L2 50 Z" fill="%s"/><path d="M2 50 L98 50 L50 98 Z" fill="%s"/>' % (top, bottom)

P = []
def add(code, label, svg): P.append((code, label, svg))

add('1.1', 'Explosives 1.1, 1.2, 1.3 (any amount)', placard(ORANGE, BLACK, burst(BLACK) + text('EXPLOSIVES', 57, BLACK, w=58) + text('1.1*', 70, BLACK, 9) + num('1', BLACK)))
add('1.4', 'Explosives 1.4', placard(ORANGE, BLACK, text('1.4', 38, BLACK, 22) + text('EXPLOSIVES', 60, BLACK, w=58) + num('1', BLACK)))
add('1.5', 'Blasting agents 1.5', placard(ORANGE, BLACK, text('1.5', 38, BLACK, 22) + text('BLASTING', 56, BLACK, w=46) + text('AGENTS', 65, BLACK, w=36) + num('1', BLACK)))
add('2.1', 'Flammable gas', placard(RED, WHITE, flame(WHITE) + text('FLAMMABLE', 56, WHITE, w=56) + text('GAS', 65, WHITE) + num('2', WHITE)))
add('2.2', 'Non-flammable gas', placard(GREEN, WHITE, cylinder(WHITE) + text('NON-FLAMMABLE', 56, WHITE, w=66) + text('GAS', 65, WHITE) + num('2', WHITE)))
add('O2', 'Oxygen', placard(YELLOW, BLACK, flame_circle(BLACK) + text('OXYGEN', 60, BLACK, w=48) + num('2', BLACK)))
add('2.3', 'Poison gas (any amount)', placard(WHITE, BLACK, skull(BLACK) + text('POISON', 56, BLACK, w=44) + text('GAS', 65, BLACK) + num('2', BLACK)))
add('3', 'Flammable liquid', placard(RED, WHITE, flame(WHITE) + text('FLAMMABLE', 60, WHITE, w=56) + num('3', WHITE)))
add('3C', 'Combustible liquid (bulk)', placard(RED, WHITE, flame(WHITE) + text('COMBUSTIBLE', 60, WHITE, w=62) + num('3', WHITE)))
stripes = ''.join('<rect x="%d" y="0" width="5" height="100" fill="%s"/>' % (x, RED) for x in range(5, 100, 10))
add('4.1', 'Flammable solid', placard(WHITE, BLACK, flame(BLACK) + '<rect x="24" y="51" width="52" height="16" fill="#fff"/>' + text('FLAMMABLE', 58, BLACK, w=48) + text('SOLID', 65.5, BLACK, 6.5) + num('4', BLACK),
       extra_bg='<clipPath id="dc41"><path d="%s"/></clipPath><g clip-path="url(#dc41)">%s</g>' % (D, stripes)))
add('4.2', 'Spontaneously combustible', placard(WHITE, BLACK, flame(BLACK) + text('SPONTANEOUSLY', 57, BLACK, 6.5, w=62) + text('COMBUSTIBLE', 65, BLACK, 6.5, w=54) + num('4', BLACK), extra_bg=half(WHITE, RED)))
add('4.3', 'Dangerous when wet (any amount)', placard(BLUE, WHITE, flame(WHITE) + text('DANGEROUS', 56, WHITE, w=56) + text('WHEN WET', 65, WHITE, w=46) + num('4', WHITE)))
add('5.1', 'Oxidizer', placard(YELLOW, BLACK, flame_circle(BLACK) + text('OXIDIZER', 60, BLACK, w=50) + num('5.1', BLACK, 8)))
add('5.2', 'Organic peroxide', placard(YELLOW, BLACK, flame(BLACK) + text('ORGANIC', 56, BLACK, w=44) + text('PEROXIDE', 65, BLACK, w=48) + num('5.2', BLACK, 8), extra_bg=half(RED, YELLOW)))
add('6.1', 'Poison / toxic', placard(WHITE, BLACK, skull(BLACK) + text('POISON', 60, BLACK, w=44) + num('6', BLACK)))
add('6.1i', 'Poison inhalation hazard (any amount)', placard(WHITE, BLACK, skull(BLACK) + text('INHALATION', 56, BLACK, w=58) + text('HAZARD', 65, BLACK, w=42) + num('6', BLACK)))
add('7', 'Radioactive Yellow III (any amount)', placard(WHITE, BLACK, trefoil(BLACK) + text('RADIOACTIVE', 59, BLACK, w=62) + num('7', BLACK),
       extra_bg='<path d="M50 2 L98 50 L2 50 Z" fill="%s"/>' % YELLOW))
add('8', 'Corrosive', placard(WHITE, WHITE, corrosive() + text('CORROSIVE', 61, WHITE, w=56) + num('8', WHITE), extra_bg=half(WHITE, BLACK)))
bars = ''.join('<rect x="%d" y="0" width="4" height="50" fill="%s"/>' % (x, BLACK) for x in range(22, 80, 8))
add('9', 'Class 9 miscellaneous', placard(WHITE, BLACK, num('9', BLACK, 13).replace('y="88.0"', 'y="86.0"'),
       extra_bg='<clipPath id="dc9"><path d="M50 6.5 L93.5 50 L6.5 50 Z"/></clipPath><g clip-path="url(#dc9)">%s</g>' % bars))
add('DG', 'Dangerous (mixed Table 2 loads)', placard(WHITE, BLACK, text('DANGEROUS', 54, BLACK, 9, w=62),
       extra_bg='<path d="M50 2 L76 28 L24 28 Z" fill="%s"/><path d="M24 72 L76 72 L50 98 Z" fill="%s"/>' % (RED, RED)))

html = '\n'.join('        <figure class="plac"><div class="dia">%s</div><figcaption>%s</figcaption></figure>' % (s, l) for c, l, s in P)
print(html)
