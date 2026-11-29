"""Build the profile card: the brxck.dev landing page as static SVGs in GitHub's own colors.

Ports the wings and sequoia grove from brxck.dev's index.html to Python and lays the menu
over them. Writes one SVG per GitHub theme. Usage: python3 tools/card.py assets
"""
import math, sys
from html import escape

COLS, ROWS = 96, 22
FS = 14                      # font size, px
CW, CH = FS * 0.6, FS * 1.15  # Courier cell size

def i32(v): v &= 0xFFFFFFFF; return v - (1 << 32) if v & 0x80000000 else v
def u32(v): return v & 0xFFFFFFFF
def imul(a, b): return i32((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF))

def hash_(x, y):
    h = i32(int(x * 374761393 + y * 668265263)) ^ 0x5bd1e995
    h = imul(h ^ (u32(h) >> 13), 1274126177)
    return u32(h ^ (u32(h) >> 16)) / 4294967296

def smooth(t): return t * t * (3 - 2 * t)

def vnoise(x, y):
    xi, yi = math.floor(x), math.floor(y)
    xf, yf = smooth(x - xi), smooth(y - yi)
    a, b, c, d = hash_(xi, yi), hash_(xi + 1, yi), hash_(xi, yi + 1), hash_(xi + 1, yi + 1)
    return a + (b - a) * xf + (c - a) * yf + (a - b - c + d) * xf * yf

def fbm(x, y):
    return (vnoise(x, y) * .5 + vnoise(x * 2.1, y * 2.1) * .3 + vnoise(x * 4.3, y * 4.3) * .2) * 2 - 1

GLYPHS = [' ', ".`'", ',._', '~-"', ':;=-', '^+*/\\', '§x%}{', '¤&$o%', '@&8B', '#WM0']
SHADES = ['', 'g0', 'g0', 'g0', 'g1', 'g1', 'g1', 'g2', 'g2', 'g2']

def make_trees():
    trees, seed = [], 7
    def rnd():
        nonlocal seed
        seed = i32(imul(seed ^ (u32(seed) >> 15), 2246822519) + 0x6d2b79f5)
        return u32(seed) / 4294967296
    tries = 0
    while len(trees) < 170 and tries < 9000:
        a, d = (rnd() - 0.5) * 3.2, 9 + rnd() ** 1.5 * 210
        x, y, r = math.sin(a) * d, math.cos(a) * d, 1.8 + rnd() * 2.8
        if all(math.hypot(t[0] - x, t[1] - y) > t[2] + r + 7 for t in trees):
            trees.append((x, y, r, rnd() * 6.28))
        tries += 1
    return trees

def terrain(cols, rows, yaw=0.0, pitch=0.12):
    trees = make_trees()
    out = [-1.0] * (cols * rows)
    fov = 1.1
    f = (cols * CW / 2) / math.tan(fov / 2) / CH
    eye, mid, canopy = 1.7, rows * 0.62, 48
    lx, ly = -0.75, -0.35
    tans, sec = [], []
    for r in range(rows):
        e = max(-1.4, min(1.45, pitch + math.atan((mid - r) / f)))
        tans.append(math.tan(e)); sec.append(1 / math.cos(e))
    for col in range(cols):
        ang = yaw + math.atan(((col + 0.5) / cols - 0.5) * 2 * math.tan(fov / 2))
        dx, dy = math.sin(ang), math.cos(ang)
        trunks = []
        for t in trees:
            b = t[0] * dx + t[1] * dy
            disc = b * b - t[0] ** 2 - t[1] ** 2 + t[2] ** 2
            if disc > 0 and b > 0: trunks.append((b - math.sqrt(disc), t))
        for r in range(rows):
            tn = tans[r]; best, val = math.inf, -1
            for d, t in trunks:
                z = eye + d * tn
                if d < best and 0 <= z < canopy + 6:
                    hx, hy = dx * d - t[0], dy * d - t[1]; nl = math.hypot(hx, hy)
                    lam = max(0, (hx * lx + hy * ly) / nl)
                    u = math.atan2(hy, hx) * t[2]
                    groove = 0.5 + 0.5 * math.sin(u * 2.2 + t[3] + math.sin(z * 0.35 + t[3]) * 0.8)
                    best = d; val = (0.12 + 0.6 * lam + 0.25 * groove) * (0.6 if z > canopy - 8 else 1)
            if tn > 0.05:
                s0 = (canopy - eye) / tn
                if s0 < best and s0 < 260:
                    px, py = dx * s0, dy * s0; d1 = d2 = math.inf
                    for t in trees:
                        q = math.hypot(t[0] - px, t[1] - py)
                        if q < d1: d2, d1 = d1, q
                        elif q < d2: d2 = q
                    gap = 1.2 + 2.6 * vnoise(px * 0.35, py * 0.35)
                    n = vnoise(px * 0.6 + 40, py * 0.6)
                    if d2 - d1 > gap and d1 < 40 and n > 0.1:
                        best = s0; val = 0.18 + 0.45 * n + 0.2 * min(1, (d2 - d1 - gap) / 6)
            elif tn < -0.005:
                d = eye / -tn
                if d < best and hash_(col * 3 + int(d * 4), r) < 0.5 * math.exp(-d / 60):
                    best = d; val = 0.12 + 0.2 * math.exp(-d / 40)
            if val >= 0: out[r * cols + col] = min(0.999, val * (0.2 + 0.8 * math.exp(-best * sec[r] / 90)))
    return out

