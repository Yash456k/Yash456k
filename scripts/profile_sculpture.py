"""Rebuild the README GIFs, still and interactive viewer data (Python 3.10+, Pillow 11+)."""

import json
from collections import Counter
from itertools import combinations, pairwise, product
from math import cos, hypot, radians, sin
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets" / "push-pull.svg"
DATA = ROOT / "push-pull" / "model.js"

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


# x across, y down, z away from the viewer. From above the far row
# appears first. The same block is an H, a P and an H in the three views.
WORDS = ("PUSH", "PULL", "YASH")
COLORS = ("#2dd4bf", "#3974ff", "#ffca2b")
MARK = (24, 18, 2)
# One common camera path for both the GIF and the interactive page.
# The opening hold is split across the loop boundary, so the very first
# turn happens immediately while PUSH has as much reading time as PULL.
STOPS = [
    (0, 0, 0),
    (0.09, 0, 0),
    (1.23, 41, 23),
    (1.92, 41, 23),
    (3.06, 90, 0),
    (3.69, 90, 0),
    (4.83, 52, 40),
    (5.52, 52, 40),
    (6.78, 0, 90),
    (7.41, 0, 90),
    (8.55, 12, 43),
    (9.24, 12, 43),
    (10.38, 0, 0),
    (10.92, 0, 0),
]
FADE_SECONDS = 0.15
# Side views are attached to a stationary camera only.
REVEALS = ((2, 0, 1), (6, 1, 2), (10, 2, 0))


def rays(p):
    x, y, z = p
    return (0, x, y), (1, z, y), (2, x, N - 1 - z)


def sculpture():
    # Keep only positions where all three shadows call for a filled pixel.
    target = {(i, x, y) for i, w in enumerate(WORDS) for x, y in silhouette(w)}
    valid = {
        p: set(rays(p))
        for p in product(range(N), repeat=3)
        if target.issuperset(rays(p))
    }
    assert MARK in valid
    # The camera travels in the +x, -y, -z octant. Keep the entire octant
    # in front of the white cell clear, including the three principal rays.
    x, y, z = MARK
    valid = {
        p: r
        for p, r in valid.items()
        if p == MARK
        or (r.isdisjoint(rays(MARK)) and not (p[0] >= x and p[1] <= y and p[2] <= z))
    }
    counts = Counter(r for hit in valid.values() for r in hit)

    def rim(p):
        # Keep the six contour edges and the three far edges. Leave the
        # nearest corner open so the frame cannot hide the marked cell.
        last = N - 1
        x, y, z = p
        return sum(t in (0, last) for t in p) >= 2 and (
            x == 0 or y == last or z == last
        )

    chosen = [MARK] + [p for p in valid if rim(p)]
    missing = target - set().union(*(valid[p] for p in chosen))
    adjacent = Counter()

    def score(p):
        # Prefer cells that fill several silhouettes and form continuous
        # strokes. Break ties in favor of pixels with fewer possible sources.
        new = valid[p] & missing
        return (
            len(new) + 0.9 * adjacent[p],
            sum(1 / counts[i] for i in new),
            -sum(abs(v - 13) for v in p),
        )

    while missing:
        best = max((p for p in valid if not valid[p].isdisjoint(missing)), key=score)
        assert not valid[best].isdisjoint(missing)
        chosen.append(best)
        missing -= valid[best]
        for j in range(3):
            for d in (-1, 1):
                q = list(best)
                q[j] += d
                adjacent[tuple(q)] += 1
    # Drop a redundant cell only when every line it covers is still covered.
    counts = Counter(r for p in chosen for r in valid[p])
    keep = set(chosen)
    for p in reversed(chosen):
        if not rim(p) and all(counts[r] > 1 for r in valid[p]):
            keep.remove(p)
            counts.subtract(valid[p])
    assert {q for p in keep for q in rays(p)} == target
    assert all(sum(ray in valid[p] for p in keep) == 1 for ray in rays(MARK))
    # Painter's order stays valid throughout the chosen camera octant.
    return sorted(keep, key=lambda p: (p[0] - p[1] - p[2], p))


def basis(a, b):
    s, c = sin(radians(a)), cos(radians(a))
    u, v = sin(radians(b)), cos(radians(b))
    zoom = min(1, 1.04 / max(c + s, v + u * (s + c)))
    return (zoom * c, zoom * s * u), (0, zoom * v), (zoom * s, -zoom * c * u)


