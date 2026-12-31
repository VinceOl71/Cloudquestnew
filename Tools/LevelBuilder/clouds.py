"""The game's cloud art, built from the drive folder's clouds.

    python3 -I Tools/LevelBuilder/clouds.py

Writes the five clouds and the lightning bolt in Assets/Sprites/Clouds, over
the old ones, so the Cloud prefab keeps using the same files. It never touches
a level or the prefab.

The drive's cloud1 to cloud6 come from the same pack as the terrain tiles and
use three flat colours (sunlit, crease, shade) with hard pixel edges. Pieces of
them are layered here at their own size, one art pixel to one terrain pixel,
and recoloured for the grey types. The pack has no cirrus or lightning, so
those two are drawn, in the same colours.
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assets  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Assets/Sprites/Clouds"
PPU = assets.TILE_PPU

FILES = {"Cirrus": "cloud_cirrus.png", "Cumulus": "cloud_cumulus.png", "Stratus": "cloud_stratus.png",
         "Nimbus": "cloud_nimbostratus.png", "Cumulonimbus": "cloud_cumulonimbus.png",
         "Lightning": "lightning.png"}

# the drive clouds' own colours, lightest first
SUNLIT, CREASE, SHADE = (255, 255, 255), (236, 241, 246), (209, 227, 243)

# each set: sunlit, crease, shade, and the line around the edge
FAIR = ((255, 255, 255), (236, 241, 246), (209, 227, 243), (134, 166, 198))
SHEET = ((226, 232, 240), (208, 217, 228), (184, 196, 212), (124, 140, 164))
RAIN = ((142, 153, 173), (122, 133, 154), (98, 108, 130), (74, 83, 105))
RAIN_BACK = ((166, 176, 193), (148, 159, 178), (122, 133, 154), (98, 108, 130))
ANVIL = ((255, 255, 255), (232, 237, 244), (203, 213, 227), (128, 145, 173))
TOWER = ((222, 229, 239), (196, 206, 221), (163, 175, 196), (120, 134, 160))
STORM_BASE = ((118, 129, 152), (99, 110, 134), (77, 87, 111), (58, 67, 90))


def tones(number):
    """A drive cloud as an array of 0 (clear), 1 (sunlit), 2 (crease), 3 (shade)."""
    a = np.asarray(Image.open(assets.PLATFORMER / ("cloud%d.png" % number)).convert("RGBA"))
    out = np.zeros(a.shape[:2], dtype=np.uint8)
    for tone, colour in enumerate((SUNLIT, CREASE, SHADE), 1):
        out[(a[..., :3] == colour).all(-1) & (a[..., 3] > 0)] = tone
    return out


def squeezed(piece, cut_from, cut_to):
    """A piece made narrower by taking out the columns in between; lay a puff over the join."""
    return np.hstack([piece[:, :cut_from], piece[:, cut_to:]])


def puff(piece, rows, columns):
    """Just the sunlit heap of a drive cloud, without its shaded underside."""
    out = piece[rows[0]:rows[1], columns[0]:columns[1]].copy()
    out[out == 3] = 0
    return out


def upside_down(piece):
    """A piece turned over and lit from above again: a flat lit top over a shaded, bulging underside."""
    turned = piece[::-1].copy()
    out = turned.copy()
    out[turned == 1], out[turned == 3] = 3, 1
    return out


def between(light, dark, share):
    """The colours part of the way from one set to another."""
    return tuple(tuple(int(round(a + (b - a) * share)) for a, b in zip(p, q)) for p, q in zip(light, dark))


class Art:
    """A cloud being layered together, back to front."""

    def __init__(self, width, height):
        self.pixels = np.zeros((height, width, 4), dtype=np.uint8)
        self.under = np.zeros((height, width, 3), dtype=np.uint8)
        self.shade = np.zeros((height, width, 3), dtype=np.uint8)

    def add(self, piece, x, y, colours, flip=False):
        """Lays a piece with its top-left at (x, y)."""
        piece = piece[:, ::-1] if flip else piece
        h, w = self.pixels.shape[:2]
        assert x >= 0 and y >= 0 and x + piece.shape[1] <= w and y + piece.shape[0] <= h, "a piece sticks out"
        for py, px in zip(*np.nonzero(piece)):
            self.pixels[y + py, x + px] = colours[piece[py, px] - 1] + (255,)
            self.shade[y + py, x + px], self.under[y + py, x + px] = colours[2], colours[3]
        return self

    def close(self, tallest=9):
        """Shades in the small notches left between one heap and the next below it."""
        for x in range(self.pixels.shape[1]):
            rows = np.nonzero(self.pixels[:, x, 3])[0]
            for above, below in zip(rows, rows[1:]):
                if 1 < below - above <= tallest:
                    self.pixels[above + 1:below, x] = tuple(self.shade[above, x]) + (255,)
                    self.under[above + 1:below, x] = self.under[above, x]
                    self.shade[above + 1:below, x] = self.shade[above, x]
        # and drop single pixels left sticking out of the side
        solid = np.pad(self.pixels[..., 3] > 0, 1)
        beside = sum(np.roll(solid, step, axis).astype(int) for step in (1, -1) for axis in (0, 1))
        self.pixels[(solid & (beside <= 1))[1:-1, 1:-1]] = 0
        return self

    def image(self):
        """The finished cloud, with a thin line around it: the backgrounds have white clouds painted on
        them, and the line tells the ones a student can use from those."""
        solid = np.pad(self.pixels[..., 3] > 0, 1)
        inside = np.ones_like(solid)
        for step, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            inside &= np.roll(solid, step, axis)
        edge = (solid & ~inside)[1:-1, 1:-1]
        out = self.pixels.copy()
        out[edge, :3] = self.under[edge]
        return Image.fromarray(out, "RGBA")


def cumulus():
    """Puffy heaps on a flat, shaded base."""
    c4, c5 = tones(4), tones(5)
    side, low = puff(c4, (0, 20), (8, 50)), puff(c4, (4, 22), (3, 40))
    a = Art(82, 56)
    a.add(squeezed(c5, 38, 72), 2, 18, FAIR)
    a.add(side, 6, 14, FAIR)
    a.add(side, 34, 13, FAIR, flip=True)
    a.add(low, 3, 21, FAIR)
    a.add(low, 41, 20, FAIR, flip=True)
    a.add(puff(c4, (0, 21), (6, 60)), 14, 10, FAIR)
    a.add(puff(c4, (0, 19), (3, 46)), 26, 23, FAIR, flip=True)
    return a.close().image()


def nimbus():
    """A wide, dark layer with a ragged underside."""
    c1, c3, c4, c5 = tones(1), tones(3), tones(4), tones(5)
    a = Art(123, 58)
    a.add(c4, 6, 5, RAIN_BACK)
    a.add(c4, 45, 4, RAIN_BACK, flip=True)
    a.add(puff(c4, (0, 20), (3, 60)), 32, 1, RAIN_BACK)
    rags = (RAIN[2], RAIN[2], RAIN[2], RAIN[3])
    a.add(c3, 9, 28, rags)
    a.add(c3, 60, 29, rags, flip=True)
    a.add(c1, 44, 36, rags)
    a.add(c5, 7, 11, RAIN, flip=True)
    a.add(c4, 0, 13, RAIN)
    a.add(c4, 50, 14, RAIN, flip=True)
    return a.close().image()


def cumulonimbus():
    """A tower that darkens toward its base, under a flat anvil."""
    c4, c5 = tones(4), tones(5)
    heap, wide = puff(c4, (0, 22), (3, 46)), puff(c4, (0, 24), (0, 73))
    a = Art(96, 123)
    a.add(upside_down(squeezed(c5, 46, 62)), 1, 5, ANVIL)
    # (x, y, flipped), top to bottom; lower heaps sit in front, and each shows its rounded side
    heaps = [(24, 26, False), (34, 31, True), (17, 38, False), (37, 45, True), (15, 52, False), (39, 60, True),
             (14, 66, False), (40, 73, True)]
    for n, (x, y, flip) in enumerate(heaps):
        a.add(heap, x, y, between(TOWER, STORM_BASE, n / len(heaps)), flip=flip)
    a.add(squeezed(c5, 36, 58), 4, 86, STORM_BASE)
    a.add(wide, 9, 81, STORM_BASE)
    return a.close().image()


# ----------------------------------------------------------------------------
# Stratus: two ends and a middle that repeats, so it can be any length
# ----------------------------------------------------------------------------

STRATUS_END, STRATUS_MIDDLE = 24, 32       # pixels
# the drive cloud5's scalloped underside, made to repeat every 32 pixels; and gentle swells on top
SCALLOPS = (2, 1, 0, 0, 1, 2, 2, 2, 2, 2, 1, 0, 0, 1, 2, 2, 3, 3, 3, 3, 3, 2, 1, 1, 2, 3, 3, 3, 3, 3, 3, 3)
SWELLS = (1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1)
STREAKS = (0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0)
STRATUS_TOP, STRATUS_BASE = 7, 20          # rows


def stratus():
    """One flat, even grey sheet."""
    width, height = STRATUS_END * 2 + STRATUS_MIDDLE, 27
    a = Art(width, height)
    piece = np.zeros((height, width), dtype=np.uint8)
    for x in range(width):
        k = (x - STRATUS_END) % STRATUS_MIDDLE
        top, base = STRATUS_TOP + SWELLS[k], STRATUS_BASE + SCALLOPS[k]
        # round the two ends
        edge = min(x, width - 1 - x)
        if edge < 9:
            bend = 9 - edge
            top, base = top + (bend * bend) // 11, base - (bend * bend) // 13
        if top > base:
            continue
        lit, crease = 4 + STREAKS[k] - SWELLS[k], 2 + STREAKS[(k + 14) % STRATUS_MIDDLE]
        piece[top:base + 1, x] = 3
        piece[top:min(base, top + lit + crease), x] = 2
        piece[top:min(base, top + lit), x] = 1
    return a.add(piece, 0, 0, SHEET).image()


# ----------------------------------------------------------------------------
# Drawn: the pack has no cirrus and no lightning
# ----------------------------------------------------------------------------

def cirrus():
    """Thin combed streaks of ice, trailing left and hooking up at the right: mares' tails."""
    width, height = 102, 31
    piece = np.zeros((height, width), dtype=np.uint8)
    # (from x, to x, row at the left, thickness, how far it climbs, tone), faintest first
    strands = [(30, 90, 23, 1, 5, 3), (12, 62, 22, 2, 3, 3), (44, 100, 11, 2, 8, 3), (20, 78, 10, 1, 4, 3),
               (2, 58, 18, 2, 2, 2), (36, 101, 18, 3, 9, 2), (8, 72, 14, 3, 5, 1), (26, 94, 16, 3, 9, 1),
               (56, 97, 8, 1, 6, 1), (3, 40, 16, 1, 1, 1)]
    for x0, x1, row, thick, climb, tone in strands:
        last = None
        for x in range(x0, x1):
            t = (x - x0) / (x1 - x0 - 1)
            top = int(round(row - climb * t ** 2.6))
            wide = max(1, int(round(thick * min(1.0, t * 5, (1 - t) * 3.0))))
            bottom = top + wide - 1
            if last is not None and bottom < last - 1:
                bottom = last - 1                      # no breaks where it climbs steeply
            piece[top:bottom + 1, x] = tone
            last = top
    a = Art(width, height).add(piece, 0, 0, FAIR)
    return Image.fromarray(a.pixels, "RGBA")


