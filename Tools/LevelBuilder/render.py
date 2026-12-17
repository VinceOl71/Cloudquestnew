"""Draws a level scene to a PNG, read back from the scene file.

    python3 -I Tools/LevelBuilder/render.py "Level 1-1" [more names...]

Writes Tools/LevelBuilder/previews/<name>.png: the background once per
screen, the painted tiles, every sprite (props, signposts, the player and the
flag), the cloud spots as white or blue boxes, each sign's label, and, faded,
the cloud that solves each obstacle on its spot. Dashed lines mark the
camera's screens and the fall zone.
"""
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import cloud_geometry  # noqa: E402
import unity_scene  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "previews"
PX = 40                         # preview pixels per world unit
TOP, BOTTOM = 5.0, -6.0         # world y shown (the camera rests at y 0 and shows -4..4)
SCREEN = 14.2
ALIGN = {0: (.5, .5), 1: (0, 1), 2: (.5, 1), 3: (1, 1), 4: (0, .5), 5: (1, .5), 6: (0, 0), 7: (.5, 0), 8: (1, 0)}
CLOUD_ART = {t: ROOT / "Assets/Sprites/Clouds" / ("cloud_%s.png" % t.lower())
             for t in ("Cirrus", "Cumulus", "Stratus", "Cumulonimbus")}


class Sprites:
    """Finds sprite pixels and pivots from texture metas."""

    def __init__(self, index):
        self.index = index
        self.textures = {}
        self.cache = {}

    def _meta(self, guid):
        path = self.index[guid]
        if guid not in self.textures:
            meta = yaml.load(Path(str(path) + ".meta").read_text(), Loader=unity_scene.Loader)["TextureImporter"]
            self.textures[guid] = (Image.open(path).convert("RGBA"), meta)
        return self.textures[guid]

    def get(self, file_id, guid):
        """(image, pivot (0..1 from bottom-left), pixels per unit), or None."""
        key = (file_id, guid)
        if key in self.cache:
            return self.cache[key]
        result = None
        if guid in self.index and self.index[guid].suffix.lower() == ".png":
            image, meta = self._meta(guid)
            ppu = meta.get("spritePixelsToUnits", 100)
            if file_id == 21300000:
                align = meta.get("alignment", 0)
                pivot = (meta["spritePivot"]["x"], meta["spritePivot"]["y"]) if align == 9 else ALIGN[align]
                result = (image, pivot, ppu)
            else:
                for s in (meta.get("spriteSheet") or {}).get("sprites") or []:
                    if s.get("internalID") == file_id:
                        r = s["rect"]
                        h = image.height
                        crop = image.crop((int(r["x"]), int(h - r["y"] - r["height"]),
                                           int(r["x"] + r["width"]), int(h - r["y"])))
                        pivot = (s["pivot"]["x"], s["pivot"]["y"]) if s.get("alignment", 0) == 9 \
                            else ALIGN[s.get("alignment", 0)]
                        result = (crop, pivot, ppu)
                        break
        self.cache[key] = result
        return result


def _scaled(image, w, h):
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    return image.resize((w, h), Image.NEAREST)


