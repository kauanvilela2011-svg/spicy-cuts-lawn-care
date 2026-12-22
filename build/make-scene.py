#!/usr/bin/env python3
"""
Draws the four parallax plates of the Spicy Cuts hero film.

Art direction: first light over a Cape Coral lawn, treated as a high-contrast
silhouette — a luminous sky, near-black palms and grass, one hot sun. Flat
shapes only, so the depth has to come from value, not from detail.

Canvas 3200x1800. The camera window is 2560x1440 taken from x=320, y=180, and
each plate drifts at its own amplitude to give the shot parallax.
"""

import math
import random
import pathlib

W, H = 3200, 1800
HORIZON = 1100
SUN = (2088.0, 988.0)

OUT = pathlib.Path(__file__).resolve().parent / "out"
OUT.mkdir(parents=True, exist_ok=True)

SIL = "#08180F"      # nearest silhouette
SIL_MID = "#0D2818"  # mid ground
SIL_FAR = "#2C4A42"  # distant, taking air


def bez(p0, p1, p2, p3, t):
    m = 1.0 - t
    return (
        m * m * m * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t * t * t * p3[0],
        m * m * m * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t * t * t * p3[1],
    )


def poly(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"


def ribbon(p0, p1, p2, p3, root, tip=0.0, curve=1.0, steps=16):
    left, right = [], []
    for i in range(steps + 1):
        t = i / steps
        x, y = bez(p0, p1, p2, p3, t)
        x2, y2 = bez(p0, p1, p2, p3, min(1.0, t + 0.004))
        dx, dy = x2 - x, y2 - y
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n, dx / n
        w = (root * (1.0 - t) ** curve + tip * t) * 0.5
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return poly(left + right[::-1])


# -------------------------------------------------------------- vegetation ---

def blade(x, base_y, height, width, lean, bend):
    p0 = (x, base_y)
    p3 = (x + lean, base_y - height)
    p1 = (x + bend * 0.16, base_y - height * 0.38)
    p2 = (x + bend * 0.58 + lean * 0.44, base_y - height * 0.80)
    return ribbon(p0, p1, p2, p3, width, tip=width * 0.05, curve=0.85)


def frond(cx, cy, angle, length, droop, width):
    """A single palm leaf: out and up from the crown, then falling away."""
    ex = cx + math.cos(angle) * length
    ey = cy + math.sin(angle) * length + droop
    p0 = (cx, cy)
    p1 = (cx + math.cos(angle) * length * 0.34, cy + math.sin(angle) * length * 0.34 - droop * 0.30)
    p2 = (cx + math.cos(angle) * length * 0.74, cy + math.sin(angle) * length * 0.58 + droop * 0.50)
    p3 = (ex, ey)
    # widest a third of the way out, tapering to a point
    return ribbon(p0, p1, p2, p3, width, tip=0.0, curve=0.55, steps=16)


def palm(x, base_y, height, lean, rng):
    """A sabal palm: slim tapering trunk, heavy crown of drooping leaves."""
    out = []
    top = (x + lean, base_y - height)
    trunk = ribbon(
        (x, base_y),
        (x + lean * 0.26, base_y - height * 0.34),
        (x + lean * 0.72, base_y - height * 0.70),
        top,
        14 + height * 0.026,
        tip=10 + height * 0.012,
        curve=0.25,
        steps=10,
    )
    out.append(f'<path d="{trunk}"/>')

    core = 16 + height * 0.016
    out.append(f'<ellipse cx="{top[0]:.0f}" cy="{top[1] + core * 0.4:.0f}" rx="{core:.0f}" ry="{core * 0.8:.0f}"/>')

    n = 19
    for i in range(n):
        # biased to the upper half; the outer ones droop hardest
        a = math.pi + (i / (n - 1)) * math.pi
        a += rng.uniform(-0.04, 0.04)
        rise = math.sin(a)                     # -..0..1
        length = height * (0.46 + 0.20 * max(0.0, -rise)) * rng.uniform(0.94, 1.06)
        droop = height * (0.16 + 0.20 * abs(math.cos(a))) * rng.uniform(0.9, 1.1)
        out.append(f'<path d="{frond(top[0], top[1], a, length, droop, height * 0.105)}"/>')
    return out


# ------------------------------------------------------------------ plates ---

def sky_layer():
    rays = "".join(
        f'<rect x="{SUN[0] - 34:.0f}" y="-1400" width="68" height="2800" '
        f'fill="url(#ray)" transform="rotate({a} {SUN[0]} {SUN[1]})" opacity="{o}"/>'
        for a, o in [(-42, 0.30), (-28, 0.46), (-15, 0.34), (-4, 0.40), (8, 0.28), (21, 0.34), (35, 0.22)]
    )
    dark_clouds = "".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" opacity="{o}"/>'
        for cx, cy, rx, ry, o in [
            (520, 300, 520, 26, 0.30), (1450, 214, 640, 20, 0.22),
            (2620, 350, 560, 24, 0.26), (2000, 128, 420, 14, 0.16),
            (960, 452, 380, 16, 0.14),
        ]
    )
    lit_clouds = "".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" opacity="{o}"/>'
        for cx, cy, rx, ry, o in [
            (1980, 700, 520, 18, 0.34), (2460, 800, 380, 14, 0.30),
            (1600, 830, 340, 12, 0.22), (2280, 610, 260, 10, 0.24),
        ]
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0.08" y2="1">
    <stop offset="0"    stop-color="#0B1B33"/>
    <stop offset="0.16" stop-color="#16304C"/>
    <stop offset="0.34" stop-color="#2E5568"/>
    <stop offset="0.50" stop-color="#617E7C"/>
    <stop offset="0.62" stop-color="#A2907A"/>
    <stop offset="0.71" stop-color="#D9A871"/>
    <stop offset="0.80" stop-color="#F6CB92"/>
    <stop offset="0.90" stop-color="#FFE9BE"/>
    <stop offset="1"    stop-color="#FFF6E2"/>
  </linearGradient>
  <radialGradient id="bloom" cx="{SUN[0]}" cy="{SUN[1]}" r="980" gradientUnits="userSpaceOnUse">
    <stop offset="0"    stop-color="#FFF3D2" stop-opacity="0.85"/>
    <stop offset="0.18" stop-color="#FFE3B0" stop-opacity="0.52"/>
    <stop offset="0.45" stop-color="#F9C98C" stop-opacity="0.22"/>
    <stop offset="0.75" stop-color="#EBBA80" stop-opacity="0.07"/>
    <stop offset="1"    stop-color="#E3B27C" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="core" cx="{SUN[0]}" cy="{SUN[1]}" r="150" gradientUnits="userSpaceOnUse">
    <stop offset="0"    stop-color="#FFFFFF"/>
    <stop offset="0.30" stop-color="#FFF8E4"/>
    <stop offset="1"    stop-color="#FFDFA8" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="ray" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0"   stop-color="#FFF7E4" stop-opacity="0.22"/>
    <stop offset="0.45" stop-color="#FFF3D8" stop-opacity="0.10"/>
    <stop offset="1"   stop-color="#FFEFD0" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="horizonGlow" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFEFCF" stop-opacity="0"/>
    <stop offset="0.7" stop-color="#FFE3B6" stop-opacity="0.35"/>
    <stop offset="1" stop-color="#FFDCA6" stop-opacity="0.80"/>
  </linearGradient>
  <filter id="soft" x="-30%" y="-60%" width="160%" height="220%">
    <feGaussianBlur stdDeviation="16"/>
  </filter>
