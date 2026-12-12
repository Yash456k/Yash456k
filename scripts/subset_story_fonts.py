"""Rebuild the small fonts used only by the README illustrations.

After changing showcase text, run scripts/showcase.py, then this script
(with fonttools and brotli installed), then scripts/showcase.py again.
The nightly job uses the checked-in WOFF2s and needs no extra packages.
"""

from pathlib import Path
from xml.etree import ElementTree

from fontTools import subset
from fontTools.ttLib import TTFont

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FACES = {"roman": "newsreader.woff2", "italic": "newsreader-italic.woff2", "": "dmsans-400.woff2"}


def main():
    # Tomorrow's totals and number of active days may introduce new digits.
    glyphs = {"roman": set("0123456789,"), "italic": set(), "": set("0123456789")}
    for path in sorted((ASSETS / "stories").glob("*.svg")):
        for node in ElementTree.parse(path).iter("{http://www.w3.org/2000/svg}text"):
            face = node.get("class", "")
            if face in glyphs:
                glyphs[face].update(node.text or "")

    output = ASSETS / "fonts" / "stories"
    output.mkdir(exist_ok=True)
    for face, filename in FACES.items():
        with TTFont(output.parent / filename, recalcTimestamp=False) as font:
            if not glyphs[face] or not all(ord(c) in font.getBestCmap() for c in glyphs[face]):
                raise ValueError(f"Check the generated labels for {filename}")
            sub = subset.Subsetter()
            sub.populate(text="".join(sorted(glyphs[face])))
            sub.subset(font)
            font.save(output / filename)


if __name__ == "__main__":
    main()
