"""Rebuild the self-contained GitHub profile animation with Python 3.10+."""

from itertools import pairwise
from math import cos, radians, sin
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "push-pull.svg"

# Five pixels per letter. Each integer encodes one row, left to right.
FONT = {
    "P": [30, 17, 17, 30, 16, 16, 16],
    "U": [17, 17, 17, 17, 17, 17, 14],
    "S": [15, 16, 16, 14, 1, 1, 30],
    "H": [17, 17, 17, 31, 17, 17, 17],
    "L": [16, 16, 16, 16, 16, 16, 31],
    "Y": [17, 17, 10, 4, 4, 4, 4],
    "A": [14, 17, 17, 31, 17, 17, 17],
}
N = 27


def word(text):
    return ["0".join(f"{FONT[letter][row]:05b}" for letter in text) for row in range(7)]


def silhouette(text):
    dots = set()

    def rect(l, t, w=1, h=1):
        dots.update((x, y) for x in range(l, l + w) for y in range(t, t + h))

    # The outermost pixels form the shared edges of the cube.
    for i in [0, N - 1]:
        rect(0, i, N)
        rect(i, 0, 1, N)
    for y, row in enumerate(word(text)):
        for x, v in enumerate(row):
            if v == "1":
                rect(2 + x, 18 + y)
    rect(2, 16, 23)
    if text == "PUSH":
        # Skyline, stepped towers and a crescent moon.
        for x, w, h in [
            (2, 2, 4),
            (5, 3, 7),
            (9, 2, 5),
            (12, 4, 10),
            (17, 2, 6),
            (20, 3, 4),
            (24, 1, 7),
        ]:
            rect(x, 15 - h, w, h)
        rect(2, 14, 23)
        rect(13, 3, 2, 3)
        rect(14, 2)
        rect(6, 7)
        rect(21, 3, 3)
        rect(20, 4, 2, 3)
        rect(21, 7, 3)
        rect(23, 6, 2)
        rect(4, 4)
        rect(9, 3)
        rect(18, 5)
    elif text == "PULL":
        # A processor with four banks of pins and a central die.
        for i in (0, 1):
            rect(9, 4 + i * 8, 9)
            rect(9 + i * 8, 4, 1, 9)
            for k in (0, 2, 4):
                rect(10 + k, 2 + i * 11, 1, 2)
                rect(5 + i * 13, 5 + k, 4, 1)
                rect(4 + i * 18, 5 + k)
            rect(2 + i * 21, 7, 2, 3)
        rect(11, 6, 5, 5)
    else:
        # A prompt and an underscore, in the top projection.
        for i in range(6):
            rect(5 + i, 3 + i, 2, 1)
            rect(5 + i, 13 - i, 2, 1)
        rect(13, 12, 9, 2)
    assert all(0 <= x < N and 0 <= y < N for x, y in dots)
    return dots


# Seconds, yaw and pitch. Stop at each face long enough to read it. The
# three-quarter view between PULL and YASH shows how the faces fit together.
STOPS = [
    (0, 0, 0),
    (2.8, 0, 0),
    (4.6, 90, 0),
    (7.4, 90, 0),
    (8.9, 40, 30),
    (10.4, 40, 30),
    (12.2, 0, 90),
    (15.0, 0, 90),
    (16.8, 0, 0),
    (17.5, 0, 0),
]
FACES = {"PUSH": "#2dd4bf", "PULL": "#3974ff", "YASH": "#ffca2b"}


def project(yaw, pitch):
    """Orthographic basis in screen space, centered on the cube."""
    a, b = radians(yaw), radians(pitch)
    s, c, u, v = sin(a), cos(a), sin(b), cos(b)
    # Ease back when the cube tilts, keeping the outer vertices in frame.
    zoom = min(1, 1.04 / max(c + s, v + u * (c + s)))
    x = (zoom * c, zoom * u * s)
    y = (0, zoom * v)
    z = (-zoom * s, zoom * u * c)
    # Each face has two tangent vectors and one offset along its normal.
    return {
        "PUSH": (x, y, z),
        "PULL": ((-z[0], -z[1]), y, x),
        "YASH": (x, z, (-y[0], -y[1])),
    }


