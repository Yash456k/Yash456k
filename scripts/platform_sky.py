"""Generate the Platform Zero landscape states with the Python standard library."""

from itertools import pairwise
from pathlib import Path
from random import Random

ART = Path(__file__).resolve().parents[1] / "platform-zero" / "art"
# Three exposures for each of the two skies. Near silhouettes are deliberately cool.
SKIES = {
    # zenith, middle, horizon, disc top / bottom, ring, distant rock, middle, near, ink, light
    "day": "27668c 73c6cd fff2cc fffbe1 ffd693 fff6d9 82afb6 487f92 28566a 102f43 fff1b6",
    "amber": "673c66 ed8c73 ffd787 fffbc2 ffb458 ffd192 bd6e68 864e64 4e4059 211f35 ffe293",
    "dusk": "242755 9466a6 ffaf79 ffe9a5 fa907a ffcaa4 9a6498 5a4a83 333863 141831 ffd085",
    "night": "080e2a 253771 66c4ca bffff5 5a65ac 9be7e5 42619b 2d4780 192956 090e25 ffd890",
    "violet": "130e32 543a8a ff92a3 fdd3ca a171d5 f7c4ea 754a91 473875 252556 100e2b ffd387",
    "eclipse": "080b1b 482342 ea6440 211631 060817 ffaf79 87384d 542641 291932 090918 ffbd72",
}


