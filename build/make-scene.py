#!/usr/bin/env python3
"""
Generates the four parallax layers of the Spicy Cuts hero film.

The film is composed from these layers at 3200x1800 with a 2560x1440 camera
window that drifts at a different rate per layer, which is what gives the
footage real depth instead of a flat Ken Burns push.

Everything is deterministic: one seed, same art every build.
"""

import math
import random
import pathlib

W, H = 3200, 1800          # layer canvas
HORIZON = 1100             # eye level, in layer coordinates
SUN = (2100.0, 984.0)      # sun centre

OUT = pathlib.Path(__file__).resolve().parent / "out"
OUT.mkdir(parents=True, exist_ok=True)

INK = "#12301F"
FAR = "#2E5A4C"
MID = "#244C38"
WARM = "#F7D9A0"


# ---------------------------------------------------------------- geometry ---

def bez(p0, p1, p2, p3, t):
    m = 1.0 - t
    return (
        m * m * m * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t * t * t * p3[0],
        m * m * m * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t * t * t * p3[1],
    )


def poly(pts, close=True):
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return d + " Z" if close else d


def ribbon(p0, p1, p2, p3, width, taper=0.72, steps=18):
    """A tapered stroke along a cubic bezier, returned as a filled outline."""
    left, right = [], []
    for i in range(steps + 1):
        t = i / steps
        x, y = bez(p0, p1, p2, p3, t)
        x2, y2 = bez(p0, p1, p2, p3, min(1.0, t + 0.004))
        dx, dy = x2 - x, y2 - y
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n, dx / n
        w = width * (1.0 - t) ** taper * 0.5
        # keep the outline closed at a sharp tip
        if i == steps:
            w = max(w, width * 0.004)
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return poly(left + right[::-1])


# -------------------------------------------------------------- vegetation ---

def blade(x, y_base, height, width, lean, bend, wind=0.0):
    """One grass blade, rooted at (x, y_base) and curving upward."""
    p0 = (x, y_base)
    p3 = (x + lean + wind, y_base - height)
    p1 = (x + bend * 0.15 + wind * 0.1, y_base - height * 0.42)
    p2 = (x + bend * 0.65 + lean * 0.55, y_base - height * 0.84)
    return ribbon(p0, p1, p2, p3, width, taper=0.85)


def frond(cx, cy, angle, length, droop, width):
    """One palm frond: a leaf blade that falls away toward the tip."""
    ex = cx + math.cos(angle) * length
    ey = cy + math.sin(angle) * length + droop
    p0 = (cx, cy)
    p1 = (cx + math.cos(angle) * length * 0.34, cy + math.sin(angle) * length * 0.34)
    p2 = (cx + math.cos(angle) * length * 0.72, cy + math.sin(angle) * length * 0.66 + droop * 0.35)
    p3 = (ex, ey)
    return ribbon(p0, p1, p2, p3, width, taper=0.55, steps=14)


def palm(x, base_y, height, lean, rng, crown_spread=1.0):
    """A cabbage palm silhouette: slim leaning trunk, drooping crown."""
    out = []
    top = (x + lean, base_y - height)
    trunk = ribbon(
        (x, base_y),
        (x + lean * 0.28, base_y - height * 0.36),
        (x + lean * 0.72, base_y - height * 0.72),
        top,
        26 + height * 0.028,
        taper=0.42,
        steps=10,
    )
    out.append(f'<path d="{trunk}"/>')
    # ragged thatch collar under the crown
    out.append(
        f'<ellipse cx="{top[0]:.1f}" cy="{top[1] + 12:.1f}" '
        f'rx="{13 * crown_spread:.1f}" ry="{9 * crown_spread:.1f}"/>'
    )
    n = rng.randint(9, 12)
    for i in range(n):
        a = -math.pi * 0.96 + (i / (n - 1)) * math.pi * 0.92
        a += rng.uniform(-0.07, 0.07)
        length = height * rng.uniform(0.30, 0.42) * crown_spread
        droop = height * rng.uniform(0.10, 0.22)
        out.append(
            f'<path d="{frond(top[0], top[1], a, length, droop, height * 0.052)}"/>'
        )
    return out


# ------------------------------------------------------------------ layers ---

