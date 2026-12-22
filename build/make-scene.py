#!/usr/bin/env python3
"""
Draws the four parallax plates of the Spicy Cuts hero film.

Art direction: first light over a Cape Coral lawn, treated as a screen-printed
silhouette. Few, bold shapes; the sky does the tonal work and the ground is
near-black. Detail is deliberately withheld — a hero video sits behind type.

Canvas 3200x1800. The camera window is 2560x1440 from (320, 180), so anything
below y=1620 never reaches the frame.
"""

import math
import random
import pathlib

W, H = 3200, 1800
HORIZON = 1086
SUN = (2096.0, 980.0)
FRAME_BOTTOM = 1620          # bottom of the camera window

OUT = pathlib.Path(__file__).resolve().parent / "out"
OUT.mkdir(parents=True, exist_ok=True)

SIL = "#06150D"
SIL_MID = "#0A2013"
SIL_FAR = "#1E3A34"


def poly(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"


def ribbon(p0, p1, p2, p3, root, tip=0.0, curve=1.0, steps=14):
    def bez(t):
        m = 1.0 - t
        return (
            m * m * m * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t * t * t * p3[0],
            m * m * m * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t * t * t * p3[1],
        )

    left, right = [], []
    for i in range(steps + 1):
        t = i / steps
        x, y = bez(t)
        x2, y2 = bez(min(1.0, t + 0.004))
        dx, dy = x2 - x, y2 - y
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n, dx / n
        w = (root * (1.0 - t) ** curve + tip * t) * 0.5
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return poly(left + right[::-1])


# ------------------------------------------------------------------- shapes ---

def palm(x, base_y, height, lean, rng):
    """Sabal palm as a silhouette: a slim leaning trunk under a spray of fronds.

    The crown is deliberately sparse and irregular — a regular fan of long equal
    fronds reads as an umbrella, which is the one thing a palm must never do.
    """
    out = []
    top = (x + lean, base_y - height)
    trunk = ribbon(
        (x, base_y),
        (x + lean * 0.24, base_y - height * 0.36),
        (x + lean * 0.70, base_y - height * 0.72),
        top,
        13 + height * 0.026,
        tip=8 + height * 0.010,
        curve=0.22,
        steps=12,
    )
    out.append(f'<path d="{trunk}"/>')
    out.append(
        f'<ellipse cx="{top[0]:.0f}" cy="{top[1] + (10 + height * 0.012):.0f}" '
        f'rx="{14 + height * 0.012:.0f}" ry="{11 + height * 0.009:.0f}"/>'
    )

    n = rng.choice([10, 11, 12])
    base_rot = rng.uniform(-0.30, 0.30)
    for i in range(n):
        spread = (i / (n - 1)) - 0.5                 # -0.5 .. 0.5
        a = -math.pi / 2 + spread * math.pi * 0.92 + base_rot
        a += rng.uniform(-0.10, 0.10)
        up = math.sin(a)                             # -1 (down) .. 1 (up)
        length = height * (0.30 + 0.20 * max(0.0, up)) * rng.uniform(0.82, 1.18)
        droop = height * (0.10 + 0.26 * abs(math.cos(a))) * rng.uniform(0.85, 1.2)
        width = height * rng.uniform(0.050, 0.075)
        out.append(
            f'<path d="{ribbon((top[0], top[1]), (top[0] + math.cos(a) * length * 0.30, top[1] + math.sin(a) * length * 0.34 - droop * 0.22), (top[0] + math.cos(a) * length * 0.72, top[1] + math.sin(a) * length * 0.66 + droop * 0.46), (top[0] + math.cos(a) * length, top[1] + math.sin(a) * length + droop), width, tip=0.0, curve=0.55, steps=14)}"/>'
        )
    return out


def smooth_line(rng, y, spread, segments, step):
    """A gently undulating horizon, drawn as cubics so it never reads as lumps."""
    x, d = -120.0, [f"M-120,{y:.0f}"]
    for i in range(segments):
        nx = x + step
        c1 = y + rng.uniform(-spread, spread)
        c2 = y + rng.uniform(-spread, spread)
        d.append(f"C{x + step * 0.4:.0f},{c1:.0f} {nx - step * 0.4:.0f},{c2:.0f} {nx:.0f},{y + rng.uniform(-spread * 0.3, spread * 0.3):.0f}")
        x = nx
    return d, x


def grass_edge(rng, root_y, tip_low, tip_high, pitch):
    """One closed mass whose top edge is a run of blade tips."""
    pts = []
    x = -80.0
    while x < W + 80:
        lean = rng.uniform(-24, 24)
        tip = rng.uniform(tip_low, tip_high)
        w = rng.uniform(0.62, 0.96)
        pts.append((x, root_y))
        pts.append((x + lean * 0.35 + pitch * w * 0.5, tip + (root_y - tip) * 0.42))
        pts.append((x + lean, tip))
        pts.append((x + lean * 0.55 + pitch * (1 - w * 0.3), tip + (root_y - tip) * 0.55))
        x += pitch * rng.uniform(0.62, 1.05)
    return poly(pts + [(W + 120, root_y)])


# ------------------------------------------------------------------- plates ---

def sky_layer():
    rays = "".join(
        f'<rect x="{SUN[0] - 34:.0f}" y="-1400" width="68" height="2800" '
        f'fill="url(#ray)" transform="rotate({a} {SUN[0]} {SUN[1]})" opacity="{o}"/>'
        for a, o in [(-40, 0.26), (-27, 0.42), (-15, 0.30), (-4, 0.36), (8, 0.24), (21, 0.30), (34, 0.18)]
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0.06" y2="1">
    <stop offset="0"    stop-color="#0A1930"/>
    <stop offset="0.18" stop-color="#15304B"/>
    <stop offset="0.36" stop-color="#31586A"/>
    <stop offset="0.52" stop-color="#6C837C"/>
    <stop offset="0.63" stop-color="#AE9576"/>
    <stop offset="0.73" stop-color="#E0AC72"/>
    <stop offset="0.83" stop-color="#F9CE93"/>
    <stop offset="0.93" stop-color="#FFEBC2"/>
    <stop offset="1"    stop-color="#FFF8E8"/>
  </linearGradient>
  <radialGradient id="bloom" cx="{SUN[0]}" cy="{SUN[1]}" r="900" gradientUnits="userSpaceOnUse">
    <stop offset="0"    stop-color="#FFF6DC" stop-opacity="0.90"/>
    <stop offset="0.16" stop-color="#FFE6B6" stop-opacity="0.55"/>
    <stop offset="0.44" stop-color="#F9CB8E" stop-opacity="0.20"/>
    <stop offset="0.74" stop-color="#EDBC82" stop-opacity="0.06"/>
    <stop offset="1"    stop-color="#E3B27C" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="core" cx="{SUN[0]}" cy="{SUN[1]}" r="130" gradientUnits="userSpaceOnUse">
    <stop offset="0"    stop-color="#FFFFFF"/>
    <stop offset="0.34" stop-color="#FFF9E8"/>
    <stop offset="1"    stop-color="#FFE2AE" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="ray" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0"   stop-color="#FFF8E6" stop-opacity="0.24"/>
    <stop offset="0.45" stop-color="#FFF4DA" stop-opacity="0.10"/>
    <stop offset="1"   stop-color="#FFEFD0" stop-opacity="0"/>
  </linearGradient>
  <filter id="soft" x="-30%" y="-80%" width="160%" height="260%">
    <feGaussianBlur stdDeviation="13"/>
  </filter>
</defs>

<rect width="{W}" height="{H}" fill="url(#sky)"/>
<g opacity="0.85">{rays}</g>
<g fill="#0A1524" filter="url(#soft)" opacity="0.34">
  <ellipse cx="560" cy="312" rx="560" ry="22"/>
  <ellipse cx="1500" cy="212" rx="660" ry="16"/>
  <ellipse cx="2640" cy="360" rx="580" ry="20"/>
  <ellipse cx="1000" cy="470" rx="380" ry="12"/>
</g>
<g fill="#FFEFCD" filter="url(#soft)" opacity="0.30">
  <ellipse cx="1980" cy="742" rx="520" ry="13"/>
  <ellipse cx="2470" cy="826" rx="380" ry="10"/>
  <ellipse cx="1610" cy="856" rx="330" ry="8"/>
</g>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="900" fill="url(#bloom)"/>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="130" fill="url(#core)"/>
<circle cx="{SUN[0]}" cy="{SUN[1]}" r="62" fill="#FFFFFF"/>
</svg>"""


def far_layer():
    rng = random.Random(11)
    parts = []
    line, _ = smooth_line(rng, HORIZON - 26, 46, 9, 380)
    line.append(f"L{W + 120},{H} L-120,{H} Z")
    parts.append(f'<path d="{" ".join(line)}" fill="{SIL_FAR}" opacity="0.72"/>')

    for px, ph, lean in [
        (270, 430, 22), (700, 350, -18), (1060, 470, 12), (1540, 380, -20),
        (1930, 500, 16), (2360, 390, -14), (2720, 450, 20), (3070, 360, -18),
    ]:
        parts.append(f'<g fill="{SIL_FAR}" opacity="0.80">{"".join(palm(px, HORIZON - 14, ph, lean, rng))}</g>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">{"".join(parts)}</svg>'
    )


def mid_layer():
    rng = random.Random(5)
    parts = [
        f"""<defs>
  <linearGradient id="lawn" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0"    stop-color="#2A5A3E"/>
    <stop offset="0.12" stop-color="#1E4831"/>
    <stop offset="0.42" stop-color="#123222"/>
    <stop offset="0.75" stop-color="#0A2015"/>
    <stop offset="1"    stop-color="#06150D"/>
  </linearGradient>
  <radialGradient id="sheen" cx="{SUN[0]}" cy="{HORIZON + 20}" r="900" gradientUnits="userSpaceOnUse">
    <stop offset="0"    stop-color="#FFDCA8" stop-opacity="0.34"/>
    <stop offset="0.42" stop-color="#F7C88E" stop-opacity="0.12"/>
    <stop offset="1"    stop-color="#EDBA7E" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="plane"><rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}"/></clipPath>
</defs>"""
    ]

    parts.append(f'<rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="url(#lawn)"/>')

    # four wide mow stripes, raked off the sun's side
    vpx, stripes = 2120.0, []
    for i in range(9):
        a1 = math.radians(55 + i * 9.6)
        a2 = math.radians(55 + (i + 1) * 9.6)
        R = 7000
        p1 = (vpx + R * math.cos(a1), HORIZON + R * math.sin(a1))
        p2 = (vpx + R * math.cos(a2), HORIZON + R * math.sin(a2))
        stripes.append(
            f'<path d="M{vpx},{HORIZON} L{p1[0]:.0f},{p1[1]:.0f} L{p2[0]:.0f},{p2[1]:.0f} Z" '
            f'fill="{"#8FD08A" if i % 2 else "#04120B"}" opacity="{0.085 if i % 2 else 0.11}"/>'
        )
    parts.append(f'<g clip-path="url(#plane)">{"".join(stripes)}</g>')
    parts.append(
        f'<g clip-path="url(#plane)">'
        f'<rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="url(#sheen)"/></g>'
    )

    # a clipped hedge along the property line — one calm line, no lumps
    hedge, _ = smooth_line(rng, HORIZON - 68, 20, 10, 340)
    hedge.append(f"L{W + 120},{H} L-120,{H} Z")
    parts.append(f'<path d="{" ".join(hedge)}" fill="{SIL_MID}"/>')

    # two palms framing the shot, rooted on the line
    for px, ph, lean in [(366, 800, -28), (2996, 860, 34)]:
        parts.append(f'<g fill="{SIL_MID}">{"".join(palm(px, HORIZON + 2, ph, lean, rng))}</g>')

    # the low sun catching the cut edge of the bed
    parts.append(
        f'<path d="M0,{HORIZON + 2} L{W},{HORIZON + 2}" stroke="#FFDCA8" stroke-width="3" opacity="0.5"/>'
    )

    rng2 = random.Random(31)
    for _ in range(60):
        parts.append(
            f'<circle cx="{rng2.uniform(0, W):.0f}" cy="{rng2.uniform(HORIZON + 20, FRAME_BOTTOM - 120):.0f}" '
            f'r="{rng2.uniform(1.1, 2.2):.1f}" fill="#FFF4DC" opacity="{rng2.uniform(0.05, 0.14):.2f}"/>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">{"".join(parts)}</svg>'
    )


def near_layer():
    """The lens fringe: one solid mass with a blade-tipped edge, plus a few reeds."""
    rng = random.Random(3)
    parts = [
        """<defs>
  <filter id="dof" x="-20%" y="-20%" width="140%" height="140%">
    <feGaussianBlur stdDeviation="16"/>
  </filter>
  <filter id="dof2" x="-20%" y="-20%" width="140%" height="140%">
    <feGaussianBlur stdDeviation="34"/>
  </filter>
</defs>"""
    ]

    # soft mass behind, so the sharp edge has something to sit on
    parts.append(
        f'<path d="{grass_edge(rng, H, 1290, 1420, 22)}" fill="#0B2416" opacity="0.62" filter="url(#dof)"/>'
    )

    # the main mass — a low, dense fringe along the bottom of the frame
    edge = grass_edge(rng, H, 1330, 1476, 11)
    parts.append(f'<path d="{edge}" fill="{SIL}"/>')
    # just a breath of warm light on the tips
    parts.append(
        f'<path d="{edge}" fill="none" stroke="#F3D49C" stroke-width="1.6" '
        f'stroke-linejoin="round" opacity="0.07"/>'
    )

    # a handful of tall reeds breaking the line
    reeds = []
    for x in [140, 372, 690, 1010, 1348, 1690, 2010, 2330, 2680, 2990]:
        h = rng.uniform(430, 620)
        lean = rng.uniform(-70, 70)
        base = rng.uniform(1660, 1760)
        reeds.append(
            f'<path d="{ribbon((x, base + 120), (x + lean * 0.2, base - h * 0.4), (x + lean * 0.66, base - h * 0.8), (x + lean, base - h), rng.uniform(16, 24), tip=2, curve=0.85, steps=16)}"/>'
        )
    parts.append(f'<g fill="{SIL}">{"".join(reeds)}</g>')

    # two blades right on the glass
    for x, h in [(210, 980), (2740, 1040)]:
        parts.append(
            f'<path d="{ribbon((x, H + 180), (x + 30, H - h * 0.45), (x + 90, H - h * 0.82), (x + 60, H - h), 78, tip=4, curve=0.8, steps=18)}" '
            f'fill="#04100A" filter="url(#dof2)"/>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">{"".join(parts)}</svg>'
    )


if __name__ == "__main__":
    for name, fn in [("sky", sky_layer), ("far", far_layer), ("mid", mid_layer), ("near", near_layer)]:
        path = OUT / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path} ({path.stat().st_size // 1024} KB)")
