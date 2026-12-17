"""
Generates the desert watercolor artwork for the Mesa theme.

Run from anywhere:  python3 themes/mesa/tools/make_art.py
Writes SVG files into themes/mesa/static/images/.

Every piece is built from the same flowing "strata" curves, so the
painted hero, the outlined footer, and the canyon panel all match.
Change SEED for a different composition, or the PALETTE for new colours.
"""
import math
import re
import os
import random

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static", "images")
SEED = 11

# Top-to-bottom strata colours: (fill, deeper shade for grain lines)
PALETTE = [
    ("#F3C9AC", "#C98A6A"),  # peach sky
    ("#E7A782", "#B8673F"),  # sandstone
    ("#CC7552", "#8F4128"),  # terracotta / adobe
    ("#FBF1E6", "#E2C2A8"),  # pale gap of paper
    ("#BFA9C8", "#7D6390"),  # dusk lavender
    ("#94789F", "#5C4569"),  # mauve
    ("#5F4A70", "#3A2B47"),  # deep plum
]
TURQ = "#2A9D99"
TURQ_LIGHT = "#86D2CA"


# ── helpers ────────────────────────────────────────────────────────────
def wave(seed, amp, n=3, base=1.0):
    """Sum of a few sines with random phases; returns f(u) for u in [0,1]."""
    r = random.Random(seed)
    parts = [(amp * r.uniform(0.4, 1.0) / (i + 1), base * (i + 1) * r.uniform(0.8, 1.6), r.uniform(0, 6.28))
             for i in range(n)]
    return lambda u: sum(a * math.sin(2 * math.pi * f * u + p) for a, f, p in parts)


