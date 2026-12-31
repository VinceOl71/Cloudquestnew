"""Draws a level scene to a PNG, read back from the scene file.

    python3 -I Tools/LevelBuilder/render.py "Level 1-1" [more names...]

Writes Tools/LevelBuilder/previews/<name>.png: the background once per
screen, the painted tiles, every sprite (props, signposts, the player and the
flag), the cloud spots as white or blue boxes, each sign's label, and, faded,
the cloud that solves each obstacle on its spot. Dashed lines mark the
camera's screens and the fall zone.
"""
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import cloud_geometry  # noqa: E402
import clouds  # noqa: E402
import unity_scene  # noqa: E402
from levels import kit  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "previews"
PX = 40                         # preview pixels per world unit
TOP, BOTTOM = 5.0, -6.0         # world y shown (the camera rests at y 0 and shows -4..4)
SCREEN = 14.2


def cloud_art(cloud, width):
    """The picture of a cloud `width` world units wide; a stratus repeats its middle to fit."""
    return clouds.sheet(width) if cloud == "Stratus" else Image.open(clouds.OUT / clouds.FILES[cloud]).convert("RGBA")


class Sprites:
    """Sprite pixels, pivots and 9-slice borders, read from texture metas."""

    def __init__(self, index):
        self.index = index
        self.images = {}
        self.cache = {}

    def get(self, file_id, guid):
        """(image, pivot (0..1 from bottom-left), pixels per unit, border px (l, b, r, t)), or None."""
        key = (file_id, guid)
        if key not in self.cache:
            info = unity_scene.sprite_info(file_id, guid, self.index)
            result = None
            if info is not None:
                path, (x, y, w, h), pivot, ppu, border = info
                if path not in self.images:
                    self.images[path] = Image.open(path).convert("RGBA")
                image = self.images[path]
                crop = image.crop((int(x), int(image.height - y - h), int(x + w), int(image.height - y)))
                result = (crop, pivot, ppu, border)
            self.cache[key] = result
        return self.cache[key]