BOLT_CORE, BOLT_EDGE = (255, 255, 255, 255), (255, 226, 112, 255)


def lightning():
    """A jagged bolt eight units long, as far as a strike reaches."""
    width, height = 32, 256
    core = np.zeros((height, width), dtype=bool)

    def run(points, thick):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            for y in range(y0, y1 + 1):
                x = int(round(x0 + (x1 - x0) * (y - y0) / max(1, y1 - y0)))
                core[y, max(1, x):min(width - 1, x + thick)] = True

    run([(15, 0), (11, 26), (17, 30), (13, 62), (20, 67), (14, 104), (19, 108), (12, 150), (18, 155), (13, 200),
         (17, 204), (15, 254)], 3)
    run([(19, 67), (24, 84), (22, 88), (28, 108)], 2)
    run([(12, 150), (7, 168), (9, 172), (4, 190)], 2)
    near = core.copy()
    near[1:] |= core[:-1]
    near[:-1] |= core[1:]
    near[:, 1:] |= core[:, :-1]
    near[:, :-1] |= core[:, 1:]
    out = np.zeros((height, width, 4), dtype=np.uint8)
    out[near], out[core] = BOLT_EDGE, BOLT_CORE
    return Image.fromarray(out, "RGBA")


MAKERS = {"Cirrus": cirrus, "Cumulus": cumulus, "Stratus": stratus, "Nimbus": nimbus,
          "Cumulonimbus": cumulonimbus, "Lightning": lightning}


