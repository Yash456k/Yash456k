"""Rebuild the README animation and the interactive viewer data with Python 3.10+."""

import json
from collections import Counter, defaultdict
from itertools import pairwise, product
from math import cos, hypot, radians, sin
from pathlib import Path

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
STOPS = [
    (0, 0, 0),
    (2.65, 0, 0),
    (4.25, 41, 23),
    (6.25, 41, 23),
    (7.85, 90, 0),
    (10.45, 90, 0),
    (12.10, 52, 40),
    (14.1, 52, 40),
    (15.9, 0, 90),
    (18.5, 0, 90),
    (20.1, 12, 43),
    (22.1, 12, 43),
    (23.7, 0, 0),
    (24, 0, 0),
]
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


def poses():
    yield STOPS[0]
    for (t0, a0, b0), (t1, a1, b1) in pairwise(STOPS):
        if (a0, b0) == (a1, b1):
            yield t1, a1, b1
            continue
        for i in range(1, 14):
            t = i / 13
            blend = t * t * (3 - 2 * t)
            yaw = a0 + (a1 - a0) * blend
            pitch = b0 + (b1 - b0) * blend
            yield t0 + (t1 - t0) * t, yaw, pitch


def basis(a, b):
    s, c = sin(radians(a)), cos(radians(a))
    u, v = sin(radians(b)), cos(radians(b))
    zoom = min(1, 1.04 / max(c + s, v + u * (s + c)))
    return (zoom * c, zoom * s * u), (0, zoom * v), (zoom * s, -zoom * c * u)


def num(n):
    return f"{n:.5f}".rstrip("0").rstrip(".") if abs(n) > 0.000005 else "0"


# In these coordinates the eye always lies toward increasing x, y and z.
# The three keys are the side, top and front of the cube respectively.
FACE_COLOR = (COLORS[1], COLORS[2], COLORS[0])


def exposed(blocks):
    """Emit just the surfaces that can face the camera throughout the loop."""
    last = N - 1
    cells = {(x, last - y, last - z) for x, y, z in blocks}
    for cell in sorted(cells):
        for axis in range(3):
            adjacent = list(cell)
            adjacent[axis] += 1
            if tuple(adjacent) not in cells:
                yield cell, axis


def behind(face, other):
    """Can a ray in the viewing octant hit face and then other on its way out?"""
    p, normal = face
    q, _ = other
    # Unit squares occupy the high boundary of each cell on their normal axis.
    # Touching edges do not occlude one another. Each dependency strictly
    # increases the sum of the three integer cell coordinates, so no cycles.
    return q[normal] > p[normal] and q[0] >= p[0] and q[1] >= p[1] and q[2] >= p[2]


def plane_batches(blocks):
    """Partition surfaces by draw order before merging coplanar runs."""
    faces = list(exposed(blocks))
    deps = [{i for i, f in enumerate(faces) if behind(f, g)} for g in faces]
    todo = set(range(len(faces)))
    while todo:
        ready = defaultdict(list)
        for i in sorted(todo):
            if deps[i].isdisjoint(todo):
                point, axis = faces[i]
                ready[axis, point[axis]].append(i)
        plane = max(ready, key=lambda key: (len(ready[key]), -key[1], -key[0]))
        indices = ready[plane]
        todo.difference_update(indices)
        # Separate the white marker so it keeps its original material.
        by_color = defaultdict(set)
        for i in indices:
            (x, y, z), axis = faces[i]
            p = x, N - 1 - y, N - 1 - z
            color = "#fff" if p == MARK else FACE_COLOR[axis]
            _, u, v = rays(p)[(1, 2, 0)[axis]]
            by_color[color].add((u, v))
        for color, pixels in by_color.items():
            yield plane, color, pixels


def rectangles(pixels):
    """Pack adjacent squares. A small overlap prevents antialiasing seams."""
    todo = set(pixels)
    parts = []
    while todo:
        u, v = min(todo)
        w = h = 1
        while (u + w, v) in todo:
            w += 1
        while all((u + t, v + h) in todo for t in range(w)):
            h += 1
        todo.difference_update(product(range(u, u + w), range(v, v + h)))
        left = u * 10 - N * 5 - 0.2
        top = v * 10 - N * 5 - 0.2
        width = w * 10 + 0.4
        height = h * 10 + 0.4
        parts.append(f"M{left:g} {top:g}h{width:g}v{height:g}h-{width:g}Z")
    return "".join(parts)


def plane_matrix(plane, axes):
    """A fixed transform for every surface on this plane at a camera keyframe."""
    axis, layer = plane
    x, y, z = axes
    h, v, normal = [
        (z, y, x),
        (x, tuple(-r for r in z), tuple(-r for r in y)),
        (x, y, tuple(-r for r in z)),
    ][axis]
    depth = 10 * (layer + 1 - N / 2)
    return (*h, *v, *(depth * r for r in normal))


