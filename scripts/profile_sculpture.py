"""Generate three views of one profile sculpture. Run with Python 3.10+."""

from math import hypot
from pathlib import Path

README = Path(__file__).resolve().parents[1] / "README.md"
START = "<!-- sculpture:start -->"
END = "<!-- sculpture:end -->"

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

    # An unbroken frame guarantees a witness in the other two silhouettes
    # for every filled pixel, even if the three drawings are unrelated.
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


def voxels():
    front, right, top = (silhouette(w) for w in ("PUSH", "PULL", "YASH"))
    n = N - 1
    cells = {
        (x, y, z)
        for x in range(N)
        for y in range(N)
        for z in range(N)
        if (x, n - z) in front and (y, n - z) in right and (x, n - y) in top
    }
    # At shared edges the three frames provide the same witness. Keep the
    # camera-facing shell and clear everything behind it. This prevents far
    # copies of the letters bleeding through under perspective projection.
    cells = {p for p in cells if p[1] == 0 or p[0] == n or p[2] == n}
    assert {(x, n - z) for x, y, z in cells} == front
    assert {(y, n - z) for x, y, z in cells} == right
    assert {(x, n - y) for x, y, z in cells} == top
    return cells


def facets(cells):
    """Tile exposed coplanar faces with rectangles to keep the Markdown small."""
    for axis in range(3):
        a, b = (axis + 1) % 3, (axis + 2) % 3
        for sign in (-1, 1):
            normal = tuple(sign if axis == j else 0 for j in range(3))
            planes = {}
            for pos in cells:
                neighbor = tuple(x + y for x, y in zip(pos, normal))
                if neighbor not in cells:
                    plane = pos[axis] + int(sign > 0)
                    planes.setdefault(plane, set()).add((pos[a], pos[b]))
            for plane, pixels in sorted(planes.items()):
                while pixels:
                    i, j = min(pixels)
                    w = h = 1
                    while (i + w, j) in pixels:
                        w += 1
                    while all((u, j + h) in pixels for u in range(i, i + w)):
                        h += 1
                    for u in range(i, i + w):
                        for v in range(j, j + h):
                            pixels.remove((u, v))
                    corners = []
                    for u, v in [(0, 0), (w, 0), (w, h), (0, h)]:
                        p = [0, 0, 0]
                        p[axis], p[a], p[b] = plane, i + u, j + v
                        corners.append(p)
                    if sign < 0:
                        corners.reverse()
                    # A flat blue face catches a white highlight just when
                    # the word comes into focus. Inset the middle of the stroke
                    # without moving any of its four boundary edges.
                    if (axis, sign, plane) in {(0, 1, N), (1, -1, 0), (2, 1, N)}:
                        r = min(w, h) / 2
                        inset = min(0.68, r * 0.65)
                        ridge = []
                        for p in corners:
                            u = p.copy()
                            u[a] += r if p[a] == i else -r
                            u[b] += r if p[b] == j else -r
                            u[axis] -= inset * sign
                            ridge.append(u)
                        for k in range(4):
                            yield corners[k - 1], corners[k], ridge[k]
                            if ridge[k] != ridge[k - 1]:
                                yield corners[k - 1], ridge[k], ridge[k - 1]
                    else:
                        for side in (1, 2):
                            yield corners[0], corners[side], corners[side + 1]


def unit_normal(p, q, r):
    a, b, c = (v - u for u, v in zip(p, q))
    x, y, z = (v - u for u, v in zip(p, r))
    n = (b * z - c * y, c * x - a * z, a * y - b * x)
    length = hypot(*n)
    assert length > 0
    return tuple(v / length for v in n)


def stl():
    lines = ["solid sculpture"]
    for triangle in facets(voxels()):
        lines.append(
            "facet normal {:.5g} {:.5g} {:.5g}".format(*unit_normal(*triangle))
        )
        lines.append("outer loop")
        lines.extend(
            "vertex {:g} {:g} {:g}".format(*(2 * i for i in v)) for v in triangle
        )
        lines.extend(["endloop", "endfacet"])
    return "\n".join(lines + ["endsolid sculpture"])


def section():
    return f"""{START}
**PUSH / PULL** · Drag to turn the skyline into a chip. Look down from above for a third word.

```stl
{stl()}
```
{END}"""


def main():
    before, _, tail = README.read_text().partition(START)
    if tail and END not in tail:
        raise ValueError("Missing end marker")
    README.write_text(
        before.rstrip()
        + "\n\n"
        + section()
        + "\n"
        + tail.partition(END)[2].lstrip("\n")
    )


if __name__ == "__main__":
    main()