def sky_layer():
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0.18" y2="1">
    <stop offset="0"    stop-color="#2B4A55"/>
    <stop offset="0.22" stop-color="#4A7080"/>
    <stop offset="0.42" stop-color="#8AA5A0"/>
    <stop offset="0.56" stop-color="#C6BCA2"/>
    <stop offset="0.66" stop-color="#EBD0A6"/>
    <stop offset="0.76" stop-color="#FBE3BE"/>
    <stop offset="1"    stop-color="#FFF4DE"/>
  </linearGradient>
  <radialGradient id="core" cx="{SUN[0]}" cy="{SUN[1]}" r="150" gradientUnits="userSpaceOnUse">
    <stop offset="0"   stop-color="#FFFDF2" stop-opacity="1"/>
    <stop offset="0.45" stop-color="#FFEFCE" stop-opacity="0.92"/>
    <stop offset="1"   stop-color="#FFD79A" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="bloom" cx="{SUN[0]}" cy="{SUN[1]}" r="760" gradientUnits="userSpaceOnUse">
    <stop offset="0"    stop-color="#FFE2B0" stop-opacity="0.62"/>
    <stop offset="0.35" stop-color="#FBCE97" stop-opacity="0.30"/>
    <stop offset="0.7"  stop-color="#F3C08A" stop-opacity="0.10"/>
    <stop offset="1"    stop-color="#EBB884" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="haze" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0"   stop-color="#FFEFD2" stop-opacity="0"/>
    <stop offset="0.62" stop-color="#FFE7C6" stop-opacity="0.55"/>
    <stop offset="1"   stop-color="#FFDFB8" stop-opacity="0.85"/>
  </linearGradient>
  <linearGradient id="ray" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFF6E2" stop-opacity="0.16"/>
    <stop offset="1" stop-color="#FFF6E2" stop-opacity="0"/>
  </linearGradient>
  <filter id="soft" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="46"/>
  </filter>
  <filter id="soft2" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="18"/>
  </filter>
</defs>

<rect width="{W}" height="{H}" fill="url(#sky)"/>

<!-- light shafts fanning up out of the sun -->
<g opacity="0.85">
  {"".join(
      f'<rect x="{SUN[0] - 26:.0f}" y="-900" width="52" height="2000" fill="url(#ray)" '
      f'transform="rotate({a} {SUN[0]} {SUN[1]})" opacity="{o}"/>'
      for a, o in [(-34, 0.55), (-22, 0.8), (-11, 0.6), (4, 0.7), (17, 0.5), (29, 0.62)]
  )}
</g>

<!-- high stratus, lit from beneath -->
<g fill="#FFE9C8" filter="url(#soft)">
  <ellipse cx="820"  cy="430" rx="620" ry="34" opacity="0.30"/>
  <ellipse cx="1180" cy="352" rx="420" ry="22" opacity="0.22"/>
  <ellipse cx="2380" cy="500" rx="700" ry="40" opacity="0.26"/>
  <ellipse cx="2760" cy="286" rx="520" ry="26" opacity="0.16"/>
  <ellipse cx="1620" cy="196" rx="700" ry="30" opacity="0.12"/>
</g>

<!-- ground mist stacked just above the horizon -->
<g fill="#FFF1D8" filter="url(#soft)">
  <ellipse cx="1500" cy="1046" rx="1300" ry="52" opacity="0.30"/>
  <ellipse cx="2560" cy="1010" rx="900"  ry="40" opacity="0.24"/>
  <ellipse cx="600"  cy="1074" rx="820"  ry="34" opacity="0.20"/>
</g>