def path(points, close=False):
    """Smooth Catmull-Rom curve through points, as an SVG path string."""
    pts = points
    d = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d.append(f"C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    if close:
        d.append("Z")
    return " ".join(d)


class Strata:
    """A ribbon of layered bands. boundary(f, u) gives y for fraction f in [-1,1] at u in [0,1]."""

    def __init__(self, W, H, thickness, taper, seed, fracs, swing=70):
        self.W, self.H, self.T, self.taper = W, H, thickness, taper
        self.center = wave(seed, swing, 3, 1.0)
        self.fracs = fracs
        self.wobbles = [wave(seed * 31 + k, 12, 3, 2.2) for k in range(len(fracs))]
        self.seed = seed

    def env(self, u):
        if self.taper <= 0:
            return 1.0
        return self.taper + (1 - self.taper) * math.sin(math.pi * min(max(u, 0), 1)) ** 0.85

    def y(self, f, u, extra=0.0):
        return self.H / 2 + self.center(u) + f * self.T * self.env(u) + extra

    def line(self, f, wob=None, step=16, shift=0.0):
        pts = []
        x = -40
        while x <= self.W + 40:
            u = x / self.W
            pts.append((x, self.y(f, u, (wob(u) if wob else 0) + shift)))
            x += step
        return pts


def band_paths(s, i, overlap=5):
    """Closed path for band i (between boundary i and i+1)."""
    top = s.line(s.fracs[i], s.wobbles[i], shift=-overlap if i else 0)
    bot = s.line(s.fracs[i + 1], s.wobbles[i + 1], shift=overlap)
    return path(top) + " L" + path(list(reversed(bot)))[1:] + " Z"


def grain_lines(s, i, count, rnd):
    """Fine contour strokes inside band i, following its flow."""
    out = []
    f0, f1 = s.fracs[i], s.fracs[i + 1]
    for k in range(count):
        t = (k + 1) / (count + 1) + rnd.uniform(-0.04, 0.04)
        f = f0 + (f1 - f0) * t
        w0, w1 = s.wobbles[i], s.wobbles[i + 1]
        extra = wave(rnd.randint(0, 10**6), 4, 2, 3.0)
        wob = lambda u, w0=w0, w1=w1, t=t, extra=extra: w0(u) * (1 - t) + w1(u) * t + extra(u)
        out.append((path(s.line(f, wob, step=24)), rnd.uniform(0.5, 1.3), rnd.uniform(0.22, 0.5)))
    return out


FILTERS = """
  <filter id="wc" x="-5%" y="-25%" width="110%" height="150%" color-interpolation-filters="sRGB">
    <feTurbulence type="fractalNoise" baseFrequency="0.006 0.022" numOctaves="3" seed="{seed}" result="warp"/>
    <feDisplacementMap in="SourceGraphic" in2="warp" scale="26" xChannelSelector="R" yChannelSelector="G" result="bled"/>
    <feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="2" seed="4" result="paper"/>
    <feColorMatrix in="paper" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0.55 0 0 0 0.55" result="paperAlpha"/>
    <feComposite in="bled" in2="paperAlpha" operator="in"/>
  </filter>
  <filter id="soft" x="-5%" y="-25%" width="110%" height="150%">
    <feTurbulence type="fractalNoise" baseFrequency="0.006 0.022" numOctaves="3" seed="{seed}" result="warp"/>
    <feDisplacementMap in="SourceGraphic" in2="warp" scale="26" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
"""


def painted(s, W, H, rnd, turq_from=-0.25, turq_to=0.55, view=None, wrap=("", "")):
    defs, fills, lines = [], [], []
    for i, (c, deep) in enumerate(PALETTE[: len(s.fracs) - 1]):
        defs.append(f'<linearGradient id="g{i}" x1="0" y1="0" x2="0.15" y2="1">'
                    f'<stop offset="0" stop-color="{c}" stop-opacity="0.78"/>'
                    f'<stop offset="1" stop-color="{c}" stop-opacity="0.98"/></linearGradient>')
        fills.append(f'<path d="{band_paths(s, i)}" fill="url(#g{i})"/>')
        for d, w, o in grain_lines(s, i, 7 if i != 3 else 3, rnd):
            lines.append(f'<path d="{d}" stroke="{deep}" stroke-width="{w:.2f}" stroke-opacity="{o:.2f}"/>')
    # thin turquoise thread weaving across the strata
    tw = wave(s.seed * 7, 10, 3, 1.7)
    tpts = []
    x = -40
    while x <= W + 40:
        u = x / W
        tpts.append((x, s.y(turq_from + (turq_to - turq_from) * u, u, tw(u))))
        x += 10
    tp = path(tpts)
    thread = (f'<path d="{tp}" stroke="{TURQ_LIGHT}" stroke-width="5" stroke-opacity="0.55"/>'
              f'<path d="{tp}" stroke="{TURQ}" stroke-width="1.6" stroke-opacity="0.9"/>')
    # soft pigment blooms, clipped to the painted ribbon
    clip = "".join(f'<path d="{band_paths(s, i, 0)}"/>' for i in range(len(s.fracs) - 1))
    blooms = []
    for _ in range(int(W / 55)):
        u = rnd.uniform(0, 1)
        f = rnd.uniform(-1, 1)
        i = min(range(len(s.fracs) - 1), key=lambda k: abs((s.fracs[k] + s.fracs[k + 1]) / 2 - f))
        col = PALETTE[i][1] if rnd.random() < 0.6 else PALETTE[min(i + 1, len(PALETTE) - 1)][0]
        blooms.append(f'<ellipse cx="{u * W:.0f}" cy="{s.y(f, u):.0f}" rx="{rnd.uniform(40, 140):.0f}" '
                      f'ry="{rnd.uniform(12, 40):.0f}" fill="{col}" fill-opacity="{rnd.uniform(0.10, 0.24):.2f}"/>')
    defs.append(f'<clipPath id="rib">{clip}</clipPath>'
                '<filter id="bloom" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="16"/></filter>')
    bloom_layer = f'<g clip-path="url(#rib)"><g filter="url(#bloom)" style="mix-blend-mode:multiply">{"".join(blooms)}</g></g>'
    vb = view or f"0 0 {W} {H}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" preserveAspectRatio="xMidYMid slice">
<defs>{FILTERS.format(seed=s.seed)}{''.join(defs)}</defs>
{wrap[0]}
<g filter="url(#wc)" style="mix-blend-mode:multiply">{''.join(fills)}</g>
<g filter="url(#soft)">{bloom_layer}</g>
<g filter="url(#soft)" fill="none" stroke-linecap="round">{''.join(lines)}{thread}</g>
{wrap[1]}
</svg>
"""


def watercolor(W, H, seed, k=1.0):
    """Clear, fluid watercolor: big translucent washes with crisp, wavy edges,
    and a winding river of deep plum and turquoise that swells and narrows.
    Flat, glassy layers (no paper grain) that deepen where they overlap.
    k scales everything vertically (k < 1 for the thin strip on inner pages)."""
    rnd = random.Random(seed)
    cy = H * 0.52
    center = wave(seed, H * 0.11, 3, 0.9)

    def edge(points_top, points_bot):
        return path(points_top) + " L" + path(list(reversed(points_bot)))[1:] + " Z"

    def bump(u, u0, u1, p=1.2, skew=0.5):
        if u <= u0 or u >= u1:
            return 0.0
        t = (u - u0) / (u1 - u0)
        t = t ** (math.log(0.5) / math.log(skew))   # move the peak left or right
        return math.sin(math.pi * t) ** p

    def mass(u0, u1, up, down, s2, step=12):
        """A wash spanning u0..u1, rising `up` px above the river and `down` below."""
        r2 = random.Random(s2)
        wt, wb = wave(s2, 0.3, 5, 5.0), wave(s2 + 1, 0.25, 5, 5.0)
        sk_t, sk_b = r2.uniform(0.3, 0.7), r2.uniform(0.3, 0.7)
        top, bot = [], []
        x = u0 * W
        while x <= u1 * W:
            u = x / W
            b = bump(u, u0, u1, 1.1, sk_t)
            bb = bump(u, u0, u1, 1.1, sk_b)
            top.append((x, cy + center(u) - up * b * (1 + wt(u))))
            bot.append((x, cy + center(u) + down * bb * (1 + wb(u))))
            x += step
        return edge(top, bot)

    # (start, end, rise, drop, colour, opacity)
    washes = [
        (0.08, 0.40, 60, 120, "#F3C9AC", 0.55),   # peach, left
        (0.20, 0.52, 70, 110, "#9AD8D0", 0.50),   # pale turquoise
        (0.30, 0.50, 40, 90, "#BFA9C8", 0.55),    # lavender
        (0.45, 0.95, 150, 45, "#F6DDB0", 0.6),   # pale ochre, the big mesa on the right
        (0.55, 0.91, 115, 85, "#F2B49A", 0.50),   # terracotta blush
        (0.62, 0.86, 85, 30, "#E7A782", 0.35),   # sandstone
        (0.70, 0.84, 60, 25, "#94789F", 0.35),    # mauve shadow
    ]
    shapes = []
    for i, (u0, u1, up, dn, col, op) in enumerate(washes):
        d = mass(u0, u1, up * 1.25 * k, dn * 1.4 * k, seed * 17 + i)
        # flat glassy wash, with a little more pigment dried along the edge
        shapes.append(f'<path d="{d}" fill="{col}" fill-opacity="{op}" '
                      f'stroke="{col}" stroke-width="2.2" stroke-opacity="1"/>')

    # the river: a ribbon that swells and narrows as it winds across
    def river(width, s2, colour, op, offset=0.0, u0=0.03, u1=0.94):
        ww = wave(s2, 1.0, 4, 4.0)
        top, bot = [], []
        x = u0 * W
        while x <= u1 * W:
            u = x / W
            w = k * width * (0.12 + 0.88 * min(1.0, abs(ww(u))) ** 1.4) * (0.3 + 0.7 * bump(u, u0 - 0.05, u1 + 0.02, 0.6))
            c = cy + center(u) + offset
            top.append((x, c - w / 2))
            bot.append((x, c + w / 2))
            x += 8
        return f'<path d="{edge(top, bot)}" fill="{colour}" fill-opacity="{op}"/>'

    rivers = [
        river(175, seed + 5, "#86D2CA", 0.45, 10),
        river(95, seed + 9, "#2A9D99", 0.45, -6),
        river(60, seed + 13, "#5F4A70", 0.68, 0),
        river(22, seed + 21, "#34283F", 0.4, 4),
    ]

    filters = f"""
  <filter id="flow" x="-5%" y="-30%" width="110%" height="160%" color-interpolation-filters="sRGB">
    <feTurbulence type="fractalNoise" baseFrequency="0.0035 0.008" numOctaves="2" seed="{seed}" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="{60 * max(k, 0.35):.0f}" xChannelSelector="R" yChannelSelector="G" result="d"/>
    <feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves="2" seed="{seed + 7}" result="r"/>
    <feDisplacementMap in="d" in2="r" scale="{10 * max(k, 0.5):.0f}" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="swirl" x="-5%" y="-40%" width="110%" height="180%" color-interpolation-filters="sRGB">
    <feTurbulence type="turbulence" baseFrequency="0.006 0.011" numOctaves="2" seed="{seed + 2}" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="{80 * max(k, 0.35):.0f}" xChannelSelector="R" yChannelSelector="B"/>
  </filter>"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">
<defs>{filters}</defs>
<g filter="url(#flow)" style="mix-blend-mode:multiply">{''.join(shapes)}</g>
<g filter="url(#swirl)" style="mix-blend-mode:multiply">{''.join(rivers)}</g>
</svg>
"""


def outline(s, W, H, rnd, color="#F4E6D6"):
    lines = []
    for i in range(len(s.fracs)):
        lines.append(f'<path d="{path(s.line(s.fracs[i], s.wobbles[i]))}" stroke-width="1.3" stroke-opacity="0.55"/>')
    for i in range(len(s.fracs) - 1):
        for d, w, o in grain_lines(s, i, 4, rnd):
            lines.append(f'<path d="{d}" stroke-width="0.8" stroke-opacity="{o * 0.6:.2f}"/>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">
<g fill="none" stroke="{color}" stroke-linecap="round">{''.join(lines)}</g>
</svg>
"""


def write(name, svg):
    with open(os.path.join(OUT, name), "w") as fh:
        fh.write(svg)
    print("wrote", name, f"{len(svg) // 1024} KB")


FRACS = [-1.0, -0.6, -0.28, -0.1, 0.06, 0.4, 0.72, 1.0]

# 1. Painted hero ribbon (home page) ------------------------------------
W, H = 1600, 560
hero = Strata(W, H, 175, 0.28, SEED, FRACS, swing=55)
write("mesa-hero.svg", painted(hero, W, H, random.Random(SEED)))

# 1b. Looser watercolor version of the hero (pick one in config params: hero_art)
write("mesa-hero-watercolor.svg", watercolor(W, H, SEED + 5))

# 3b. Matching watercolor strip for the top of inner pages
write("mesa-strip-watercolor.svg", watercolor(1600, 240, SEED + 8, k=0.32))

# 2. Outline version for the footer --------------------------------------
W2, H2 = 1600, 420
foot = Strata(W2, H2, 170, 0.35, SEED, FRACS)
write("mesa-footer-lines.svg", outline(foot, W2, H2, random.Random(SEED)))

# 3. Slim strip for the top of inner pages --------------------------------
W3, H3 = 1600, 220
strip = Strata(W3, H3, 150, 0, SEED + 3, FRACS, swing=30)
write("mesa-strip.svg", painted(strip, W3, H3, random.Random(SEED + 3), -0.5, 0.3))

# 4. Tall canyon panel (clinical page): strata run top-to-bottom ---------
W4, H4 = 1100, 700   # drawn sideways, then rotated
canyon = Strata(W4, H4, 420, 0, SEED + 5, [-1.0, -0.7, -0.42, -0.2, -0.05, 0.25, 0.55, 1.0], swing=60)
svg = painted(canyon, W4, H4, random.Random(SEED + 5), -0.8, 0.4,
              view=f"0 0 {H4} {W4}",
              wrap=(f'<g transform="translate({H4},0) rotate(90)">', "</g>"))
write("mesa-canyon.svg", svg)

# 5. Two card backgrounds for the Resources page --------------------------
for k, name in enumerate(["mesa-card-a.svg", "mesa-card-b.svg"]):
    Wc, Hc = 800, 300
    c = Strata(Wc, Hc, 190, 0, SEED + 20 + k, FRACS, swing=40)
    write(name, painted(c, Wc, Hc, random.Random(SEED + 20 + k), -0.9 + k, 0.2 + k * 0.3))

# 6. Six watercolor tiles for the Values page cards ------------------------
def value_tile(W, H, seed, scheme):
    """A small watercolor landscape: soft sky, a pale sun, layered translucent
    mesa washes with bled edges, and a turquoise river. `scheme` picks the mood."""
    rnd = random.Random(seed)
    sky_top, sky_bot, washes, river = scheme
    layers = []
    n = len(washes)
    for i, col in enumerate(washes):
        base = H * (0.38 + 0.55 * i / n) + rnd.uniform(-18, 18)
        f = wave(seed * 7 + i, H * 0.06, 3, 1.1)
        top = [(x, base + f(x / W) - (H * 0.07 if 0.2 < x / W < 0.7 and i % 2 == 0 else 0))
               for x in range(-40, W + 41, 20)]
        d = path(top) + f" L{W + 40},{H + 40} L-40,{H + 40} Z"
        layers.append(f'<path d="{d}" fill="{col}" fill-opacity="{0.55 + 0.08 * i:.2f}" filter="url(#bleed)"/>')
    # river: a wide curve from the bottom edge toward the horizon
    x0 = W * rnd.uniform(0.25, 0.75)
    pts = [(x0 + W * 0.25 * math.sin(t * 2.4 + seed), H + 30 - t * H * 0.5) for t in [i / 12 for i in range(13)]]
    rv = path(pts)
    sun = (W * rnd.uniform(0.25, 0.75), H * rnd.uniform(0.18, 0.3), W * rnd.uniform(0.09, 0.14))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{sky_top}"/><stop offset="1" stop-color="{sky_bot}"/>
  </linearGradient>
  <filter id="bleed" x="-10%" y="-10%" width="120%" height="130%" color-interpolation-filters="sRGB">
    <feTurbulence type="fractalNoise" baseFrequency="0.008 0.03" numOctaves="3" seed="{seed}" result="w"/>
    <feDisplacementMap in="SourceGraphic" in2="w" scale="38" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="halo" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="14"/></filter>
</defs>
<rect width="{W}" height="{H}" fill="url(#sky)"/>
<circle cx="{sun[0]:.0f}" cy="{sun[1]:.0f}" r="{sun[2] * 1.8:.0f}" fill="#FCF8F3" opacity="0.45" filter="url(#halo)"/>
<circle cx="{sun[0]:.0f}" cy="{sun[1]:.0f}" r="{sun[2]:.0f}" fill="#FCF8F3" opacity="0.8"/>
{chr(10).join(layers)}
<path d="{rv}" fill="none" stroke="{river}" stroke-width="{W * 0.07:.0f}" stroke-linecap="round" opacity="0.55" filter="url(#bleed)"/>
<path d="{rv}" fill="none" stroke="#FCF8F3" stroke-width="{W * 0.012:.0f}" stroke-linecap="round" opacity="0.5" filter="url(#bleed)"/>
</svg>"""


# Values tiles: crops of the flowy hero-style watercolor (a different seed and
# window for each card) over a soft paper wash, so they match the home page art.
VALUE_CROPS = [  # (seed offset, crop x, paper tint)
    (31, 300, "#FBF1E6"),
    (32, 560, "#F3ECF3"),
    (33, 820, "#FBF1E6"),
    (34, 420, "#EEF6F3"),
    (35, 700, "#FBF1E6"),
    (36, 980, "#F3ECF3"),
]
for k, (so, x0, paper) in enumerate(VALUE_CROPS):
    svg = watercolor(1600, 560, SEED + so, k=1.15)
    cw, ch = 250, 330
    y0 = 290 - ch / 2
    svg = svg.replace('viewBox="0 0 1600 560"', f'viewBox="{x0} {y0:.0f} {cw} {ch}"', 1)
    # soften the stair-step edges the displacement leaves at this zoom
    svg = re.sub(r'(yChannelSelector="[GB]"/>)(\s*</filter>)', r'\1<feGaussianBlur stdDeviation="0.9"/>\2', svg)
    svg = svg.replace("</defs>", f'</defs>\n<rect x="{x0}" y="{y0:.0f}" width="{cw}" height="{ch}" fill="{paper}"/>', 1)
    write(f"mesa-value-{k + 1}.svg", svg)