</defs>

<rect width="{W}" height="{H}" fill="url(#sky)"/>
<g opacity="0.9">{rays}</g>
<g fill="#0A1524" filter="url(#soft)">{dark_clouds}</g>
<g fill="#FFEAC4" filter="url(#soft)">{lit_clouds}</g>
<rect x="0" y="820" width="{W}" height="300" fill="url(#horizonGlow)"/>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="980" fill="url(#bloom)"/>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="150" fill="url(#core)"/>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="66" fill="#FFFFFF"/>
</svg>"""


def far_layer():
    """The street's tree line, far enough back that the air has taken it."""
    rng = random.Random(11)
    parts = []
    hedge = [f"M-40,{HORIZON + 8}"]
    x = -60
    while x < W + 80:
        bump = rng.uniform(10, 46)
        span = rng.uniform(110, 260)
        hedge.append(f"Q{x + span / 2:.0f},{HORIZON - bump:.0f} {x + span:.0f},{HORIZON + 8}")
        x += span
    hedge.append(f"L{W},{H} L-40,{H} Z")
    parts.append(f'<path d="{" ".join(hedge)}" fill="{SIL_FAR}" opacity="0.55"/>')

    for px, ph, lean in [
        (300, 470, 26), (690, 400, -20), (1040, 520, 14), (1520, 430, -24),
        (1900, 560, 18), (2320, 440, -16), (2700, 500, 24), (3060, 410, -22),
    ]:
        parts.append(
            f'<g fill="{SIL_FAR}" opacity="0.62">{"".join(palm(px, HORIZON + 10, ph, lean, rng))}</g>'
        )

    for bx, by, s in [(1180, 690, 1.0), (1258, 654, 0.75), (1116, 730, 0.6)]:
        parts.append(
            f'<path d="M{bx - 20 * s:.0f},{by:.0f} q{10 * s:.0f},{-11 * s:.0f} {20 * s:.0f},0 '
            f'q{10 * s:.0f},{-11 * s:.0f} {20 * s:.0f},0" fill="none" stroke="#1B3A33" '
            f'stroke-width="{2.6 * s:.1f}" stroke-linecap="round" opacity="0.55"/>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">{"".join(parts)}</svg>'
    )


