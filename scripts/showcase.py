"""Generate self-contained GitHub profile illustrations from the public usage log.

Run python3 scripts/showcase.py for an offline build. No scripts or external
resources are needed to display the SVGs. Dimensions and colors are shared
by both themes. The linked text transcript lives in README.md.
"""

from __future__ import annotations

import json
import math
import random
from datetime import date, datetime, timedelta
from html import escape
from zoneinfo import ZoneInfo

from claude_usage import HISTORY_PATH, REPO, font_faces

OUT = REPO / "assets" / "stories"
CREAM = "#f7f1e7"
CORAL = "#ff7352"
GOLD = "#ffbd56"
MINT = "#abefbf"
LILAC = "#c6abff"
BODY = "#cdc9c6"
TAU = math.tau
sin, cos = math.sin, math.cos
FONTS = font_faces(
    ("Newsreader", "stories/newsreader.woff2", 400, "normal"),
    ("Newsreader", "stories/newsreader-italic.woff2", 400, "italic"),
    ("DM", "stories/dmsans-400.woff2", 400, "normal"),
)
CSS = """
text{font-family:DM,Arial,sans-serif}
.roman,.italic{font-family:Newsreader,Georgia,serif;font-variant-ligatures:none}
.italic{font-style:italic}
.mono{font-family:'SFMono-Regular',Consolas,'Liberation Mono',monospace}
@media (prefers-reduced-motion:no-preference) {
 .ping{transform-box:fill-box;transform-origin:center;animation:pulse 3.2s ease-out infinite}
 .drift{animation:drift 9s linear infinite}
 .twinkle{animation:twinkle 4s ease-in-out infinite alternate}
 .stream{animation:stream 4s linear infinite}
 .switch{animation:blink 6s ease infinite}
 .orbit{transform-origin:230px 146px;animation:rotate 18s linear infinite}
 .fall{animation:descent 4.5s cubic-bezier(.36,.03,.69,.99) infinite}
 .ball{animation:bounce 4.5s ease-in-out infinite}
}
@keyframes pulse{0%{transform:scale(.6);opacity:1}72%,100%{transform:scale(2.4);opacity:0}}
@keyframes drift{to{stroke-dashoffset:-2200}}
@keyframes twinkle{0%{opacity:.26}100%{opacity:.98}}
@keyframes stream{to{stroke-dashoffset:-820}}
@keyframes blink{0%,30%,39%,100%{opacity:1}31%,36%{opacity:.22}34%{opacity:.09}}
@keyframes rotate{to{transform:rotate(360deg)}}
@keyframes descent{0%{transform:translateY(-21px);opacity:0}18%,72%{opacity:1}100%{transform:translateY(25px);opacity:0}}
@keyframes bounce{0%,100%{transform:translateY(-3px)}45%{transform:translateY(-19px)}65%,88%{transform:translateY(0)}75%{transform:translateY(-5px)}}
"""


def num(x):
    return str(round(x, 1)).removesuffix(".0")


def txt(x, y, s, size=20, color=CREAM, kind="", track=0, anchor="start", width=None):
    fit = f' textLength="{width}" lengthAdjust="spacingAndGlyphs"' if width else ""
    return (
        f'<text x="{num(x)}" y="{num(y)}" class="{kind}" font-size="{size}" '
        f'fill="{color}" letter-spacing="{track}" text-anchor="{anchor}"{fit}>{escape(s)}</text>'
    )


def path(d, ink, w=1, opacity=1, extra=""):
    return f'<path d="{d}" stroke="{ink}" stroke-width="{w}" opacity="{opacity}" {extra}/>'


def circle(x, y, r, ink, extra=""):
    return f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="{ink}" {extra}/>'


def glow(id_, c):
    return (
        f'<radialGradient id="{id_}"><stop stop-color="{c}" stop-opacity=".85"/>'
        f'<stop offset=".28" stop-color="{c}" stop-opacity=".26"/>'
        f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'
    )


def wrap(name, desc, width, height, contents):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d" fill="none">\n'
        f'<title id="t">{escape(name)}</title><desc id="d">{escape(desc)}</desc>\n'
        f'<style>{FONTS}{CSS}</style><rect width="100%" height="100%" fill="#000"/>\n'
        + "".join(contents)
        + "\n</svg>\n"
    )


