"""Build the responsive skies and a draggable optical sculpture in GitHub Markdown."""

import re
from pathlib import Path

from platform_sky import ART, SKIES, scene

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://raw.githubusercontent.com/Yash456k/Yash456k/refs/heads/main/platform-zero/art/"
START = "<!-- platform-zero:start -->"
END = "<!-- platform-zero:end -->"
LETTERS = {
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
}


def bars(word, i):
    row = "0".join(LETTERS[c][i] for c in word)
    return [(m.start(), m.end()) for m in re.finditer("1+", row)]


# Top-to-bottom lettering, one horizontal slab per row. Intersect the extruded
# letters of both words. From the front only the x projection is visible.
BOXES = [
    (x, X, i, i + 1, z, Z)
    for i in reversed(range(7))
    for x, X in reversed(bars("PUSH", i))
    for z, Z in bars("PULL", i)
]


def voxels():
    # A true surface mesh, with the faces shared by two voxels removed.
    cells = {
        (a, b, 6 - i)
        for x, X, i, _, z, Z in BOXES
        for a in range(x, X)
        for b in range(z, Z)
    }
    assert {(a, 6 - c) for a, b, c in cells} == {
        (a, i) for i in range(7) for x, X in bars("PUSH", i) for a in range(x, X)
    }
    assert {(b, 6 - c) for a, b, c in cells} == {
        (b, i) for i in range(7) for z, Z in bars("PULL", i) for b in range(z, Z)
    }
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
                    for side in (1, 2):
                        yield normal, (corners[0], corners[side], corners[side + 1])


def stl():
    lines = ["solid cargo"]
    for normal, triangle in facets(voxels()):
        lines.append("facet normal {} {} {}".format(*normal))
        lines.append("outer loop")
        lines.extend("vertex {} {} {}".format(*v) for v in triangle)
        lines.extend(["endloop", "endfacet"])
    return "\n".join(lines + ["endsolid cargo"])


def panorama():
    srcs = [
        ("(prefers-color-scheme: dark) and (max-width: 720px)", "eclipse"),
        ("(prefers-color-scheme: dark) and (max-width: 1100px)", "violet"),
        ("(prefers-color-scheme: dark)", "night"),
        ("(max-width: 720px)", "dusk"),
        ("(max-width: 1100px)", "amber"),
    ]
    choices = "\n".join(
        f'  <source media="{mq}" srcset="{BASE}{sky}.svg">' for mq, sky in srcs
    )
    return f'''<picture>
{choices}
  <img src="{BASE}day.svg" width="100%" alt="Platform Zero. A little red train crosses a lake beneath a ringed planet.">
</picture>'''


def section():
    return f"""{START}
{panorama()}

**Platform Zero** · Resize the window to change the sky.

**Lost cargo** · Drag the sculpture. Two sides spell different words.

```stl
{stl()}
```
{END}"""


def main():
    ART.mkdir(parents=True, exist_ok=True)
    for i, name in enumerate(SKIES):
        (ART / (name + ".svg")).write_text(scene(name, i) + "\n")
    readme = ROOT / "README.md"
    before, _, tail = readme.read_text().partition(START)
    if tail and END not in tail:
        raise ValueError("Missing end marker")
    readme.write_text(
        before.rstrip()
        + "\n\n"
        + section()
        + "\n"
        + tail.partition(END)[2].lstrip("\n")
    )


if __name__ == "__main__":
    main()