def marker(axes):
    return tuple(
        sum((v - N // 2) * 10 * axis[k] for v, axis in zip(MARK, axes)) for k in (0, 1)
    )


def animations(planes):
    # Bake camera math at build time. All paths at the same depth and
    # orientation share a timeline. No per-block CSS variables or SVG clones.
    frames = [
        (num(round(sec * 100 / STOPS[-1][0], 3)), basis(a, b)) for sec, a, b in poses()
    ]
    for plane, name in [*planes.items(), (None, "halo")]:
        yield f".{name}{{animation:{name} {STOPS[-1][0]}s linear infinite}}"
        yield "@keyframes " + name + "{"
        for pct, axes in frames:
            if plane is None:
                x, y = marker(axes)
                transform = f"translate({x:.1f}px,{y:.1f}px)"
            else:
                coeffs = ",".join(
                    num(round(v, 4 if i < 4 else 2))
                    for i, v in enumerate(plane_matrix(plane, axes))
                )
                transform = f"matrix({coeffs})"
            yield f"{pct}%{{transform:{transform}}}"
        yield "}"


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


def reveal_css():
    for idx, _, _ in REVEALS:
        start = STOPS[idx][0]
        end = STOPS[idx + 1][0]
        yield f".reveal{idx}{{animation:show{idx} {STOPS[-1][0]}s linear infinite}}"
        yield f"@keyframes show{idx}{{"
        for sec, op in [
            (0, 0),
            (start, 0),
            (start + 0.32, 1),
            (end - 0.32, 1),
            (end, 0),
            (STOPS[-1][0], 0),
        ]:
            yield f"{num(sec * 100 / STOPS[-1][0])}%{{opacity:{op}}}"
        yield "}"


def guides():
    for idx, left, right in REVEALS:
        _, a, b = STOPS[idx]
        px, py = marker(basis(a, b))
        yield f'<g class="reveal{idx}" opacity="0">'
        for side, face in [(-1, left), (1, right)]:
            x = side * 226
            _, u, v = rays(MARK)[face]
            ax, ay = x + (u - 13) * 4, (v - 13) * 4
            length = hypot(px - ax, py - ay)
            dx, dy = (px - ax) / length, (py - ay) / length
            d = f"M{ax + 4 * dx:.1f} {ay + 4 * dy:.1f}L{px - 11 * dx:.1f} {py - 11 * dy:.1f}"
            yield f'<use href="#view{face}" x="{x}"/>'
            yield f'<path d="{d}" fill="none" stroke="#010305" opacity=".8" stroke-width="2.7"/>'
            yield f'<path d="{d}" fill="none" stroke="#fff" opacity=".8" stroke-width="1.15" stroke-dasharray="2 3"/>'
        yield f'<circle cx="{px:.1f}" cy="{py:.1f}" r="11" stroke="white" fill="none" opacity=".75"/>'
        yield "</g>"


def render(blocks):
    batches = list(plane_batches(blocks))
    planes = {key: f"p{key[0]}_{key[1]}" for key in sorted({p for p, _, _ in batches})}
    out = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%" role="img">
<title>PUSH / PULL · Yash Khambhatta</title>
<desc>The same blocks seen from the front, right and above. Follow the white block through PUSH, PULL and YASH.</desc>
<defs>
<pattern id="stars" width="21" height="21" patternUnits="userSpaceOnUse"><circle cx="10.5" cy="10.5" r=".7" fill="#30333c"/></pattern>
<radialGradient id="glow"><stop stop-color="#fff" stop-opacity=".64"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
""",
        *diagrams(blocks),
        """</defs>
<style>
@media(max-width:579px){.guides{display:none}}
.art{display:none}
@media (prefers-reduced-motion:no-preference){
.art{display:inline}
.still{display:none}""",
        *animations(planes),
        *reveal_css(),
        """ }
</style>
<rect width="100%" height="100%" rx="9" fill="#020305"/>
<rect width="100%" height="100%" rx="9" fill="url(#stars)" opacity=".72"/>
<svg width="100%" height="100%" viewBox="-153 -153 306 306" overflow="visible">""",
    ]
    out.append(
        '<g class="still"><use href="#view0" transform="scale(2.5)"/><g class="guides"><use href="#view2" x="-226"/><use href="#view1" x="226"/></g></g>'
    )
    out.append('<g class="art">')
    for plane, color, pixels in batches:
        out.append(
            f'<path class="{planes[plane]}" fill="{color}" d="{rectangles(pixels)}"/>'
        )
    out.append('<circle class="halo" r="15" fill="url(#glow)"/>')
    out.extend(['<g class="guides">', *guides(), "</g></g></svg></svg>"])
    return "\n".join(out) + "\n"


def viewer_data(blocks):
    # Base-27 indices preserve the same drawing order as the SVG.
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
    }
    return (
        "// Generated by scripts/profile_sculpture.py\nexport default "
        + json.dumps(model, separators=(",", ":"))
        + ";\n"
    )


if __name__ == "__main__":
    cells = sculpture()
    OUTPUT.write_text(render(cells))
    DATA.write_text(viewer_data(cells))
    print(len(cells), "fixed blocks")