def star(cx, cy, size):
    return "".join(
        path(
            f"M{num(cx + r * cos(a))} {num(cy + r * sin(a))}l{num((size - r) * cos(a))} {num((size - r) * sin(a))}",
            CORAL,
            3,
        )
        for i in range(14)
        for a, r in [(TAU * i / 14, size * 0.25)]
    )


def arrow(x, y, ink):
    return path(f"M{x} {y}l12 -12m-12 0h12v12", ink, 1.8)


def sparkles(w, h, n, seed):
    rng = random.Random(seed)
    chunks = []
    for group in range(4):
        dots = "".join(
            circle(
                rng.uniform(0, w),
                rng.uniform(0, h),
                rng.choice([0.6, 0.7, 0.9, 1.2]),
                rng.choice([CREAM, CORAL, "#88574b"]),
            )
            for _ in range(n // 4)
        )
        chunks.append(
            f'<g opacity=".65"><g class="twinkle" style="animation-delay:-{group}s">{dots}</g></g>'
        )
    return "".join(chunks)


def ridge_path(points):
    """Encode the same smooth quadratic ridge with relative SVG shorthand."""
    # When a segment ends midway between two controls, SVG's reflected
    # control (t) is the next one. Use integer tenths for the controls so
    # rounding errors cannot build up across a long series of reflections.
    controls = [(round(x * 10), round(y * 10)) for x, y in points]
    x, y = controls[0]
    parts = [f"M-135 {num(y / 10)}H{num(x / 10)}t"]
    # Endpoints are in twentieths of a pixel. The first t after H uses
    # the current point as its control, matching the first sample.
    prev_x, prev_y = 2 * x, 2 * y
    for nx, ny in controls[1:]:
        end_x, end_y = x + nx, y + ny
        dx, dy = (end_x - prev_x) / 20, (end_y - prev_y) / 20
        parts.append(f"{dx:g} {dy:g}")
        x, y = nx, ny
        prev_x, prev_y = end_x, end_y
    parts.append(f"L1150 {num(y / 10)}V355H-135Z")
    return " ".join(parts)


def landscape(values, dates, small):
    # The upper contour envelopes the daily totals. The foreground contours
    # are an illustration of that skyline, not additional measurements.
    peak = max(values) or 1
    k = values.index(max(values))
    px = 40 + 920 * k / (len(values) - 1)
    py = 78
    n = 220
    grid = [i * 1000 / n for i in range(n + 1)]
    grid = sorted(set(grid + [px]))
    points = [
        (40 + 920 * i / (len(values) - 1), (v / peak) ** 0.66) for i, v in enumerate(values) if v
    ]
    peaks = [
        max(
            (
                a * math.exp(-(((x - t) / (4 + 10 * a)) ** 2) / 2)
                for t, a in points
                if abs(t - x) < 65
            ),
            default=0,
        )
        for x in grid
    ]
    arts = [
        "<defs>",
        glow("tip", CORAL),
        (
            '<linearGradient id="warm" x1="0%" y1="0%" x2="0%" y2="100%">'
            '<stop stop-color="#ffce96"/><stop offset=".30" stop-color="#ff8769"/>'
            '<stop offset=".75" stop-color="#ff5c37"/><stop offset="1" stop-color="#963523"/></linearGradient></defs>'
        ),
        sparkles(1000, 225, 164, 92),
    ]
    # Opaque fills hide the back contours behind nearer ones.
    for j in range(37):
        f = j / 36
        out = []
        for x, a in zip(grid, peaks):
            envelope = sin(math.pi * x / 1000) ** 0.25
            z = (x - 500) * (1 + 0.20 * f) + 500 + 38 * f * sin(x / 170 + f)
            waves = (
                sin(x * 0.024 + f * 7) * 12
                + cos(x * 0.006 + f * 4) * 15
                + sin(x * 0.054 - f * 9) * 6
                + sin(x * 0.092 + f * 8) * 3
            )
            y = py + 180 + f * 78 - 180 * a * (1 - f) ** 2.55 + waves * f * (1 - f) * 3.2 * envelope
            out.append((z, y))
        d = ridge_path(out)
        shade = f"#{34 - round(20 * f):02x}0a06"
        arts.append(f'<defs><path id="ridge{j}" d="{d}"/></defs>')
        arts.append(
            f'<use xlink:href="#ridge{j}" fill="{shade}" stroke="url(#warm)" stroke-width="{1.65 if j == 0 else 1.15}" stroke-opacity="{0.99 - 0.56 * f:.2f}"/>'
        )
        if j in (0, 3, 7, 12, 16, 24, 29):
            arts.append(
                f'<use xlink:href="#ridge{j}" class="drift" fill="none" stroke="#ffe2b4" stroke-width="1.4" opacity=".8" stroke-dasharray="54 2146" style="animation-delay:-{j * 0.6:.2f}s"/>'
            )
    arts.append(
        '<defs><linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000"/></linearGradient></defs><rect y="226" width="1000" height="131" fill="url(#fade)"/>'
    )
    if max(values):
        pin = max(120, min(880, px))
        d = dates[k]
        arts.extend(
            [
                circle(px, py, 36, "url(#tip)"),
                circle(px, py, 4.4, "#ffe7ce"),
                circle(px, py, 8, "none", f'stroke="{CORAL}" class="ping"'),
                path(f"M{num(px)} {py - 9}L{num(pin)} 41", "#f79874", 1.15),
                txt(
                    pin,
                    27,
                    f"{d:%b} {d.day}  /  {peak / 1e6:.1f}M".upper(),
                    21 if small else 16,
                    "#ffab8b",
                    "mono",
                    0.35,
                    "middle",
                ),
            ]
        )
    for m in range(12):
        start = dates[-1].month - 1 - 11 + m
        t = date(dates[-1].year + start // 12, start % 12 + 1, 1)
        if small and m % 2:
            continue
        x = 40 + 920 * ((t - dates[0]).days + 8) / (len(values) - 1)
        arts.append(
            txt(
                x,
                362,
                t.strftime("%b").upper(),
                22 if small else 14,
                "#cbbdb5",
                "mono",
                1,
                "middle",
            )
        )
    return "".join(arts)


def hero(history, today, small):
    end = today + timedelta(days=(5 - today.weekday()) % 7)
    dates = [end - timedelta(days=i) for i in reversed(range(371))]
    days = [history.get(d.isoformat(), {}) if d <= today else {} for d in dates]
    values = [row.get("codex", 0) + row.get("claude", 0) for row in days]
    total = sum(values)
    active = sum(bool(v) for v in values)
    desc = f"{total:,} tokens across {active} active days with Claude Code and Codex. Peak day {dates[values.index(max(values))]} at {max(values):,} tokens."
    if small:
        top = [
            star(35, 40, 15),
            txt(64, 49, "Yash Khambhatta", 27, kind="roman", track=-0.6),
            txt(514, 45, "FULL-STACK ENGINEER", 13, "#e3d8d0", "mono", 0.3, "end"),
            txt(24, 138, f"{total:,}", 75, kind="roman", track=-2, width=498),
            txt(26, 186, "tokens", 42, CORAL, "italic", -1.3),
            txt(148, 169, f"{active} active days with", 17, BODY),
            txt(148, 191, "Claude Code and Codex", 17, BODY),
            '<g transform="translate(0 214) scale(.54 .66)">',
            landscape(values, dates, small),
            "</g>",
        ]
        w, h = 540, 478
    else:
        top = [
            star(62, 55, 18),
            txt(96, 65, "Yash Khambhatta", 31, kind="roman", track=-0.9),
            txt(
                955,
                61,
                "FULL-STACK ENGINEER   /   AHMEDABAD, IN",
                15,
                "#d4c6bc",
                "mono",
                0.6,
                "end",
            ),
            txt(39, 194, f"{total:,}", 120, kind="roman", track=-5, width=651),
            txt(719, 194, "tokens", 104, CORAL, "italic", -4, width=242),
            txt(46, 235, f"{active} active days with Claude Code and Codex", 24, BODY, track=-0.45),
            '<g transform="translate(0 243)">',
            landscape(values, dates, small),
            "</g>",
        ]
        w, h = 1000, 633
    return wrap("Yash Khambhatta — Full-stack engineer", desc, w, h, top)


# These drawings are explanatory artwork. Only the terrain and evaluation
# rings use measured data. SVG animation is optional, with a static first frame.
def line(x1, y1, x2, y2, c, w=1, o=1):
    return path(f"M{num(x1)} {num(y1)}L{num(x2)} {num(y2)}", c, w, o)


def poly(vertices):
    return "M" + " ".join(f"{num(x)},{num(y)}" for x, y in vertices) + "Z"


def shard(x, y, r, c):
    return f'<path fill="{c}" d="M{x} {y - r}l{r / 5} {r * 0.8} {r * 0.7} {r / 5} -{r * 0.7} {r / 5} -{r / 5} {r * 0.8} -{r / 5} -{r * 0.8} -{r * 0.7} -{r / 5} {r * 0.7} -{r / 5}Z"/>'


def swarm():
    # Twenty streams of writes converge in a honeycomb.
    rng = random.Random(27)
    a = [
        "<defs>",
        glow("aura", "#ff9400"),
        glow("flame", "#ffb82b"),
        (
            '<linearGradient id="fiber"><stop stop-color="#613018" stop-opacity="0"/>'
            '<stop offset=".25" stop-color="#df7a0a"/><stop offset=".5" stop-color="#ffe2aa"/>'
            '<stop offset=".74" stop-color="#ff9506"/><stop offset="1" stop-color="#ff8b07" stop-opacity="0"/></linearGradient></defs>'
        ),
        circle(233, 148, 165, "url(#aura)", 'opacity=".36"'),
    ]
    for j in range(20):
        y = 30 + 12.1 * j
        k = (j - 9.5) / 9.5
        d = (
            f"M0 {num(y)}C70 {num(y + sin(j * 0.32) * 120)} 109 {num(142 + k * 10)} 193 {num(146 + k * 31)}"
            f"S350 {num(146 + sin(j * 0.3) * 142)} 470 {num(146 - k * 125)}"
        )
        a.extend(
            [
                path(d, "url(#fiber)", 1, 0.65),
                path(
                    d,
                    "#ffe5ab",
                    1.65,
                    0.96,
                    f'class="stream" pathLength="820" stroke-dasharray="17 260 4 140 4 395" style="animation-delay:-{j * 0.137:.2f}s"',
                ),
            ]
        )
    for _ in range(220):
        x = rng.uniform(18, 440)
        y = rng.gauss(148, 52)
        if 9 < y < 281:
            a.append(
                circle(
                    x,
                    y,
                    rng.choice([0.6, 0.8, 1, 1.8]),
                    GOLD,
                    f'opacity="{rng.uniform(0.24, 0.89):.2f}"',
                )
            )
    for i in [117, 132]:
        a.append(
            circle(
                230,
                146,
                i,
                "none",
                'stroke="#ffaf45" stroke-width=".8" opacity=".37" stroke-dasharray="1 6"',
            )
        )
    a.append('<g class="switch">')
    for radius in (3, 2, 1, 0):
        for u in range(-radius, radius + 1):
            for v in range(-radius, radius + 1):
                if max(abs(u), abs(v), abs(u + v)) != radius:
                    continue
                x, y = 230 + u * 29.4, 146 + (v + u * 0.5) * 34
                s = (0.42 + rng.random() * 0.50 if radius == 3 else 0.96) * 18.7
                pts = [(x + s * cos(i * TAU / 6), y + s * sin(i * TAU / 6)) for i in range(6)]
                if radius == 3 and rng.random() < 0.30:
                    continue
                a.append(
                    path(
                        poly(pts),
                        ("#fff1bc", "#ffc149", "#d68013", "#b7680c")[radius],
                        1.2,
                        1,
                        f'fill="{("#ffde75", "#592a00", "#231100", "#120a02")[radius]}"',
                    )
                )
                if radius < 3:
                    a.append(
                        path(
                            poly([(x + (px - x) * 0.82, y + (py - y) * 0.82) for px, py in pts]),
                            "#ffcc75",
                            0.75,
                            0.6,
                        )
                    )
                if radius == 1:
                    a.append(circle(x, y, 2, "#ffb438"))
    a.extend([circle(230, 146, 62, "url(#flame)"), shard(230, 146, 15, "#fffce2"), "</g>"])
    for x, y, r in [(102, 78, 6), (367, 112, 8), (293, 246, 6), (155, 221, 4), (307, 66, 4)]:
        a.append(shard(x, y, r, "#ffe5ae"))
    return "".join(a)


def court():
    # Isometric court, three-minute reservation, and one winner.
    a = [
        "<defs>",
        glow("courtGlow", "#229965"),
        glow("mint", "#a0ffcf"),
        "</defs>",
        '<ellipse cx="227" cy="210" rx="211" ry="95" fill="url(#courtGlow)" opacity=".39"/>',
    ]

    def p(u, v, h=0):
        return 226 + 130 * u - 70 * v, 193 + 49 * u + 34 * v - h

    def segment(u, v, u2, v2, c=MINT, w=1.1, o=0.95, h=0, h2=0):
        return line(*p(u, v, h), *p(u2, v2, h2), c, w, o)

    def quad(r, z=0):
        return poly([p(-r, -r, z), p(r, -r, z), p(r, r, z), p(-r, r, z)])

    for i in range(-6, 7):
        a.extend(
            [
                segment(-1.18, i / 5, 1.18, i / 5, MINT, 0.6, 0.16, -7, -7),
                segment(i / 5, -1.18, i / 5, 1.18, MINT, 0.6, 0.16, -7, -7),
            ]
        )
    a.extend(
        [
            path(quad(1, -6), "#458569", 0.8, 0.85, 'fill="#0b3326"'),
            path(quad(1), "#b2ffda", 1.8, 1, 'fill="#0e382d"'),
            path(quad(0.923), "#87dfb6", 0.8, 0.7, 'fill="#08241f"'),
        ]
    )
    for u in (-0.32, 0.32):
        a.append(segment(u, -0.925, u, 0.925, MINT, 1.3))
        a.append(segment(u, 0, 0.922 if u > 0 else -0.922, 0))
    for j in range(39):
        v = (j - 19) / 19
        a.append(segment(0, v, 0, v, "#a1fdda", 0.7, 0.67, 0, 20))
    for h in range(0, 21, 4):
        a.append(segment(0, -1, 0, 1, "#c0ffdb", 1.6 if h == 20 else 0.5, 0.94, h, h))
    for v in (-1, 1):
        a.append(segment(0, v, 0, v, "#bbffdb", 3, 1, 0, 23))
    rng = random.Random(42)
    a.append('<g opacity=".8">')
    for j in range(10):
        theta = TAU * j / 10
        x, y = 228 + 195 * cos(theta), 48 + 24 * sin(theta)
        a.append(
            path(
                f"M{num(x)} {num(y)} Q{num(228 + 200 * cos(theta + 0.9))} 122 287 203",
                MINT,
                0.7,
                0.27,
                'stroke-dasharray="2 5"',
            )
        )
    a.append("</g>")
    # Each dot represents one simulated player. The spatial arrangement is illustrative.
    for j in range(5):
        a.append(f'<g class="fall" style="animation-delay:-{j * 0.9}s">')
        for i in range(100 if j < 4 else 99):
            t = rng.random() ** 1.25
            theta = (i % 10) * TAU / 10 + t * 1.95 + rng.uniform(-0.14, 0.14)
            r = (1 - t) ** 1.11 * rng.uniform(94, 206)
            x = 228 + 59 * t * t + cos(theta) * r
            y = 52 + t * 136 + sin(theta) * r * 0.18 + rng.uniform(-7, 7)
            a.append(
                circle(
                    x,
                    y,
                    rng.choice([0.8, 1, 1.45, 1.85, 2.1]),
                    rng.choice(["#99ffdb", "#4dbb8d", "#adef9e", "#eaffd8"]),
                    f'opacity="{rng.uniform(0.48, 1):.2f}"',
                )
            )
        a.append("</g>")
    a.extend(
        [
            circle(287, 206, 6, "#283d1e"),
            circle(287, 206, 9, "none", 'class="ping" stroke="#d7ff9a"'),
            '<g class="ball">',
            circle(287, 199, 24, "url(#mint)"),
            circle(287, 199, 5, "#eeffa0"),
            "</g>",
        ]
    )
    return "".join(a)


def scores():
    # Correct top-1 matches (225 answerable questions) in retrieval-challenge-v3.
    hits = (225, 180, 174, 170, 168, 168, 164)
    a = [
        "<defs>",
        glow("lumen", "#9b6aff"),
        glow("tip", "#dbbeff"),
        "</defs>",
        circle(230, 146, 144, "url(#lumen)", 'opacity=".28"'),
    ]
    for j, n in enumerate(hits):
        r = 125 - 9.6 * j
        c = ["#e1cfff", "#c3a9ff", "#ba94fb", "#a376ea", "#9469d3", "#764fbd", "#673eaa"][j]
        a.append(circle(230, 146, r, "none", 'stroke="#211a2d" stroke-width="5.2"'))
        a.append(
            f'<circle cx="230" cy="146" r="{r}" transform="rotate(-90 230 146)" pathLength="225" stroke="{c}" stroke-width="5.4" stroke-dasharray="{n} {225 - n}"/>'
        )
        theta = TAU * n / 225 - TAU / 4
        x, y = 230 + r * cos(theta), 146 + r * sin(theta)
        a.extend([circle(x, y, 10, "url(#tip)"), circle(x, y, 2.7, "#fbf2ff")])
    for j in range(100):
        t = TAU * j / 100
        x, y = cos(t), sin(t)
        end = 145 if j % 5 == 0 else 139
        a.append(
            line(
                230 + 133 * x,
                146 + 133 * y,
                230 + end * x,
                146 + end * y,
                LILAC,
                1.2,
                0.72 if j % 5 == 0 else 0.44,
            )
        )
    a.extend(
        [
            '<g class="orbit">',
            circle(230, 21, 28, "url(#tip)"),
            shard(230, 21, 9, "white"),
            "</g>",
            txt(230, 118, "JEV", 15, LILAC, "mono", 2.4, "middle"),
            txt(230, 160, "225/225", 32, CREAM, "roman", -1.3, "middle"),
            txt(230, 182, "TOP MATCH", 12, LILAC, "mono", 1.3, "middle"),
        ]
    )
    for side in (-1, 1):
        for j in range(13):
            r = 153 + 5.4 * j
            a.append(
                path(
                    f"M{num(230 + side * r)} 146q{num(-side * r * 0.04)} -76 {num(-side * 51)} -109M{num(230 + side * r)} 146q{num(-side * r * 0.04)} 76 {num(-side * 51)} 109",
                    LILAC,
                    1,
                    0.65 - j * 0.045,
                    'stroke-dasharray="1.2 7"',
                )
            )
    return "".join(a)


STORIES = [
    (
        "hive",
        GOLD,
        "HIVENOTE",
        "I killed the server.",
        "50 times.",
        [
            "20 agents were writing to a shared notebook.",
            "17,887 writes confirmed. None lost or duplicated.",
        ],
        swarm,
    ),
    (
        "court",
        MINT,
        "NASHIK SPORTS KLUB",
        "500 players.",
        "One slot.",
        [
            "I sent 500 simulated players after one court.",
            "1 booking. 472 conflicts. The rest timed out.",
        ],
        court,
    ),
    (
        "models",
        LILAC,
        "ASK MY PORTFOLIO",
        "I fine-tuned two",
        "models. Both lost.",
        [
            "I tested seven retrievers on 276 questions.",
            "Jev ranked the right source first on all 225",
            "answerable questions in this run. I shipped it.",
        ],
        scores,
    ),
]


def story(index, small):
    _, ink, name, l1, l2, body, draw = STORIES[index]
    shift = 42 if small and index == 2 else 0
    width, height = (540, 560 + shift) if small else (1000, 335)
    left = 30 if small else 46
    arts = [
        line(left, 1, width - left, 1, "#372f2e", 1),
        txt(left, 46, f"0{index + 1}", 16, ink, "mono", 0.5),
        line(left + 36, 40, left + 67, 40, ink, 1.2),
        txt(left + 83, 46, name, 16, ink, "mono", 2.2),
        arrow(width - left - 13, 48, ink),
        txt(left - 2, 130, l1, 65, CREAM, "roman", -2.5),
        txt(left, 194, l2, 68, ink, "italic", -2.5),
    ]
    for i, s in enumerate(body):
        arts.append(txt(left, 241 + i * 28, s, 21, BODY, track=-0.35))
    arts.extend(
        [
            f'<g transform="translate(40 {283 + shift}) scale(.97 .89)">'
            if small
            else '<g transform="translate(511 23)">',
            draw(),
            "</g>",
        ]
    )
    return wrap(name, l1 + " " + l2 + " " + " ".join(body), width, height, arts)


def write_terrain(days, today):
    OUT.mkdir(parents=True, exist_ok=True)
    for small, suffix in [(False, ""), (True, "-small")]:
        (OUT / f"sky{suffix}.svg").write_text(hero(days, today, small), encoding="utf-8")


def main():
    write_terrain(
        json.loads(HISTORY_PATH.read_text()), datetime.now(ZoneInfo("Asia/Kolkata")).date()
    )
    for i, (name, *_) in enumerate(STORIES):
        for small, suffix in [(False, ""), (True, "-small")]:
            (OUT / f"{name}{suffix}.svg").write_text(story(i, small), encoding="utf-8")


if __name__ == "__main__":
    main()