class Canvas:
    def __init__(self, left, right):
        self.left, self.right = left - 1, right + 1
        self.image = Image.new("RGBA", (int((self.right - self.left) * PX), int((TOP - BOTTOM) * PX)),
                               (120, 170, 220, 255))
        self.draw = ImageDraw.Draw(self.image)

    def xy(self, x, y):
        return (x - self.left) * PX, (TOP - y) * PX

    def paste(self, image, x, y, pivot, ppu, sx=1.0, sy=1.0, size=None, alpha=1.0):
        w, h = (size[0] * PX, size[1] * PX) if size else (image.width / ppu * PX * abs(sx), image.height / ppu * PX * abs(sy))
        img = _scaled(image, w, h)
        if sx < 0:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        if alpha < 1:
            a = img.getchannel("A").point(lambda v: int(v * alpha))
            img.putalpha(a)
        px, py = self.xy(x, y)
        self.image.alpha_composite(img, (int(round(px - pivot[0] * img.width)),
                                         int(round(py - (1 - pivot[1]) * img.height))))

    def dashed(self, x0, y0, x1, y1, colour, dash=8):
        (a, b), (c, d) = self.xy(x0, y0), self.xy(x1, y1)
        length = max(abs(c - a), abs(d - b))
        steps = int(length // dash)
        for i in range(0, steps, 2):
            t0, t1 = i / max(steps, 1), min((i + 1) / max(steps, 1), 1)
            self.draw.line([(a + (c - a) * t0, b + (d - b) * t0), (a + (c - a) * t1, b + (d - b) * t1)],
                           fill=colour, width=2)


def font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render(name):
    path = ROOT / "Assets/Levels" / (name + ".unity")
    scene = unity_scene.SceneFile(path)
    index = unity_scene.guid_index(ROOT)
    sprites = Sprites(index)
    left, right = scene.camera_edges()
    canvas = Canvas(left, right)
    layers = []     # (order, draw function)

    # background, once per screen the camera can show
    cam = scene.behaviours("CameraMovement")[0]
    cam_x, cam_y = scene.world_position(cam.owner)
    centres, k = [], 0
    while True:
        c = min(max(cam_x + k * SCREEN, left + SCREEN / 2), right - SCREEN / 2)
        if centres and abs(c - centres[-1]) < 1e-3:
            break
        centres.append(c)
        k += 1

    for doc in scene.docs.values():
        if doc.class_id == 212:
            d = doc.data
            if not d.get("m_Enabled", 1):
                continue
            go = d["m_GameObject"]["fileID"]
            if not scene.docs[go].data["m_IsActive"]:
                continue
            ref = d["m_Sprite"]
            got = sprites.get(ref.get("fileID"), ref.get("guid"))
            if got is None:
                continue
            image, pivot, ppu = got
            x, y = scene.world_position(go)
            sx, sy = scene.world_scale(go)
            if d.get("m_FlipX"):
                sx = -sx
            colour = d["m_Color"]
            if (colour["r"], colour["g"], colour["b"]) != (1, 1, 1):
                pixels = np.asarray(image, dtype=float) * [colour["r"], colour["g"], colour["b"], 1]
                image = Image.fromarray(pixels.astype(np.uint8), "RGBA")
            size = None
            if d.get("m_DrawMode", 0):
                size = (d["m_Size"]["x"] * abs(sx), d["m_Size"]["y"] * abs(sy))
            parent = scene.transform_of(go).data["m_Father"]["fileID"]
            is_background = parent and scene.docs[parent].data["m_GameObject"]["fileID"] == cam.owner
            if is_background:
                for c in centres:
                    layers.append((d["m_SortingOrder"], lambda c=c, image=image, pivot=pivot, ppu=ppu, sx=sx, sy=sy:
                                   canvas.paste(image, c, cam_y, pivot, ppu, sx, sy)))
                continue
            layers.append((d["m_SortingOrder"], lambda image=image, x=x, y=y, pivot=pivot, ppu=ppu, sx=sx, sy=sy,
                           size=size: canvas.paste(image, x, y, pivot, ppu, sx, sy, size)))

    # tilemaps
    renderers = {d.data["m_GameObject"]["fileID"]: d.data["m_SortingOrder"]
                 for d in scene.docs.values() if d.class_id == 483693784}
    tile_sprites = {}
    for go, cell, ox, oy, cells in scene.tilemaps():
        def paint(cells=cells, cell=cell, ox=ox, oy=oy):
            for (cx, cy), guid in cells.items():
                if guid not in tile_sprites:
                    text = index[guid].read_text()
                    m = yaml.load(text.split("MonoBehaviour:", 1)[1], Loader=unity_scene.Loader)
                    ref = m["m_Sprite"]
                    tile_sprites[guid] = sprites.get(ref["fileID"], ref["guid"])
                image, _, ppu = tile_sprites[guid]
                canvas.paste(image, ox + cx * cell, oy + cy * cell, (0, 0), ppu, size=(cell, cell))
        layers.append((renderers.get(go, 0), paint))

    for _, fn in sorted(layers, key=lambda item: item[0]):
        fn()

    # spots, and the cloud that solves each obstacle, faded
    _, facts = build.make(name)
    for ob in facts.obstacles:
        spot = scene.spot(ob.spot)
        art = Image.open(CLOUD_ART[ob.cloud]).convert("RGBA")
        l, b, r, t = cloud_geometry.art_bounds(ob.cloud, spot.x, spot.y, spot.width)
        canvas.paste(art, l, b, (0, 0), 100, size=(r - l, t - b), alpha=0.45)
    small = font(11)
    for b in scene.behaviours("CloudSpot"):
        x, y = b.owner_position()
        w, h = b.field("width"), b.field("height")
        colour = (255, 255, 255, 230) if b.field("kind") == 0 else (110, 190, 255, 230)
        (x0, y0), (x1, y1) = canvas.xy(x - w / 2, y + h / 2), canvas.xy(x + w / 2, y - h / 2)
        canvas.draw.rectangle([x0, y0, x1, y1], outline=colour, width=2)

    # sign labels
    big = font(14)
    for b in scene.behaviours("Sign"):
        x, y = b.owner_position()
        label = b.field("label") or ""
        if label:
            px, py = canvas.xy(x, y + b.field("labelHeight"))
            w = canvas.draw.textlength(label, font=big)
            canvas.draw.text((px - w / 2 + 1, py - 8 + 1), label, font=big, fill=(0, 0, 0, 160))
            canvas.draw.text((px - w / 2, py - 8), label, font=big, fill=(255, 255, 255, 255))
        if b.field("message"):
            px, py = canvas.xy(x, y)
            canvas.draw.text((px - 4, py - 6), "!", font=big, fill=(255, 220, 60, 255))

    # camera screens and the fall zone
    for c in centres:
        for edge in (c - SCREEN / 2, c + SCREEN / 2):
            canvas.dashed(edge, TOP, edge, BOTTOM, (255, 255, 255, 120))
    zone = scene.behaviours("FallZone")[0]
    canvas.dashed(left, zone.field("below"), right, zone.field("below"), (255, 60, 60, 220))
    canvas.draw.text((6, 4), name, font=big, fill=(255, 255, 255, 255))
    canvas.draw.text((6, 22), "white/blue boxes: cloud spots; faded cloud: what each obstacle needs; "
                     "red dashes: fall zone", font=small, fill=(255, 255, 255, 220))

    OUT.mkdir(exist_ok=True)
    out = OUT / (name + ".png")
    canvas.image.convert("RGB").save(out)
    return out


if __name__ == "__main__":
    for arg in sys.argv[1:] or [n for n, _ in build.LEVELS]:
        print("wrote", render(arg).relative_to(ROOT))