<rect x="0" y="900" width="{W}" height="220" fill="url(#haze)"/>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="760" fill="url(#bloom)"/>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="150" fill="url(#core)"/>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="61" fill="#FFFCF0" filter="url(#soft2)" opacity="0.96"/>
</svg>"""


def far_layer():
    rng = random.Random(7)
    parts = []
    # a continuous low tree line, so the horizon never looks empty
    hedge = [f"M0,{HORIZON + 4}"]
    x = -40
    while x < W + 60:
        bump = rng.uniform(26, 62)
        span = rng.uniform(90, 200)
        hedge.append(f"Q{x + span / 2:.0f},{HORIZON - bump:.0f} {x + span:.0f},{HORIZON + 4}")
        x += span
    hedge.append(f"L{W},{H} L0,{H} Z")

    parts.append(f'<path d="{" ".join(hedge)}" fill="#5C7E68" opacity="0.55"/>')

    # distant residential rooflines — this is a Cape Coral street, not a field
    for rx, rw, rh in [(430, 250, 54), (2680, 300, 62), (1560, 190, 40)]:
        parts.append(
            f'<path d="M{rx},{HORIZON - rh} L{rx + rw * 0.5:.0f},{HORIZON - rh - 26} '
            f'L{rx + rw},{HORIZON - rh} Z" fill="#54806B" opacity="0.38"/>'
            f'<rect x="{rx}" y="{HORIZON - rh}" width="{rw}" height="{rh}" fill="#54806B" opacity="0.38"/>'
        )

    # sabal palms along the street
    for px, ph, lean in [
        (150, 470, 34), (330, 560, -26), (640, 430, 18), (900, 520, -40),
        (1240, 400, 26), (1520, 610, 12), (1830, 470, -30), (2150, 540, 38),
        (2470, 420, -20), (2820, 580, 28), (3060, 470, -34),
    ]:
        parts.append(
            f'<g fill="{FAR}" opacity="0.80">'
            + "".join(palm(px, HORIZON + 6, ph, lean, rng))
            + "</g>"
        )

    # three birds, tiny
    for bx, by, s in [(1150, 700, 1.0), (1230, 660, 0.8), (1090, 742, 0.65)]:
        parts.append(
            f'<path d="M{bx - 18 * s:.0f},{by:.0f} q{9 * s:.0f},{-11 * s:.0f} {18 * s:.0f},0 '
            f'q{9 * s:.0f},{-11 * s:.0f} {18 * s:.0f},0" fill="none" stroke="#3C5B57" '
            f'stroke-width="{2.6 * s:.1f}" stroke-linecap="round" opacity="0.45"/>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">{"".join(parts)}</svg>'
    )


def mid_layer():
    rng = random.Random(21)
    parts = []

    parts.append(
        f"""<defs>
  <linearGradient id="lawn" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0"    stop-color="#3F7053"/>
    <stop offset="0.18" stop-color="#356349"/>
    <stop offset="0.55" stop-color="#275239"/>
    <stop offset="1"    stop-color="#1A3B28"/>
  </linearGradient>
  <linearGradient id="glint" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFEBC4" stop-opacity="0.42"/>
    <stop offset="1" stop-color="#FFEBC4" stop-opacity="0"/>
  </linearGradient>
  <clipPath id="plane"><rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}"/></clipPath>