def marker(axes):
    return tuple(
        sum((v - N // 2) * 10 * axis[k] for v, axis in zip(MARK, axes)) for k in (0, 1)
    )


def outline(face, scale):
    result = []
    for y in range(N):
        x = 0
        while x < N:
            if (x, y) not in face:
                x += 1
                continue
            start = x
            while (x, y) in face:
                x += 1
            w = (x - start) * scale
            result.append(
                f"M{(start - 13.5) * scale:g} {(y - 13.5) * scale:g}h{w}v{scale}h-{w}z"
            )
    return "".join(result)


def diagrams(blocks):
    # Project the *actual* cells at the cardinal angles for the side views.
    for i, color in enumerate(COLORS):
        pixels = {rays(p)[i][1:] for p in blocks}
        _, u, v = rays(MARK)[i]
        yield f'<g id="view{i}"><path fill="{color}" d="{outline(pixels, 4)}"/><rect x="{4 * u - 57}" y="{4 * v - 57}" width="10" height="10" rx="1" fill="#060911"/><rect x="{4 * u - 55}" y="{4 * v - 55}" width="6" height="6" fill="white"/></g>'


def viewer_data(blocks):
    # Base-27 indices preserve the same drawing order as the GIF.
    def encode(p):
        x, y, z = p
        return x + N * y + N * N * z

    model = {
        "blocks": [encode(p) for p in blocks],
        "mark": encode(MARK),
        "size": N,
        "colors": COLORS,
        "stops": STOPS,
        "reveals": REVEALS,
        "fade": FADE_SECONDS,
    }
    return (
        "// Generated by scripts/profile_sculpture.py\nexport default "
        + json.dumps(model, separators=(",", ":"))
        + ";\n"
    )


WIDTH = 846
COMPACT_WIDTH = 356
STEP_MS = 30
AA = 3
HEIGHT = 306
BG = "#020305"


def render_still(blocks):
    return "\n".join(
        [
            '<svg xmlns="http://www.w3.org/2000/svg" width="846" height="306" viewBox="-423 -153 846 306" role="img">',
            "<title>Three views of the same 559 blocks</title>",
            "<defs>",
            *diagrams(blocks),
            "</defs>",
            '<rect x="-423" y="-153" width="846" height="306" rx="9" fill="#020305"/>',
            '<use href="#view2" x="-246"/>',
            '<use href="#view0" transform="scale(2.5)"/>',
            '<use href="#view1" x="246"/>',
            "</svg>",
            "",
        ]
    )


def frames():
    """Three centiseconds per frame while moving. Store each stationary pose just once."""
    for i, ((t0, a0, b0), (t1, a1, b1)) in enumerate(pairwise(STOPS)):
        steps = round((t1 - t0) * 1000 / STEP_MS)
        assert abs(steps * STEP_MS - (t1 - t0) * 1000) < 1e-6
        reveal = next((r for r in REVEALS if r[0] == i), None)
        if (a0, b0) == (a1, b1) and not reveal:
            yield a0, b0, None, steps * STEP_MS
            continue
        for n in range(steps):
            t = n / steps
            t = t * t * (3 - 2 * t)
            guides = None
            if reveal:
                alpha = min(1, min(n, steps - n) * STEP_MS / (FADE_SECONDS * 1000))
                if alpha:
                    guides = (*reveal[1:], alpha)
            yield a0 + (a1 - a0) * t, b0 + (b1 - b0) * t, guides, STEP_MS


def blend(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def palette():
    # A shared palette prevents flicker and avoids dithering in the 3D edges.
    colors = [
        ImageColor.getrgb(c) for c in (BG, *COLORS, "#ffffff", "#22252d", "#c3c4c6")
    ]
    for a, b in combinations(colors[:5], 2):
        levels = 9 if b == (255, 255, 255) else 5
        colors.extend(blend(a, b, t / levels) for t in range(1, levels))
    image = Image.new("P", (1, 1))
    image.putpalette([v for rgb in colors for v in rgb])
    return image


def background(width):
    img = Image.new("RGB", (width, HEIGHT), BG)
    pen = ImageDraw.Draw(img)
    for x in range(width // 2 % 21, width, 21):
        for y in range(HEIGHT // 2 % 21, HEIGHT, 21):
            pen.point((x, y), fill="#22252d")
    return img


def surface(blocks):
    # Back-to-front order is constant in our camera octant. Omit internal faces.
    cells = set(blocks)
    return [
        ((x - 13, y - 13, z - 13), face, "#fff" if (x, y, z) == MARK else COLORS[face])
        for x, y, z in blocks
        for face, neighbor in enumerate(((x, y, z - 1), (x + 1, y, z), (x, y - 1, z)))
        if neighbor not in cells
    ]


def draw_blocks(img, faces, axes):
    # Supersample just the moving center of the image.
    side = HEIGHT * AA
    crop = img.crop(((img.width - HEIGHT) // 2, 0, (img.width + HEIGHT) // 2, HEIGHT))
    plane = crop.resize((side, side), Image.Resampling.NEAREST)
    pen = ImageDraw.Draw(plane)
    x, y, z = axes
    polys = []
    for h, v, n, d in ((x, y, z, -1), (z, y, x, 1), (x, z, y, -1)):
        polys.append(
            [
                (
                    5 * AA * (i * h[0] + j * v[0] + d * n[0]),
                    5 * AA * (i * h[1] + j * v[1] + d * n[1]),
                )
                for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]
            if abs(h[0] * v[1] - h[1] * v[0]) > 0.00001
            else []
        )
    for (i, j, k), face, color in faces:
        if not polys[face]:
            continue
        cx = side / 2 + 10 * AA * (i * x[0] + k * z[0])
        cy = side / 2 + 10 * AA * (i * x[1] + j * y[1] + k * z[1])
        pen.polygon(
            [(round(cx + a), round(cy + b)) for a, b in polys[face]], fill=color
        )
    mx, my = marker(axes)
    halo = ImageDraw.Draw(plane, "RGBA")
    a, b = side / 2 + mx * AA, side / 2 + my * AA
    for radius in range(15, 4, -1):
        halo.ellipse(
            (a - radius * AA, b - radius * AA, a + radius * AA, b + radius * AA),
            fill=(255, 255, 255, 4 + 2 * (15 - radius)),
        )
    img.paste(
        plane.resize((HEIGHT, HEIGHT), Image.Resampling.BOX),
        ((img.width - HEIGHT) // 2, 0),
    )


def draw_guides(img, axes, views, left, right, alpha):
    mx, my = marker(axes)
    mx += img.width / 2
    my += HEIGHT / 2
    layer = img.copy()
    pen = ImageDraw.Draw(layer)
    for direction, i in ((-1, left), (1, right)):
        x = img.width // 2 + direction * 226
        y = HEIGHT // 2
        for col, row in views[i]:
            a, b = x + 4 * (col - 13), y + 4 * (row - 13)
            pen.rectangle((a - 2, b - 2, a + 1, b + 1), fill=COLORS[i])
        _, col, row = rays(MARK)[i]
        a, b = x + 4 * (col - 13), y + 4 * (row - 13)
        pen.rectangle((a - 5, b - 5, a + 4, b + 4), fill=BG)
        d = hypot(mx - a, my - b)
        dx, dy = (mx - a) / d, (my - b) / d
        pen.line((a, b, mx - 11 * dx, my - 11 * dy), fill=BG, width=3)
        for t in range(5, int(d) - 11, 5):
            pen.line(
                (a + t * dx, b + t * dy, a + (t + 2) * dx, b + (t + 2) * dy),
                fill="#c3c4c6",
            )
        pen.rectangle((a - 3, b - 3, a + 2, b + 2), fill="white")
    pen.ellipse((mx - 11, my - 11, mx + 11, my + 11), outline="#c3c4c6")
    return Image.blend(img, layer, alpha)


def gifs(blocks):
    base = background(WIDTH)
    margin = (WIDTH - COMPACT_WIDTH) // 2
    views = [{rays(p)[i][1:] for p in blocks} for i in range(3)]
    pal = palette()
    faces = surface(blocks)
    images = {"push-pull": [], "push-pull-small": []}
    durations = []
    for yaw, pitch, guide, ms in frames():
        axes = basis(yaw, pitch)
        img = base.copy()
        draw_blocks(img, faces, axes)
        small = img.crop((margin, 0, margin + COMPACT_WIDTH, HEIGHT))
        if guide:
            img = draw_guides(img, axes, views, *guide)
        images["push-pull"].append(img.quantize(palette=pal, dither=Image.Dither.NONE))
        images["push-pull-small"].append(
            small.quantize(palette=pal, dither=Image.Dither.NONE)
        )
        durations.append(ms)
    # The four corners never move. Keep them transparent on both GitHub themes.
    palette_rgb = pal.getpalette()
    transparent = len(palette_rgb) // 3
    for name, frameset in images.items():
        w, h = frameset[0].size
        corners = Image.new("1", (w, h), 1)
        ImageDraw.Draw(corners).rounded_rectangle(
            (0, 0, w - 1, h - 1), radius=9, fill=0
        )
        for frame in frameset:
            frame.putpalette(palette_rgb + [0, 0, 0])
            frame.paste(transparent, mask=corners)
        dest = OUTPUT.with_name(name + ".gif")
        frameset[0].save(
            dest,
            save_all=True,
            append_images=frameset[1:],
            duration=durations,
            loop=0,
            disposal=1,
            optimize=True,
            transparency=transparent,
        )
        print(dest, dest.stat().st_size)


if __name__ == "__main__":
    cells = sculpture()
    OUTPUT.write_text(render_still(cells))
    DATA.write_text(viewer_data(cells))
    gifs(cells)
