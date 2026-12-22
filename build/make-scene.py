#!/usr/bin/env python3
"""
Draws the four parallax plates of the Spicy Cuts hero film.

Canvas 3200x1800, camera window 2560x1440 taken from x=320, y=180. The film
drifts each plate at a different amplitude, which is what gives the shot real
depth instead of a flat Ken Burns push.

Deterministic: one seed, identical art on every build.
"""

import math
import random
import pathlib

W, H = 3200, 1800
HORIZON = 1100
SUN = (2088.0, 1004.0)

OUT = pathlib.Path(__file__).resolve().parent / "out"
OUT.mkdir(parents=True, exist_ok=True)

BLADE_DARK = "#0B2A1A"
BLADE_MID = "#173F2A"


# ---------------------------------------------------------------- geometry ---

def bez(p0, p1, p2, p3, t):
    m = 1.0 - t
    return (
        m * m * m * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t * t * t * p3[0],
        m * m * m * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t * t * t * p3[1],
    )


def poly(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"


def ribbon(p0, p1, p2, p3, width_root, width_tip=0.15, curve=1.0, steps=16):
    """Tapered filled outline along a cubic bezier."""
    left, right = [], []
    for i in range(steps + 1):
        t = i / steps
        x, y = bez(p0, p1, p2, p3, t)
        x2, y2 = bez(p0, p1, p2, p3, min(1.0, t + 0.004))
        dx, dy = x2 - x, y2 - y
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n, dx / n
        w = (width_root * (1.0 - t) ** curve + width_tip * t) * 0.5
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return poly(left + right[::-1])


# -------------------------------------------------------------- vegetation ---

def blade(x, y_base, height, width, lean, bend, twist=0.0):
    p0 = (x, y_base)
    p3 = (x + lean, y_base - height)
    p1 = (x + bend * 0.18 + twist, y_base - height * 0.40)
    p2 = (x + bend * 0.62 + lean * 0.42, y_base - height * 0.82)
    return ribbon(p0, p1, p2, p3, width, width_tip=width * 0.06, curve=0.9)


def frond(cx, cy, angle, length, droop, width):
    """A palm leaf: rises from the crown, then falls away under its own weight."""
    ex = cx + math.cos(angle) * length
    ey = cy + math.sin(angle) * length + droop
    p0 = (cx, cy)
    p1 = (cx + math.cos(angle) * length * 0.30, cy + math.sin(angle) * length * 0.30 - droop * 0.20)
    p2 = (cx + math.cos(angle) * length * 0.70, cy + math.sin(angle) * length * 0.62 + droop * 0.42)
    p3 = (ex, ey)
    return ribbon(p0, p1, p2, p3, width, width_tip=width * 0.05, curve=0.62, steps=14)


def palm(x, base_y, height, lean, rng, spread=1.0):
    """A cabbage palm: slim leaning trunk, thatch collar, heavy drooping crown."""
    out = []
    top = (x + lean, base_y - height)
    trunk_w = 20 + height * 0.030
    out.append(
        f'<path d="'
        f'{ribbon((x, base_y), (x + lean * 0.30, base_y - height * 0.34), (x + lean * 0.74, base_y - height * 0.70), top, trunk_w, width_tip=trunk_w * 0.30, curve=0.35, steps=12)}'
        f'"/>'
    )
    # boot / thatch collar
    out.append(
        f'<path d="M{top[0] - 16:.0f},{top[1] + 16:.0f} '
        f'q{16:.0f},{-26:.0f} {32:.0f},{-2:.0f} q{-4:.0f},{22:.0f} {-32:.0f},{2:.0f} Z"/>'
    )
    n = rng.randint(15, 19)
    for i in range(n):
        a = math.pi + (i / (n - 1)) * math.pi          # from left, over the top, to the right
        a = -math.pi + (i / (n - 1)) * math.pi
        a += rng.uniform(-0.05, 0.05)
        length = height * rng.uniform(0.40, 0.54) * spread
        droop = height * rng.uniform(0.16, 0.30)
        out.append(
            f'<path d="{frond(top[0], top[1], a, length, droop, height * 0.058)}"/>'
        )
    # a couple of dead fronds hanging straight down
    for _ in range(2):
        a = math.pi / 2 + rng.uniform(-0.5, 0.5)
        out.append(
            f'<path d="{frond(top[0], top[1] + 8, a, height * rng.uniform(0.26, 0.36), height * 0.22, height * 0.040)}"/>'
        )
    return out


# ------------------------------------------------------------------ layers ---

def sky_layer():
    rays = "".join(
        f'<rect x="{SUN[0] - 30:.0f}" y="-1200" width="60" height="2400" '
        f'fill="url(#ray)" transform="rotate({a} {SUN[0]} {SUN[1]})" opacity="{o}"/>'
        for a, o in [(-38, 0.40), (-26, 0.62), (-14, 0.46), (-3, 0.55), (9, 0.38), (22, 0.46), (34, 0.30)]
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0.12" y2="1">
    <stop offset="0"    stop-color="#22414E"/>
    <stop offset="0.20" stop-color="#3E6C7A"/>
    <stop offset="0.40" stop-color="#7C9C9C"/>
    <stop offset="0.54" stop-color="#B9B49C"/>
    <stop offset="0.64" stop-color="#E2C7A0"/>
    <stop offset="0.73" stop-color="#F7DDB4"/>
    <stop offset="0.82" stop-color="#FFEFD2"/>
    <stop offset="1"    stop-color="#FFF6E4"/>
  </linearGradient>
  <radialGradient id="core" cx="{SUN[0]}" cy="{SUN[1]}" r="120" gradientUnits="userSpaceOnUse">
    <stop offset="0"    stop-color="#FFFFFF" stop-opacity="1"/>
    <stop offset="0.40" stop-color="#FFF4D8" stop-opacity="0.95"/>
    <stop offset="1"    stop-color="#FFDDA4" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="bloom" cx="{SUN[0]}" cy="{SUN[1]}" r="860" gradientUnits="userSpaceOnUse">
    <stop offset="0"    stop-color="#FFE9BE" stop-opacity="0.70"/>
    <stop offset="0.28" stop-color="#FBD79E" stop-opacity="0.34"/>
    <stop offset="0.62" stop-color="#F0C489" stop-opacity="0.12"/>
    <stop offset="1"    stop-color="#E9BA80" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="haze" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0"    stop-color="#FFF0D4" stop-opacity="0"/>
    <stop offset="0.55" stop-color="#FFE8C8" stop-opacity="0.40"/>
    <stop offset="1"    stop-color="#FFE2BC" stop-opacity="0.88"/>
  </linearGradient>
  <linearGradient id="ray" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0"   stop-color="#FFF8E8" stop-opacity="0.20"/>
    <stop offset="0.5" stop-color="#FFF8E8" stop-opacity="0.10"/>
    <stop offset="1"   stop-color="#FFF8E8" stop-opacity="0"/>
  </linearGradient>
  <filter id="soft" x="-30%" y="-40%" width="160%" height="180%">
    <feGaussianBlur stdDeviation="44"/>
  </filter>
  <filter id="soft2" x="-40%" y="-40%" width="180%" height="180%">
    <feGaussianBlur stdDeviation="20"/>
  </filter>
</defs>

<rect width="{W}" height="{H}" fill="url(#sky)"/>
<g opacity="0.9">{rays}</g>

<g fill="#FFEBCB" filter="url(#soft)">
  <ellipse cx="760"  cy="404" rx="640" ry="30" opacity="0.26"/>
  <ellipse cx="1240" cy="330" rx="430" ry="20" opacity="0.18"/>
  <ellipse cx="2420" cy="462" rx="720" ry="34" opacity="0.22"/>
  <ellipse cx="2800" cy="264" rx="520" ry="22" opacity="0.14"/>
  <ellipse cx="1600" cy="180" rx="760" ry="26" opacity="0.10"/>
</g>

<g fill="#FFF3DC" filter="url(#soft)">
  <ellipse cx="1460" cy="1052" rx="1360" ry="46" opacity="0.34"/>
  <ellipse cx="2600" cy="1016" rx="880"  ry="34" opacity="0.26"/>
  <ellipse cx="560"  cy="1080" rx="820"  ry="28" opacity="0.22"/>
</g>

<rect x="0" y="880" width="{W}" height="240" fill="url(#haze)"/>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="860" fill="url(#bloom)"/>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="120" fill="url(#core)"/>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="52" fill="#FFFDF4" filter="url(#soft2)"/>
</svg>"""


def far_layer():
    """The tree line: far enough back that the air has washed it out."""
    rng = random.Random(7)
    parts = []
    haze = "#7FA394"

    hedge = [f"M0,{HORIZON + 6}"]
    x = -40
    while x < W + 60:
        bump = rng.uniform(18, 52)
        span = rng.uniform(80, 190)
        hedge.append(f"Q{x + span / 2:.0f},{HORIZON - bump:.0f} {x + span:.0f},{HORIZON + 6}")
        x += span
    hedge.append(f"L{W},{H} L0,{H} Z")
    parts.append(f'<path d="{" ".join(hedge)}" fill="{haze}" opacity="0.42"/>')

    for rx, rw, rh in [(360, 240, 50), (2760, 300, 58), (1620, 180, 38)]:
        parts.append(
            f'<g fill="{haze}" opacity="0.30">'
            f'<path d="M{rx},{HORIZON - rh} L{rx + rw * 0.5:.0f},{HORIZON - rh - 24} '
            f'L{rx + rw},{HORIZON - rh} Z"/>'
            f'<rect x="{rx}" y="{HORIZON - rh}" width="{rw}" height="{rh}"/></g>'
        )

    for px, ph, lean in [
        (140, 430, 30), (322, 512, -24), (606, 392, 16), (874, 470, -36),
        (1196, 366, 22), (1484, 556, 10), (1806, 428, -26), (2118, 492, 34),
        (2434, 386, -18), (2786, 528, 24), (3040, 430, -30),
    ]:
        parts.append(
            f'<g fill="{haze}" opacity="0.52">{"".join(palm(px, HORIZON + 6, ph, lean, rng))}</g>'
        )

    for bx, by, s in [(1168, 706, 1.0), (1248, 668, 0.78), (1104, 748, 0.62)]:
        parts.append(
            f'<path d="M{bx - 18 * s:.0f},{by:.0f} q{9 * s:.0f},{-10 * s:.0f} {18 * s:.0f},0 '
            f'q{9 * s:.0f},{-10 * s:.0f} {18 * s:.0f},0" fill="none" stroke="#4E6E6A" '
            f'stroke-width="{2.4 * s:.1f}" stroke-linecap="round" opacity="0.40"/>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">{"".join(parts)}</svg>'
    )


def mid_layer():
    rng = random.Random(21)
    parts = [
        f"""<defs>
  <linearGradient id="lawn" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0"    stop-color="#2E5C42"/>
    <stop offset="0.16" stop-color="#275239"/>
    <stop offset="0.52" stop-color="#1C4530"/>
    <stop offset="1"    stop-color="#102B1C"/>
  </linearGradient>
  <radialGradient id="glint" cx="{SUN[0]}" cy="{HORIZON + 40}" r="700" gradientUnits="userSpaceOnUse">
    <stop offset="0"   stop-color="#FFE3AE" stop-opacity="0.46"/>
    <stop offset="0.4" stop-color="#FFD79B" stop-opacity="0.18"/>
    <stop offset="1"   stop-color="#FFD79B" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="deepen" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0"   stop-color="#071710" stop-opacity="0"/>
    <stop offset="0.75" stop-color="#071710" stop-opacity="0.30"/>
    <stop offset="1"   stop-color="#071710" stop-opacity="0.62"/>
  </linearGradient>
  <clipPath id="plane"><rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}"/></clipPath>
</defs>"""
    ]

    parts.append(f'<rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="url(#lawn)"/>')

    # mowing stripes, raked off a vanishing point on the horizon
    vpx, vpy = 2020.0, HORIZON
    stripes, n = [], 54
    for i in range(n):
        a1 = math.radians(56 + i * 1.45)
        a2 = math.radians(56 + (i + 1) * 1.45)
        R = 6000
        p1 = (vpx + R * math.cos(a1), vpy + R * math.sin(a1))
        p2 = (vpx + R * math.cos(a2), vpy + R * math.sin(a2))
        if i % 2 == 0:
            stripes.append(
                f'<path d="M{vpx},{vpy} L{p1[0]:.0f},{p1[1]:.0f} L{p2[0]:.0f},{p2[1]:.0f} Z" '
                f'fill="#B6E2A0" opacity="0.085"/>'
            )
        else:
            stripes.append(
                f'<path d="M{vpx},{vpy} L{p1[0]:.0f},{p1[1]:.0f} L{p2[0]:.0f},{p2[1]:.0f} Z" '
                f'fill="#061A11" opacity="0.13"/>'
            )
    parts.append(f'<g clip-path="url(#plane)">{"".join(stripes)}</g>')

    # warm light reaching across the near grass
    parts.append(
        f'<g clip-path="url(#plane)">'
        f'<rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="url(#glint)"/>'
        f'</g>'
    )

    # the far palms that sit in this yard — they frame the shot
    for px, ph, lean in [(392, 690, -34), (2962, 760, 40)]:
        parts.append(
            f'<g fill="#1B4A33" opacity="0.98">{"".join(palm(px, HORIZON + 8, ph, lean, rng, 1.05))}</g>'
        )

    # a clipped hedge and mixed shrubs along the bed line
    clumps = [
        (250, 108, 116), (352, 74, 84), (700, 150, 104), (846, 96, 78),
        (1088, 112, 96), (1360, 88, 74), (1520, 140, 112), (1690, 96, 82),
        (2060, 122, 100), (2210, 86, 76), (2470, 146, 108), (2660, 96, 80),
        (3140, 120, 104),
    ]
    for bx, br, bh in clumps:
        parts.append(
            f'<g fill="#173F2C">'
            f'<ellipse cx="{bx}" cy="{HORIZON - bh * 0.44:.0f}" rx="{br}" ry="{bh * 0.60:.0f}"/>'
            f'<ellipse cx="{bx - br * 0.52:.0f}" cy="{HORIZON - bh * 0.26:.0f}" rx="{br * 0.60:.0f}" ry="{bh * 0.42:.0f}"/>'
            f'<ellipse cx="{bx + br * 0.50:.0f}" cy="{HORIZON - bh * 0.24:.0f}" rx="{br * 0.56:.0f}" ry="{bh * 0.38:.0f}"/>'
            f'<ellipse cx="{bx + br * 0.10:.0f}" cy="{HORIZON - bh * 0.62:.0f}" rx="{br * 0.44:.0f}" ry="{bh * 0.34:.0f}" fill="#1E4C36"/>'
            f'</g>'
        )
        parts.append(
            f'<path d="M{bx - br * 0.62:.0f},{HORIZON - bh * 0.42:.0f} '
            f'q{br * 0.62:.0f},{-bh * 0.40:.0f} {br * 1.16:.0f},{-bh * 0.10:.0f}" fill="none" '
            f'stroke="#F8DFAC" stroke-width="3" stroke-linecap="round" opacity="0.22"/>'
        )

    # the cut edge where the bed meets the grass
    parts.append(
        f'<path d="M0,{HORIZON + 2} L{W},{HORIZON + 2}" stroke="#A8D08E" '
        f'stroke-width="2.4" opacity="0.30"/>'
    )

    parts.append(
        f'<rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="url(#deepen)"/>'
    )

    rng2 = random.Random(99)
    for _ in range(120):
        gx = rng2.uniform(0, W)
        gy = rng2.uniform(HORIZON + 40, HORIZON + 520)
        r = rng2.uniform(1.2, 2.8)
        parts.append(
            f'<circle cx="{gx:.0f}" cy="{gy:.0f}" r="{r:.1f}" fill="#FFF8E4" '
            f'opacity="{rng2.uniform(0.05, 0.20):.2f}"/>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">{"".join(parts)}</svg>'
    )


def near_layer():
    rng = random.Random(3)
    parts = [
        """<defs>
  <filter id="dof" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="11"/>
  </filter>
  <linearGradient id="foot" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0"   stop-color="#061309" stop-opacity="0"/>
    <stop offset="0.6" stop-color="#061309" stop-opacity="0.34"/>
    <stop offset="1"   stop-color="#061309" stop-opacity="0.78"/>
  </linearGradient>
  <radialGradient id="bokeh" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0"   stop-color="#FFF2D2" stop-opacity="0.22"/>
    <stop offset="0.65" stop-color="#FFE4B6" stop-opacity="0.08"/>
    <stop offset="1"   stop-color="#FFD9A6" stop-opacity="0"/>
  </radialGradient>
</defs>"""
    ]

    # band one: far and softly out of focus
    soft = []
    for _ in range(46):
        x = rng.uniform(-80, W + 80)
        soft.append(
            f'<path d="{blade(x, H + 130, rng.uniform(300, 620), rng.uniform(16, 34), rng.uniform(-120, 120), rng.uniform(-110, 110))}"/>'
        )
    parts.append(f'<g fill="{BLADE_MID}" opacity="0.62" filter="url(#dof)">{"".join(soft)}</g>')

    # band two: the working fringe, sharp
    mid = []
    for _ in range(84):
        x = rng.uniform(-70, W + 70)
        mid.append(
            f'<path d="{blade(x, H + 90, rng.uniform(380, 800), rng.uniform(18, 40), rng.uniform(-130, 130), rng.uniform(-120, 120))}"/>'
        )
    parts.append(f'<g fill="{BLADE_DARK}" opacity="0.97">{"".join(mid)}</g>')

    # band three: right at the lens, blown out and blurred
    close = []
    for _ in range(20):
        x = rng.uniform(-140, W + 140)
        close.append(
            f'<path d="{blade(x, H + 200, rng.uniform(620, 1060), rng.uniform(40, 74), rng.uniform(-180, 180), rng.uniform(-150, 150))}"/>'
        )
    parts.append(f'<g fill="#04120A" opacity="0.80" filter="url(#dof)">{"".join(close)}</g>')

    # warm rim light on the blades nearest the sun
    rim = []
    for _ in range(14):
        x = rng.uniform(W * 0.55, W)
        rim.append(
            f'<path d="{blade(x, H + 90, rng.uniform(380, 760), rng.uniform(6, 11), rng.uniform(-120, 120), rng.uniform(-110, 110))}"/>'
        )
    parts.append(f'<g fill="#F7DDA6" opacity="0.13">{"".join(rim)}</g>')

    parts.append(f'<rect x="0" y="{H - 620}" width="{W}" height="620" fill="url(#foot)"/>')
    for bx, by, br in [(180, 1720, 210), (620, 1780, 250), (3020, 1700, 220), (2600, 1790, 270)]:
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