def poses():
    yield STOPS[0]
    for (t0, a0, b0), (t1, a1, b1) in pairwise(STOPS):
        if (a0, b0) == (a1, b1):
            yield t1, a1, b1
            continue
        for i in range(1, 25):
            t = i / 24
            blend = t * t * (3 - 2 * t)
            yaw = a0 + (a1 - a0) * blend
            pitch = b0 + (b1 - b0) * blend
            if b0 == b1 == 0:
                # A shallow arc exposes the top as the first two faces pass.
                pitch = 15 * sin(2 * radians(yaw))
            yield (t0 + (t1 - t0) * t, yaw, pitch)


def keyframes(face):
    # Precompute 2D transforms so a plain SVG image needs neither scripts nor
    # a WebGL context. One transform moves the entire pixel pattern.
    lines = [f"@keyframes {face}{{"]
    for sec, yaw, pitch in poses():
        h, v, origin = project(yaw, pitch)[face]
        values = (*h, *v, *(135 * r for r in origin))
        coords = ",".join(
            f"{n:.5f}".rstrip("0").rstrip(".") if abs(n) > 0.000005 else "0"
            for n in values
        )
        pct = f"{100 * sec / STOPS[-1][0]:.4f}".rstrip("0").rstrip(".")
        lines.append(f"{pct}%{{transform:matrix({coords})}}")
    lines.append("}")
    return "\n".join(lines)


def path_data(pixels):
    # One run per uninterrupted horizontal strip, in 10-unit pixels.
    result = []
    for y in range(N):
        x = 0
        while x < N:
            if (x, y) not in pixels:
                x += 1
                continue
            start = x
            while (x, y) in pixels:
                x += 1
            length = 10 * (x - start)
            result.append(f"M{start * 10 - 135} {y * 10 - 135}h{length}v10h-{length}z")
    return "".join(result)


def render():
    # Keep a complete first frame when SVG animation is unavailable.
    css = [".PULL,.YASH{opacity:0}", "@media (prefers-reduced-motion:no-preference){"]
    for face in FACES:
        css.append(
            f".{face}{{opacity:1;animation:{face} {STOPS[-1][0]}s linear infinite}}"
        )
        css.append(keyframes(face))
    css.extend(
        [
            ".star{animation:glow 2.8s ease-in-out infinite alternate}",
            ".cursor{animation:glow 1.1s steps(2) infinite alternate}",
            "@keyframes glow{from{opacity:1}to{opacity:.42}}",
            "}",
        ]
    )
    out = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%" role="img">
<title>PUSH / PULL · Yash Khambhatta</title>
<desc>A turquoise skyline turns into a blue processor, then a golden terminal spelling YASH.</desc>
<defs>
<pattern id="stars" width="21" height="21" patternUnits="userSpaceOnUse"><circle cx="10.5" cy="10.5" r=".7" fill="#30333c"/></pattern>"""
    ]
    for face, color in FACES.items():
        out.append(f'''<pattern id="p{face}" width="10" height="10" x="-135" y="-135" patternUnits="userSpaceOnUse">
<rect width="10" height="10" fill="{color}"/>
<path d="M0 10V0H10" fill="none" stroke="#010306" stroke-opacity=".09" stroke-width=".65"/>
</pattern>''')
    out.extend(
        [
            "</defs>",
            "<style>",
            *css,
            "</style>",
            '<rect width="100%" height="100%" rx="9" fill="#020305"/>',
            '<rect width="100%" height="100%" rx="9" fill="url(#stars)" opacity=".72"/>',
            '<svg width="100%" height="100%" viewBox="-153 -153 306 306">',
        ]
    )
    for face, color in FACES.items():
        dots = silhouette(face)
        accents = []
        if face == "PUSH":
            accents = [("star", {(4, 4), (9, 3), (18, 5)})]
        if face == "YASH":
            accents = [("cursor", {(x, y) for x in range(13, 22) for y in (12, 13)})]
        out.append(f'<g class="{face}" fill="url(#p{face})">')
        for label, pixels in accents:
            assert pixels <= dots
            dots -= pixels
            out.append(f'<path class="{label}" d="{path_data(pixels)}"/>')
        # Back the tiles with their exact colour to prevent seams at fractional scales.
        out.append(f'<path fill="{color}" d="{path_data(dots)}"/>')
        out.append(f'<path d="{path_data(dots)}"/></g>')
    out.append("</svg></svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(render())