def sheet(length):
    """A stratus `length` world units long, put together the way Cloud.cs does (CloudSheet.Length)."""
    art = stratus()
    ends, middle, h = STRATUS_END * 2 / PPU, STRATUS_MIDDLE / PPU, art.height
    count = max(1, int((length - ends) / middle + 0.5))
    out = Image.new("RGBA", (STRATUS_END * 2 + STRATUS_MIDDLE * count, h))
    out.paste(art.crop((0, 0, STRATUS_END, h)), (0, 0))
    for n in range(count):
        out.paste(art.crop((STRATUS_END, 0, STRATUS_END + STRATUS_MIDDLE, h)), (STRATUS_END + n * STRATUS_MIDDLE, 0))
    out.paste(art.crop((art.width - STRATUS_END, 0, art.width, h)), (out.width - STRATUS_END, 0))
    return out


def write(name):
    """Saves one picture over the old one and sets its import settings, keeping its id."""
    path = OUT / FILES[name]
    MAKERS[name]().save(path)
    meta = Path(str(path) + ".meta")
    border = STRATUS_END if name == "Stratus" else 0
    settings = {"filterMode": 0, "textureCompression": 0, "spriteMode": 1, "spriteMeshType": 0,
                "spritePixelsToUnits": PPU, "enableMipMap": 0,
                "spriteBorder": "{x: %d, y: 0, z: %d, w: 0}" % (border, border)}
    text = meta.read_text()
    for key, value in settings.items():
        text, count = re.subn(r"^( *%s: ).*$" % key, lambda m: m.group(1) + str(value), text, flags=re.M)
        assert count, "%s has no %s" % (meta, key)
    meta.write_text(text)


if __name__ == "__main__":
    for each in FILES:
        write(each)
        print("wrote", (OUT / FILES[each]).relative_to(ROOT))