def mid_layer():
    rng = random.Random(5)
    parts = [
        f"""<defs>
  <linearGradient id="lawn" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0"    stop-color="#1D4630"/>
    <stop offset="0.10" stop-color="#143A26"/>
    <stop offset="0.45" stop-color="#0C2718"/>
    <stop offset="1"    stop-color="#05130B"/>
  </linearGradient>
  <radialGradient id="sheen" cx="{SUN[0]}" cy="{HORIZON + 30}" r="820" gradientUnits="userSpaceOnUse">
    <stop offset="0"    stop-color="#FFD79A" stop-opacity="0.30"/>
    <stop offset="0.45" stop-color="#F5C489" stop-opacity="0.10"/>
    <stop offset="1"    stop-color="#EBB87C" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="plane"><rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}"/></clipPath>
</defs>"""
    ]

    parts.append(f'<rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="url(#lawn)"/>')

    # four broad mow stripes — few and wide reads as a field, many thin reads as noise
    vpx, stripes = 2060.0, []
    for i in range(7):
        a1 = math.radians(58 + i * 9.2)
        a2 = math.radians(58 + (i + 1) * 9.2)
        R = 6000
        p1 = (vpx + R * math.cos(a1), HORIZON + R * math.sin(a1))
        p2 = (vpx + R * math.cos(a2), HORIZON + R * math.sin(a2))
        if i % 2:
            stripes.append(
                f'<path d="M{vpx},{HORIZON} L{p1[0]:.0f},{p1[1]:.0f} L{p2[0]:.0f},{p2[1]:.0f} Z" '
                f'fill="#8FD08A" opacity="0.075"/>'
            )
    parts.append(f'<g clip-path="url(#plane)">{"".join(stripes)}</g>')
    parts.append(
        f'<g clip-path="url(#plane)">'
        f'<rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="url(#sheen)"/></g>'
    )

    # framing palms, rooted on the line
    for px, ph, lean in [(372, 780, -30), (2986, 840, 36)]:
        parts.append(
            f'<g fill="{SIL_MID}">{"".join(palm(px, HORIZON + 4, ph, lean, rng))}</g>'
        )

    # a low, irregular hedge along the property line
    hedge = [f"M-40,{HORIZON + 6}"]
    x = -60
    while x < W + 80:
        bump = rng.uniform(28, 96)
        span = rng.uniform(70, 150)
        hedge.append(f"Q{x + span / 2:.0f},{HORIZON - bump:.0f} {x + span:.0f},{HORIZON + 6}")
        x += span
    hedge.append(f"L{W},{H} L-40,{H} Z")
    parts.append(f'<path d="{" ".join(hedge)}" fill="{SIL_MID}"/>')

    # the sun catching the cut edge
    parts.append(
        f'<path d="M0,{HORIZON + 1} L{W},{HORIZON + 1}" stroke="#FFE0AC" stroke-width="2.6" opacity="0.55"/>'
    )

    rng2 = random.Random(31)
    for _ in range(70):
        gx = rng2.uniform(0, W)
        gy = rng2.uniform(HORIZON + 30, HORIZON + 380)
        parts.append(
            f'<circle cx="{gx:.0f}" cy="{gy:.0f}" r="{rng2.uniform(1.1, 2.4):.1f}" '
            f'fill="#FFF4DC" opacity="{rng2.uniform(0.05, 0.16):.2f}"/>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">{"".join(parts)}</svg>'
    )