</defs>"""
    )

    parts.append(f'<rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="url(#lawn)"/>')

    # mowing stripes, raked off a vanishing point to the right of centre
    vpx, vpy = 1960.0, HORIZON - 40
    stripes = []
    n = 46
    for i in range(n):
        a1 = math.radians(52 + i * 1.62)
        a2 = math.radians(52 + (i + 1) * 1.62)
        R = 5200
        p1 = (vpx + R * math.cos(a1), vpy + R * math.sin(a1))
        p2 = (vpx + R * math.cos(a2), vpy + R * math.sin(a2))
        light = i % 2 == 0
        fill = "#A8DE97" if light else "#0E2C1D"
        op = 0.075 if light else 0.11
        stripes.append(
            f'<path d="M{vpx},{vpy} L{p1[0]:.0f},{p1[1]:.0f} L{p2[0]:.0f},{p2[1]:.0f} Z" '
            f'fill="{fill}" opacity="{op}"/>'
        )
    parts.append(f'<g clip-path="url(#plane)">{"".join(stripes)}</g>')

    # warm sheen where the low sun reaches the grass
    parts.append(
        f'<g clip-path="url(#plane)">'
        f'<ellipse cx="{SUN[0]}" cy="{HORIZON + 130}" rx="1150" ry="220" fill="url(#glint)"/>'
        f'</g>'
    )

    # shrub bed sitting on the horizon
    bushes = []
    for bx, br, bh in [
        (240, 120, 96), (430, 96, 128), (700, 150, 84), (1010, 108, 104),
        (1330, 132, 92), (1720, 96, 74), (1980, 118, 96), (2320, 150, 110),
        (2620, 104, 86), (2900, 132, 100), (3120, 96, 78),
    ]:
        bushes.append(
            f'<g fill="{MID}" opacity="0.94">'
            f'<ellipse cx="{bx}" cy="{HORIZON - bh * 0.42:.0f}" rx="{br}" ry="{bh * 0.62:.0f}"/>'
            f'<ellipse cx="{bx - br * 0.5:.0f}" cy="{HORIZON - bh * 0.28:.0f}" rx="{br * 0.62:.0f}" ry="{bh * 0.44:.0f}"/>'
            f'<ellipse cx="{bx + br * 0.52:.0f}" cy="{HORIZON - bh * 0.26:.0f}" rx="{br * 0.58:.0f}" ry="{bh * 0.40:.0f}"/>'
            f'</g>'
        )
        # rim light on the sun side of each shrub
        bushes.append(
            f'<path d="M{bx - br * 0.55:.0f},{HORIZON - bh * 0.50:.0f} '
            f'q{br * 0.55:.0f},{-bh * 0.34:.0f} {br * 1.05:.0f},{-bh * 0.06:.0f}" fill="none" '
            f'stroke="{WARM}" stroke-width="3.2" stroke-linecap="round" opacity="0.20"/>'
        )
    parts.append("".join(bushes))

    # dew glints scattered on the near grass
    rng2 = random.Random(99)
    for _ in range(90):
        gx = rng2.uniform(0, W)
        gy = rng2.uniform(HORIZON + 60, H)
        r = rng2.uniform(1.4, 3.6) * (0.4 + (gy - HORIZON) / (H - HORIZON))
        parts.append(
            f'<circle cx="{gx:.0f}" cy="{gy:.0f}" r="{r:.1f}" fill="#FFF6DA" '
            f'opacity="{rng2.uniform(0.06, 0.24):.2f}"/>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">{"".join(parts)}</svg>'
    )


def near_layer():
    rng = random.Random(3)
    parts = [
        """<defs>
  <filter id="dof" x="-40%" y="-40%" width="180%" height="180%">
    <feGaussianBlur stdDeviation="14"/>
  </filter>
  <radialGradient id="bokeh" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="#FFF0CE" stop-opacity="0.30"/>
    <stop offset="0.7" stop-color="#FFE2B4" stop-opacity="0.12"/>
    <stop offset="1" stop-color="#FFD9A6" stop-opacity="0"/>
  </radialGradient>
</defs>"""
    ]

    # far cluster of blades, thrown out of focus
    soft = []
    for _ in range(22):
        x = rng.uniform(-60, W + 60)
        h = rng.uniform(260, 560)
        soft.append(
            f'<path d="{blade(x, H + 70, h, rng.uniform(9, 20), rng.uniform(-90, 90), rng.uniform(-80, 80))}"/>'
        )
    parts.append(f'<g fill="#1B4130" opacity="0.55" filter="url(#dof)">{"".join(soft)}</g>')

    # the sharp foreground fringe
    sharp = []
    rim = []
    for i in range(58):
        x = rng.uniform(-80, W + 80)
        h = rng.uniform(330, 730)
        w = rng.uniform(11, 25)
        lean = rng.uniform(-110, 110)
        bend = rng.uniform(-90, 90)
        d = blade(x, H + 60, h, w, lean, bend)
        sharp.append(f'<path d="{d}"/>')
        if rng.random() < 0.42:
            rim.append(f'<path d="{d}" fill="{WARM}" opacity="{rng.uniform(0.05, 0.13):.2f}"/>')
    parts.append(f'<g fill="{INK}" opacity="0.97">{"".join(sharp)}</g>')
    parts.append(f'<g>{"".join(rim)}</g>')

    # out-of-focus warm specks drifting in the very front of the lens
    for bx, by, br in [(210, 1700, 190), (560, 1760, 240), (2980, 1720, 210), (2620, 1780, 260)]:
        parts.append(f'<circle cx="{bx}" cy="{by}" r="{br}" fill="url(#bokeh)"/>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">{"".join(parts)}</svg>'
    )


if __name__ == "__main__":
    for name, fn in [("sky", sky_layer), ("far", far_layer), ("mid", mid_layer), ("near", near_layer)]:
        path = OUT / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path} ({path.stat().st_size // 1024} KB)")