def nine_slice(image, border, w, h):
    """The sprite drawn tiled to w x h pixels, as Unity's tiled draw mode does: corners kept, edges and middle repeated."""
    l, b, r, t = (int(v) for v in border)
    out = Image.new("RGBA", (max(1, w), max(1, h)))
    iw, ih = image.size
    cols = [(0, l, 0, l), (l, iw - r, l, w - r), (iw - r, iw, w - r, w)]     # source x0, x1, dest x0, x1
    rows = [(0, t, 0, t), (t, ih - b, t, h - b), (ih - b, ih, h - b, h)]     # from the top
    for sx0, sx1, dx0, dx1 in cols:
        for sy0, sy1, dy0, dy1 in rows:
            if sx1 <= sx0 or sy1 <= sy0 or dx1 <= dx0 or dy1 <= dy0:
                continue
            piece = image.crop((sx0, sy0, sx1, sy1))
            for yy in range(dy0, dy1, piece.height):
                for xx in range(dx0, dx1, piece.width):
                    part = piece.crop((0, 0, min(piece.width, dx1 - xx), min(piece.height, dy1 - yy)))
                    out.paste(part, (xx, yy))
    return out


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

    def paste(self, image, x, y, pivot, ppu, sx=1.0, sy=1.0, size=None, alpha=1.0, angle=0.0, clip=None):
        """Draw a sprite with its pivot at world (x, y); clip = (x0, x1) keeps only that world span."""
        w, h = (size[0] * PX, size[1] * PX) if size else (image.width / ppu * PX * abs(sx), image.height / ppu * PX * abs(sy))
        img = _scaled(image, w, h)
        if sx < 0:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        if alpha < 1:
            a = img.getchannel("A").point(lambda v: int(v * alpha))
            img.putalpha(a)
        ox, oy = pivot[0] * img.width, (1 - pivot[1]) * img.height
        if angle:
            # pad so the pivot is the middle, then turn about it
            half_w = int(max(ox, img.width - ox)) + 1
            half_h = int(max(oy, img.height - oy)) + 1
            padded = Image.new("RGBA", (half_w * 2, half_h * 2))
            padded.paste(img, (int(half_w - ox), int(half_h - oy)))
            img = padded.rotate(angle, resample=Image.NEAREST, expand=True)
            ox, oy = img.width / 2, img.height / 2
        px, py = self.xy(x, y)
        at_x, at_y = int(round(px - ox)), int(round(py - oy))
        if clip:
            c0 = max(0, int(round(self.xy(clip[0], 0)[0])) - at_x)
            c1 = min(img.width, int(round(self.xy(clip[1], 0)[0])) - at_x)
            if c1 <= c0:
                return
            img, at_x = img.crop((c0, 0, c1, img.height)), at_x + c0
        self.image.alpha_composite(img, (at_x, at_y))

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

    # pieces that start hidden (soil not yet formed, trees not yet planted)
    hidden = set()
    for script, fields in kit.STARTS_HIDDEN.items():
        for b in scene.behaviours(script):
            hidden.update(b.field(f)["fileID"] for f in fields)

    for doc in scene.docs.values():
        if doc.class_id == 212:
            d = doc.data
            if not d.get("m_Enabled", 1):
                continue
            go = d["m_GameObject"]["fileID"]
            if not scene.docs[go].data["m_IsActive"]:
                continue
            if doc.file_id in hidden:
                continue
            ref = d["m_Sprite"]
            got = sprites.get(ref.get("fileID"), ref.get("guid"))
            if got is None:
                continue
            image, pivot, ppu, border = got
            t = scene.transform_of(go).data["m_LocalRotation"]
            angle = math.degrees(2 * math.atan2(t["z"], t["w"]))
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
                image = nine_slice(image, border, int(round(d["m_Size"]["x"] * ppu)), int(round(d["m_Size"]["y"] * ppu)))
            parent = scene.transform_of(go).data["m_Father"]["fileID"]
            is_background = parent and scene.docs[parent].data["m_GameObject"]["fileID"] == cam.owner
            if is_background:
                # it follows the camera, so each screen shows its own copy, up to where the next screen starts
                for i, c in enumerate(centres):
                    span = (c - SCREEN / 2, centres[i + 1] - SCREEN / 2 if i + 1 < len(centres) else c + SCREEN / 2)
                    layers.append((d["m_SortingOrder"], lambda c=c, span=span, image=image, pivot=pivot, ppu=ppu,
                                   sx=sx, sy=sy: canvas.paste(image, c, cam_y, pivot, ppu, sx, sy, clip=span)))
                continue
            layers.append((d["m_SortingOrder"], lambda image=image, x=x, y=y, pivot=pivot, ppu=ppu, sx=sx, sy=sy,
                           size=size, angle=angle: canvas.paste(image, x, y, pivot, ppu, sx, sy, size, angle=angle)))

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
                image, _, ppu, _ = tile_sprites[guid]
                canvas.paste(image, ox + cx * cell, oy + cy * cell, (0, 0), ppu, size=(cell, cell))
        layers.append((renderers.get(go, 0), paint))

    for _, fn in sorted(layers, key=lambda item: item[0]):
        fn()

    # clouds a level starts with, then the cloud that solves each obstacle, faded
    cloud_names = {v: k for k, v in kit.CLOUD.items()}
    for b in scene.behaviours("CloudSpot"):
        if b.field("startsWithCloud"):
            cloud = cloud_names[b.field("startingCloud")]
            x, y = b.owner_position()
            l, bottom, r, top = cloud_geometry.art_bounds(cloud, x, y, b.field("width"))
            canvas.paste(cloud_art(cloud, r - l), l, bottom, (0, 0), clouds.PPU, size=(r - l, top - bottom))
    _, facts = build.make(name)
    for ob in facts.obstacles:
        spot = scene.spot(ob.spot)
        l, b, r, t = cloud_geometry.art_bounds(ob.cloud, spot.x, spot.y, spot.width)
        canvas.paste(cloud_art(ob.cloud, r - l), l, b, (0, 0), clouds.PPU, size=(r - l, t - b), alpha=0.45)
        if ob.kind == "rain":
            rl, rr = cloud_geometry.rain_span(ob.cloud, spot.x, spot.width)
            for i in range(int((rr - rl) * 4)):
                x = rl + (i + 0.5) / 4
                canvas.dashed(x, b - 0.1, x, b - 3.0 + (i % 3) * 0.3, (170, 200, 255, 150), dash=5)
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