def grid(cols, rows):
    content = 52
    side = max(0, min(34, (cols - content) / 2 * 0.8))
    bottom = min(10, max(5, rows * 0.16))
    terr = terrain(cols, rows)
    cells = []
    for y in range(rows):
        row = []
        for x in range(cols):
            ts = side * (0.55 + 0.9 * vnoise(y * 0.09, 3.7))
            tb = bottom * (0.5 + 1.0 * vnoise(x * 0.06, 9.1))
            dl = (ts - x) / ts; dr = (ts - (cols - 1 - x)) / ts
            db = (tb - (rows - 1 - y)) / tb
            v = max(dl, dr, db) + fbm(x * 0.18, y * 0.32) * 0.55
            if hash_(x, y) < 0.08: v -= 0.35
            v += (hash_(y, x) - 0.5) * 0.2
            v = max(0, min(0.999, v))
            i = int(v * len(GLYPHS))
            if i:
                k = SHADES[i]; r = hash_(x + 911, y + 37)
                if r < 0.12: k = 'g%d' % max(0, int(k[1]) - 1)
                elif r > 0.9: k = 'g%d' % min(3, int(k[1]) + 1)
                g = GLYPHS[i]
            else:
                tv = terr[y * cols + x]
                if tv <= 0.06: row.append((' ', '')); continue
                i = 1 + min(6, int(tv * 7)); g = GLYPHS[i]
                k = 't0' if i < 3 else 't1' if i < 5 else 't2'
            row.append((g[int(hash_(x * 7 + 1, y * 13 + 5) * len(g))], k))
        cells.append(row)
    return cells

def text_row(y, spans, x0=0):
    """spans: list of (text, cls). One <text> per row; textLength pins it to the grid."""
    n = sum(len(t) for t, _ in spans)
    body = ''.join(f'<tspan class="{c}">{escape(t, False)}</tspan>' if c else escape(t, False) for t, c in spans)
    return (f'<text x="{x0 * CW:.1f}" y="{(y + 0.8) * CH:.1f}" textLength="{n * CW:.1f}" '
            f'lengthAdjust="spacingAndGlyphs">{body}</text>')

def runs(row):
    out = []
    for c, k in row:
        if out and out[-1][1] == k: out[-1][0] += c
        else: out.append([c, k])
    return [tuple(r) for r in out]

FONT = 'ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace'
# GitHub's Primer colors: page background, muted text, default text, link, then the ASCII inks
THEMES = {
    'dark': dict(bg='#0d1117', muted='#9198a1', fg='#f0f6fc', link='#4493f8',
                 g=['#21262d', '#2f353d', '#3d444d', '#656c76'], t=['#151b23', '#1a2029', '#212830']),
    'light': dict(bg='#ffffff', muted='#59636e', fg='#1f2328', link='#0969da',
                  g=['#dfe3e8', '#c8ced5', '#a9b1ba', '#818b98'], t=['#f6f8fa', '#eff2f5', '#e6eaef']),
}

def svg(cells, c):
    W, H = COLS * CW, ROWS * CH
    menu = [
        [('           ', ''), ("hi, i'm brock.", 'w')],
        [],
        [('  occupation : building ', ''), ('owner.com', 'a')],
        [('    location : portland, ', ''), ('oregon', 'w')],
        [],
        [('      ', ''), ('github', 'w'), (' » code over ', ''), ('here', 'a')],
        [('    ', ''), ('linkedin', 'w'), (' » work over ', ''), ('here', 'a')],
    ]
    mw = max(sum(len(t) for t, _ in l) for l in menu)
    mx = (COLS - mw) // 2
    my = (ROWS - len(menu)) // 2 - 2
    css = (f'text{{font-family:{FONT};font-size:{FS}px;fill:{c["muted"]};white-space:pre}}'
           + ''.join(f'.g{i}{{fill:{v}}}' for i, v in enumerate(c['g']))
           + ''.join(f'.t{i}{{fill:{v}}}' for i, v in enumerate(c['t']))
           + f'.w{{fill:{c["fg"]};font-weight:600}}.a{{fill:{c["link"]}}}')
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.1f} {H:.1f}" role="img">',
           "<title>hi, i'm brock. building owner.com, from portland, oregon.</title>",
           f'<style>{css}</style>', '<g xml:space="preserve">']
    out += [text_row(y, runs(row)) for y, row in enumerate(cells)]
    out.append('</g>')
    out.append(f'<rect x="{(mx - 2) * CW:.1f}" y="{(my - 0.6) * CH:.1f}" width="{(mw + 4) * CW:.1f}" height="{(len(menu) + 1.2) * CH:.1f}" fill="{c["bg"]}"/>')
    out.append('<g xml:space="preserve">')
    out += [text_row(my + i, l, mx) for i, l in enumerate(menu) if l]
    out.append('</g></svg>')
    return '\n'.join(out) + '\n'

def main(outdir):
    cells = grid(COLS, ROWS)
    for name, c in THEMES.items():
        open(f'{outdir}/card-{name}.svg', 'w').write(svg(cells, c))

if __name__ == '__main__':
    main(sys.argv[1])