def scene(name, seq):
    top, mid, haze, sun, shadow, ring, far, middle, near, ink, lamp = [
        "#" + x for x in SKIES[name].split()
    ]
    night = seq >= 3
    eclipse = name == "eclipse"
    stars = name not in ("day", "amber")
    rnd = Random(9232)
    svg = []
    emit = svg.append

    def gradient(key, colors, radial=False):
        tag = "radialGradient" if radial else "linearGradient"
        axis = "" if radial else ' x2="0" y2="1"'
        emit(f'<{tag} id="{key}"{axis}>')
        for stop, color, opacity in colors:
            emit(
                f'<stop offset="{stop}" stop-color="{color}" stop-opacity="{opacity}"/>'
            )
        emit(f"</{tag}>")

    def path(d, fill, extra=""):
        emit(f'<path fill="{fill}" d="{d}" {extra}/>')

    def rect(x, y, w, h, color, extra=""):
        emit(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" {extra}/>')

    def dot(x, y, r, color, extra=""):
        emit(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" {extra}/>')

    def use(ref, x, y, w, h, extra=""):
        emit(
            f'<use href="#{ref}" transform="translate({x} {y}) scale({w} {h})" {extra}/>'
        )

    emit(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 480" width="1200" height="480" role="img">
<title>Platform Zero · {name}</title>
<desc>A train crosses a high viaduct toward a lamplit station. Beyond it a ringed planet hangs over a mountain lake.</desc>
<style>
@keyframes train{{from{{transform:translateX(-395px)}}to{{transform:translateX(1250px)}}}}
@keyframes sky{{to{{transform:translateX(68px)}}}}
@keyframes glow{{0%,100%{{opacity:1}}50%{{opacity:.26}}}}
@keyframes ripple{{to{{transform:translateX(11px)}}}}
@keyframes meteor{{0%,78%{{opacity:0;transform:translate(0,0)}}79%{{opacity:.86}}86%,100%{{opacity:0;transform:translate(-260px,83px)}}}}
.train{{animation:train 29s linear -12s infinite}}
.cloud{{animation:sky 44s ease-in-out infinite alternate}}
.pulse{{animation:glow 3.2s ease-in-out infinite}}
.water{{animation:ripple 3s ease-in-out infinite alternate}}
.shoot{{animation:meteor 12s linear -4s infinite}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.train{{transform:translateX(307px)}}.shoot{{opacity:0}}}}
</style><defs>""")
    gradient("sky", [(0, top, 1), (0.39, mid, 1), (0.68, haze, 1), (1, haze, 1)])
    gradient("lake", [(0, haze, 1), (0.52, middle, 1), (1, near, 1)])
    gradient("moon", [(0, sun, 1), (0.6, shadow, 1), (1, mid, 1)])
    gradient("nimbus", [(0, ring, 0.94), (0.45, ring, 0.34), (1, ring, 0)], True)
    gradient("fire", [(0, lamp, 0.9), (0.24, lamp, 0.3), (1, lamp, 0)], True)
    gradient("beam", [(0, lamp, 0.08), (1, lamp, 0.48)])
    gradient("mist", [(0, haze, 0), (1, haze, 0.58)])
    gradient("rock", [(0, ink, 1), (1, near, 1)])
    emit('<g id="tree">')
    path(
        "M-1 0v-44h2V0M0-62l-6 18 3-1-7 14 5-2-9 15 7-3-10 14 17-4 15 4-9-13 7 3-9-16 6 2-7-15 3 2Z",
        "currentColor",
    )
    emit("</g>")
    path("M0-5L1-1 5 0 1 1 0 5-1 1-5 0-1-1Z", ring, 'id="spark"')
    path("M0 0q5-4 12 2q4-6 11-6Q16-2 12 5Q6 0 0 0Z", ink, 'id="bird"')
    path("M0 0h-34q-3-5-14-4q-12-11-26 0q-9-2-14 3l-43 2h154Z", haze, 'id="cloud"')
    # One railway span, with a continuous deck and diagonal braces.
    emit(f'<g id="span" fill="{ink}">')
    path("M0 0H120V9Q64 10 64 79V122H56V79Q56 10 0 9Z", ink)
    path(
        "M0 13H116M30 13V4m60 9V4M51 33H69M51 37H69M51 80H69",
        "none",
        f'stroke="{ink}" stroke-width="2"',
    )
    path("M60 26v102", "none", f'stroke="{near}" stroke-width="3"')
    emit('</g><g id="car">')
    rect(0, -29, 99, 25, ink, 'rx="5"')
    rect(3, -27, 94, 6, "#d8503b", 'rx="2"')
    rect(0, -11, 99, 4, "#bf483e")
    for x in range(7, 94, 10):
        rect(x, -20, 7, 7, lamp if x % 4 == 3 else "#ef9151", 'rx="1"')
    rect(0, -4, 102, 2, ink)
    for x in (10, 18, 80, 88):
        dot(x, -3, 3, ink)
    emit("</g></defs>")
    rect(0, 0, 1200, 480, "url(#sky)")
    if stars:
        for i in range(4):
            emit(
                f'<g fill="{sun if not eclipse else ring}" opacity="{(0.34, 0.48, 0.72, 0.92)[i]}">'
            )
            d = "".join(
                f"M{rnd.randrange(1200)} {rnd.randrange(248)}h{1 + i % 2}v{1 + i % 2}h-{1 + i % 2}Z"
                for _ in range(88)
            )
            path(d, ring)
            emit("</g>")
        for x, y, z in [
            (107, 83, 0.85),
            (624, 123, 1.35),
            (711, 53, 0.81),
            (803, 182, 1),
            (1075, 115, 0.8),
            (1170, 64, 1.5),
            (218, 176, 0.9),
            (467, 39, 1),
            (537, 153, 0.65),
            (939, 72, 1.2),
        ]:
            use("spark", x, y, z, z, 'class="pulse"' if z > 1 else "")
        path("M865 47l-135 44 14-7Z", ring, 'class="shoot"')
    # Shift the orbit toward the ridge as the window narrows.
    x, y, r = [
        (327, 142, 88),
        (399, 167, 100),
        (470, 217, 116),
        (325, 157, 101),
        (395, 161, 116),
        (465, 163, 105),
    ][seq]
    emit(f'<g transform="translate({x} {y})">')
    dot(0, 0, 312, "url(#nimbus)")
    emit(f'<g transform="rotate(-16)" fill="none" stroke="{ring}">')
    for radius, thickness, opacity in (
        (r + 58, 1, 0.6),
        (r + 72, 4, 0.45),
        (r + 87, 13, 0.4),
        (r + 108, 2, 0.75),
        (r + 132, 1, 0.35),
    ):
        emit(
            f'<ellipse rx="{radius}" ry="{int(radius * 0.177)}" stroke-width="{thickness}" opacity="{opacity}"/>'
        )
    emit("</g>")
    dot(0, 0, r, "url(#moon)", f'stroke="{ring}" stroke-width="{3 if eclipse else 1}"')
    if eclipse:
        dot(0, 0, r - 2, top)
        dot(-76, -72, 32, "url(#fire)", 'class="pulse"')
    else:
        emit(
            f'<clipPath id="orb"><circle r="{r}"/></clipPath><g clip-path="url(#orb)" transform="rotate(-16)">'
        )
        for k in range(21):
            dy = -r + 9 * k
            path(
                f"M-126 {dy}q125 34 252 0v{1 + int(k % 4 == 1) * 3}q-126 34-252 0Z",
                sun,
                f'opacity="{0.15 if k % 4 else 0.28}"',
            )
        emit("</g>")
    emit(f'<g transform="rotate(-16)" fill="none" stroke="{ring}">')
    for radius, thickness, opacity in (
        (r + 58, 1, 0.65),
        (r + 73, 4, 0.65),
        (r + 88, 13, 0.68),
        (r + 108, 2, 0.83),
        (r + 132, 1, 0.45),
    ):
        emit(
            f'<path d="M-{radius} 0a{radius} {int(radius * 0.177)} 0 0 0 {2 * radius} 0" stroke-width="{thickness}" opacity="{opacity}"/>'
        )
    emit("</g></g>")
    # The smaller satellite only appears in the second sky.
    if night:
        dot(728, 96, 23, "url(#moon)")
        dot(736, 92, 21, top, 'opacity=".68"')
        path("M584 179Q739 56 908 52", "none", f'stroke="{ring}" opacity=".28"')
    emit('<g class="cloud">')
    for px, py, scale in [
        (60, 156, 2),
        (196, 169, 1.4),
        (302, 205, 1.1),
        (562, 208, 2.1),
        (652, 192, 0.94),
        (941, 131, 1.8),
        (1119, 116, 1.3),
        (1265, 124, 1),
    ]:
        use("cloud", px, py, scale, scale, f'opacity="{0.21 if night else 0.43}"')
    emit("</g>")
    for x1, y1, a in (
        (675, 155, 0.75),
        (655, 170, 0.43),
        (710, 159, 0.6),
        (739, 149, 0.4),
    ):
        use("bird", x1, y1, a, a)
    # A broken ridgeline, with shaded faces and patches of snow.
    rnd = Random(27)
    ridge = [
        (0, 164),
        (83, 210),
        (108, 200),
        (172, 251),
        (215, 235),
        (304, 265),
        (338, 246),
        (444, 276),
        (484, 252),
        (529, 265),
        (610, 206),
        (642, 224),
        (734, 161),
        (768, 189),
        (801, 181),
        (910, 253),
        (959, 213),
        (1054, 244),
        (1172, 150),
        (1200, 171),
    ]

    def edge(points, noise):
        d = f"M{points[0][0]} {points[0][1]}"
        for (u, v), (x, y) in pairwise(points):
            for xx in range(u + 6, x, 6):
                d += f"L{xx} {round(v + (y - v) * (xx - u) / (x - u) + rnd.uniform(-noise, noise))}"
            d += f"L{x} {y}"
        return d

    path(edge(ridge, 4) + "V352H0Z", far)
    path(
        "M734 161l-16 45 12-10-12 30 33-11 38 29-20-55-6-3ZM610 206l-6 20-20 18 43-10 20-10ZM1172 150l-41 66 44-16 25 12v-41Z",
        middle,
        'opacity=".55"',
    )
    path(
        "M664 211l70-50-14 31 1-14-24 23 5-11ZM564 241l46-35-9 17-5-4ZM1133 182l39-32-14 20-1-7Z",
        haze,
        'opacity=".8"',
    )
    rect(0, 226, 1200, 111, "url(#mist)")
    path(
        edge(
            [
                (0, 193),
                (135, 260),
                (215, 233),
                (290, 279),
                (379, 296),
                (458, 285),
                (530, 306),
                (654, 249),
                (726, 259),
                (794, 218),
                (912, 263),
                (1058, 201),
                (1200, 209),
            ],
            3,
        )
        + "V352H0Z",
        middle,
        'opacity=".76"',
    )
    rect(0, 279, 1200, 68, "url(#mist)")
    rect(0, 333, 1200, 147, "url(#lake)")
    # Fragmented reflection on the lake.
    emit('<g class="water">')
    for i in range(65):
        yy = rnd.randrange(335, 470)
        xx = x + rnd.randrange(-80, 85)
        rect(
            xx,
            yy,
            rnd.randrange(8, 94),
            rnd.choice([1, 1, 2]),
            ring,
            f'opacity="{rnd.choice([0.2, 0.35, 0.55, 0.65])}"',
        )
    for i in range(3):
        path(
            "".join(
                f"M{rnd.randrange(40, 965)} {rnd.randrange(346, 465)}h{rnd.randrange(3, 78)}v1h-1Z"
                for _ in range(45)
            ),
            haze,
            'opacity=".31"',
        )
    emit("</g>")
    for pts in [
        [
            (0, 206),
            (145, 264),
            (225, 282),
            (317, 317),
            (448, 333),
            (431, 341),
            (232, 355),
            (0, 432),
        ],
        [
            (1200, 196),
            (1080, 249),
            (960, 271),
            (854, 304),
            (720, 311),
            (567, 343),
            (722, 351),
            (1200, 432),
        ],
    ]:
        path(edge(pts, 4) + "Z", near)
    # Trains, rails, viaduct.
    for j in range(8):
        use("span", j * 120 - 12, 348, 1, 1)
    rect(0, 346, 1075, 5, ink)
    path("M0 342H935", "none", f'stroke="{ink}" stroke-width="2"')
    path(
        "".join(f"M{a} 342v6" for a in range(0, 955, 12)),
        "none",
        f'stroke="{ink}" stroke-width="2"',
    )
    emit('<g class="train"><g transform="translate(0 345)">')
    for a in (0, 102, 204):
        use("car", a, 0, 1, 1)
    path("M306-2V-24Q306-29 312-29H360L391-9V-2Z", ink)
    path("M310-21V-26H359L366-21ZM306-6V-11H385L390-6Z", "#ef5741")
    path("M318-14v-6h10v6ZM334-14v-6h10v6ZM354-14v-6h22l7 6Z", lamp)
    path("M390-10l63-7v13Z", lamp, 'opacity=".28"')
    dot(389, -9, 16, "url(#fire)")
    emit("</g></g>")

    # Rock outcrops and layered evergreens framing the water.
    def forest(a, b, base, slope, scale, tint):
        emit(f'<g color="{tint}">')
        for xx in range(a, b, 9):
            h = round(rnd.uniform(0.3, 1.25) * scale, 2)
            use("tree", xx, int(base + slope * (xx - a)), round(h * 0.78, 2), h)
        emit("</g>")

    path("M0 271L170 334 209 355 201 377 242 396 311 407 337 459 460 480H0Z", ink)
    path(
        "M1200 248L1104 308 929 339 877 348 851 384 832 388 817 428 756 449 747 480H1200Z",
        ink,
    )
    forest(0, 173, 295, 0.33, 1.32, ink)
    forest(69, 211, 362, 0.18, 0.83, ink)
    forest(1087, 1225, 332, -0.37, 1.65, ink)
    forest(916, 978, 344, -0.03, 0.86, ink)
    for xx, yy, h in [
        (40, 332, 3.8),
        (92, 340, 2.2),
        (155, 364, 1.7),
        (1144, 318, 2.65),
        (1183, 312, 3.4),
        (1107, 334, 2.2),
        (909, 348, 1.5),
        (36, 440, 3.2),
        (240, 431, 1.58),
    ]:
        use("tree", xx, yy, h * 0.8, h, f'color="{ink}"')
    for xx, yy in (
        (75, 374),
        (138, 399),
        (153, 387),
        (230, 427),
        (962, 409),
        (1084, 356),
        (889, 381),
        (1048, 396),
        (952, 423),
    ):
        path(f"M{xx} {yy}l17-9 13 3 47 77-46-27Z", near, 'opacity=".42"')
    # The station master’s house.
    rect(930, 279, 152, 64, ink)
    path("M915 285l48-46h74l61 46Z", ink)
    path("M955 242h83l45 34h-85Z", near)
    path(
        "M915 285l48-46 44 46",
        "none",
        f'stroke="{lamp}" opacity=".68" stroke-width="3"',
    )
    rect(1054, 238, 11, 40, ink)
    for i in range(3):
        use(
            "cloud",
            1065 + i * 19,
            226 - i * 11,
            0.33 + i * 0.1,
            0.5,
            'opacity=".38" class="pulse"',
        )
    dot(962, 264, 16, "url(#fire)")
    dot(962, 264, 6, lamp)
    path("M962 260v5l-3 2", "none", f'stroke="{ink}" stroke-width="1.5"')
    for j in range(8):
        xx = 940 + j * 17
        rect(xx, 291, 10, 19, lamp if j % 3 else "#ff8754")
        rect(xx, 297, 10, 2, ink)
        dot(xx + 5, 297, 18, "url(#fire)", 'opacity=".32"')
    rect(938, 318, 38, 23, near)
    rect(946, 321, 7, 20, lamp)
    rect(958, 321, 7, 20, lamp)
    rect(915, 313, 189, 5, ink)
    rect(911, 311, 194, 2, lamp)
    for i in (0, 1, 2):
        xx = 893 + i * 97
        rect(xx, 303, 3, 45, ink)
        rect(xx - 5, 301, 13, 4, ink)
        dot(xx + 1, 307, 4, lamp)
        dot(xx + 1, 307, 17, "url(#fire)")
    rect(965, 202, 3, 45, ink)
    path(
        "M947 213h38m-28 7h18m-24 23 16-32 19 32M966 213Q1043 254 1122 239",
        "none",
        f'stroke="{ink}" stroke-width="2"',
    )
    dot(966, 202, 5, "#ff6446", 'class="pulse"')
    # Foreground shoreline.
    path(
        "M0 426L149 407 218 421 283 452 377 465 506 484H0ZM685 480L849 439 997 395 1200 360V480Z",
        ink,
    )
    forest(0, 258, 443, 0.07, 1.55, ink)
    forest(880, 1203, 472, -0.12, 1.3, ink)
    for xx, yy in (
        (195, 378),
        (316, 437),
        (349, 451),
        (282, 411),
        (721, 449),
        (790, 417),
        (921, 368),
        (934, 394),
        (1131, 362),
    ):
        dot(xx, yy, 2, lamp, 'class="pulse"')
        dot(xx, yy, 10, "url(#fire)")
    emit("</svg>")
    return "\n".join(svg)


if __name__ == "__main__":
    ART.mkdir(exist_ok=True, parents=True)
    for i, stage in enumerate(SKIES):
        (ART / (stage + ".svg")).write_text(scene(stage, i) + "\n")