def near_layer():
    """A dense mass of grass in the lens. Silhouette, so density is everything."""
    rng = random.Random(3)
    parts = [
        """<defs>
  <filter id="dof" x="-25%" y="-25%" width="150%" height="150%">
    <feGaussianBlur stdDeviation="9"/>
  </filter>
  <filter id="dof2" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="26"/>
  </filter>
</defs>"""
    ]

    # back band, soft: fills the gaps between the sharp blades
    back = [f'<path d="M-60,{H} L-60,1740 Q{W / 2},1600 {W + 60},1750 L{W + 60},{H} Z"/>']
    for _ in range(90):
        x = rng.uniform(-120, W + 120)
        back.append(
            f'<path d="{blade(x, H + 120, rng.uniform(220, 560), rng.uniform(20, 44), rng.uniform(-110, 110), rng.uniform(-90, 90))}"/>'
        )
    parts.append(f'<g fill="#0A2013" opacity="0.85" filter="url(#dof)">{"".join(back)}</g>')

    # the working fringe: dense, overlapping, sharp
    mid = []
    for _ in range(190):
        x = rng.uniform(-90, W + 90)
        h = rng.uniform(150, 720)
        if rng.random() < 0.12:
            h *= 1.35
        mid.append(
            f'<path d="{blade(x, H + 70, h, rng.uniform(14, 30) * (1 + h / 1400), rng.uniform(-120, 120), rng.uniform(-110, 110))}"/>'
        )
    parts.append(f'<g fill="{SIL}">{"".join(mid)}</g>')

    # a solid base so the bottom edge never looks like loose combings
    parts.append(f'<rect x="-40" y="1712" width="{W + 80}" height="{H - 1712}" fill="{SIL}"/>')

    # two blades right on the lens
    fore = []
    for _ in range(9):
        x = rng.uniform(-160, W + 160)
        fore.append(
            f'<path d="{blade(x, H + 240, rng.uniform(760, 1180), rng.uniform(48, 84), rng.uniform(-190, 190), rng.uniform(-160, 160))}"/>'
        )
    parts.append(f'<g fill="#04100A" filter="url(#dof2)" opacity="0.92">{"".join(fore)}</g>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">{"".join(parts)}</svg>'
    )


if __name__ == "__main__":
    for name, fn in [("sky", sky_layer), ("far", far_layer), ("mid", mid_layer), ("near", near_layer)]:
        path = OUT / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path} ({path.stat().st_size // 1024} KB)")
