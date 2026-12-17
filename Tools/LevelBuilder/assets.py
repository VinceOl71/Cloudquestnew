"""The drive folder's art, sliced and imported for the levels.

Run `python3 -I Tools/LevelBuilder/assets.py` to (re)write the texture metas,
the terrain Tile assets and the generated signpost. The builder and the tests
import TILES, PROPS and BACKGROUNDS from here.

Textures are imported as Multiple sprites with point filtering, no
compression and full-rect meshes (so sprites can be drawn tiled). One tile is
16 px; at 32 pixels per unit that is half a world unit, the Grid's cell size.
"""
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import unity_ids  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DRIVE = ROOT / "Assets/Sprites/drive-download-20261217T132414Z-1-001"
PLATFORMER = DRIVE / "GandalfHardcore FREE Platformer Assets/GandalfHardcore FREE Platformer Assets"
SUMMER = DRIVE / "Free-Summer-Pixel-Art-Backgrounds/PNG"
NATURE = DRIVE / "Nature Landscapes Free Pixel Art"
TILE_DIR = ROOT / "Assets/Tiles/Terrain"
PIECES_DIR = ROOT / "Assets/Sprites/Level Pieces"
SIGNPOST_PNG = PIECES_DIR / "signpost.png"
STONE_PNG = PIECES_DIR / "stone_block.png"
# the game's exit flag has green cloth; the plan's flags are yellow
EXIT_FLAG_PNG = ROOT / "Assets/Sprites/Clouds/exit_flag.png"
GOAL_FLAG_PNG = PIECES_DIR / "goal_flag.png"
# the drive's rough dirt block (Other Tiles1, 192,96) has three colours; these turn it to grey stone
STONE_COLOURS = {(34, 31, 25): (118, 112, 104), (49, 43, 38): (84, 78, 72), (78, 68, 61): (170, 162, 150)}

TILE_PX = 16
TILE_PPU = 32

BOTTOM = (0.5, 0.0)
CENTRE = (0.5, 0.5)


@dataclass(frozen=True)
class SpriteDef:
    """A sprite cut from a texture. x, y are pixels from the TOP-left, as an image editor shows them."""
    name: str
    x: int
    y: int
    w: int
    h: int
    pivot: tuple = CENTRE
    border: tuple = (0, 0, 0, 0)   # left, bottom, right, top in pixels (9-slice)
    trim: bool = False             # shrink the rect to the visible pixels inside it


@dataclass(frozen=True)
class Texture:
    path: Path
    ppu: float
    sprites: tuple
    max_size: int = 2048


@dataclass(frozen=True)
class SpriteRef:
    texture: Path
    name: str
    guid: str
    file_id: int
    ppu: float
    w: int
    h: int
    pivot: tuple

    def yaml(self):
        return "{fileID: %d, guid: %s, type: 3}" % (self.file_id, self.guid)

    @property
    def size(self):
        """World size in units at scale 1."""
        return (self.w / self.ppu, self.h / self.ppu)


@dataclass(frozen=True)
class TileRef:
    path: Path
    guid: str
    sprite: SpriteRef
    collider: int

    def yaml(self):
        return "{fileID: 11400000, guid: %s, type: 2}" % self.guid


# ----------------------------------------------------------------------------
# What gets sliced
# ----------------------------------------------------------------------------

FLOOR = PLATFORMER / "Floor Tiles1.png"
OTHER = PLATFORMER / "Other Tiles1.png"
WATER_SHEET = PLATFORMER / "Animated Sprites/GandalfHardcore Water Tiles sheet.png"
DECOR = PLATFORMER / "Decor.png"
GARDEN = PLATFORMER / "Garden Decorations.png"

# Top row of each terrain style's 6x6 block (tiles, counted from the top of the sheet),
# and the top row of its two-row thin platform at columns 12-17.
STYLES = {"green": (0, 10), "autumn": (12, 22)}

# piece -> cells (column, row offset) inside a style's block; extra cells are variants
BLOCK_PIECES = {
    "top_left": [(0, 0)], "top": [(1, 0), (2, 0), (3, 0), (4, 0)], "top_right": [(5, 0)],
    "left": [(0, 1), (0, 2), (0, 3), (0, 4)], "fill": [(1, 1), (2, 2), (3, 3), (4, 4)],
    "right": [(5, 1), (5, 2), (5, 3), (5, 4)],
    "bottom_left": [(0, 5)], "bottom": [(1, 5), (2, 5), (3, 5), (4, 5)], "bottom_right": [(5, 5)],
}
THIN_PIECES = {
    "thin_top_left": [(12, 0)], "thin_top": [(13, 0), (14, 0), (15, 0), (16, 0)], "thin_top_right": [(17, 0)],
    "thin_bottom_left": [(12, 1)], "thin_bottom": [(13, 1), (14, 1), (15, 1), (16, 1)],
    "thin_bottom_right": [(17, 1)],
}
WATER_PIECES = {"water_top": [(0, 0), (1, 0)], "water_mid": [(0, 1), (1, 1)], "water": [(0, 2)]}


def tile_key(piece, index):
    return piece if index == 0 else "%s_%d" % (piece, index + 1)


def _floor_sprites():
    out = []
    for style, (block_row, thin_row) in STYLES.items():
        for piece, cells in BLOCK_PIECES.items():
            for i, (c, r) in enumerate(cells):
                out.append(SpriteDef("%s_%s" % (style, tile_key(piece, i)), c * 16, (block_row + r) * 16, 16, 16))
        for piece, cells in THIN_PIECES.items():
            for i, (c, r) in enumerate(cells):
                out.append(SpriteDef("%s_%s" % (style, tile_key(piece, i)), c * 16, (thin_row + r) * 16, 16, 16))
        # the whole block as one 9-slice sprite, for pieces drawn at any size (soil that fills or washes away)
        out.append(SpriteDef("%s_soil" % style, 0, block_row * 16, 96, 96, CENTRE, border=(16, 16, 16, 16)))
    return tuple(out)


def _water_sprites():
    out = []
    for piece, cells in WATER_PIECES.items():
        for i, (c, r) in enumerate(cells):
            out.append(SpriteDef(tile_key(piece, i), c * 16, r * 16, 16, 16))
    # a body of water for WaterBody: two tiles wide, surface rows kept, deep row tiled
    out.append(SpriteDef("water_body", 0, 0, 32, 48, CENTRE, border=(0, 0, 0, 32)))
    return tuple(out)


def _summer(n):
    return SUMMER / ("summer %d" % n if n <= 4 else "summer%d" % n) / ("Summer%d.png" % n)


BACKGROUND_FILES = {
    "1-1": _summer(2), "1-2": NATURE / "nature_3/orig.png", "2-1": NATURE / "nature_7/orig.png",
    "2-2": _summer(3), "3-1": NATURE / "nature_8/orig.png", "3-2": _summer(7),
    "4-1": _summer(8), "4-2": _summer(4),
}

TEXTURES = [
    Texture(FLOOR, TILE_PPU, _floor_sprites()),
    Texture(WATER_SHEET, TILE_PPU, _water_sprites()),
    Texture(OTHER, TILE_PPU, (SpriteDef("rock_block", 192, 96, 64, 64, CENTRE, border=(16, 16, 16, 16)),)),
    Texture(DECOR, TILE_PPU, (
        SpriteDef("boulders", 96, 272, 96, 48, BOTTOM, trim=True),
        SpriteDef("boulders_grass", 0, 272, 96, 48, BOTTOM, trim=True),
        SpriteDef("rocks_small", 0, 224, 96, 32, BOTTOM, trim=True),
        SpriteDef("wall", 352, 136, 64, 56, BOTTOM, trim=True),
        SpriteDef("bush_big", 0, 416, 64, 32, BOTTOM, trim=True),
        SpriteDef("bush_small", 64, 416, 32, 32, BOTTOM, trim=True),
        SpriteDef("logs", 192, 64, 64, 32, BOTTOM, trim=True),
    )),
    Texture(GARDEN, TILE_PPU, (
        SpriteDef("tree_small", 160, 16, 64, 112, BOTTOM, trim=True),
        # the same tree with its pivot in the middle, for a planting spot (it grows from its centre)
        SpriteDef("sapling", 160, 16, 64, 112, CENTRE, trim=True),
        SpriteDef("cypress", 128, 16, 32, 112, BOTTOM, trim=True),
        SpriteDef("flower_pot", 0, 0, 32, 32, BOTTOM, trim=True),
        SpriteDef("plant_pot", 32, 0, 32, 32, BOTTOM, trim=True),
    )),
    Texture(PLATFORMER / "sun.png", TILE_PPU, (SpriteDef("sun", 0, 0, 32, 32, CENTRE),)),
    Texture(PLATFORMER / "Boat.png", TILE_PPU, (SpriteDef("raft", 0, 0, 80, 32, CENTRE, trim=True),)),
    Texture(PLATFORMER / "Tree1.png", TILE_PPU, (SpriteDef("tree_big", 0, 0, 256, 208, BOTTOM, trim=True),)),
    Texture(PLATFORMER / "Tree3.png", TILE_PPU, (SpriteDef("tree_autumn", 0, 0, 256, 208, BOTTOM, trim=True),)),
    Texture(PLATFORMER / "Small Tent.png", TILE_PPU, (SpriteDef("tent_small", 0, 0, 64, 64, BOTTOM, trim=True),)),
    Texture(PLATFORMER / "Large Tent.png", TILE_PPU, (SpriteDef("tent_large", 0, 0, 96, 128, BOTTOM, trim=True),)),
    Texture(SIGNPOST_PNG, TILE_PPU, (SpriteDef("signpost", 0, 0, 32, 32, BOTTOM, trim=True),)),
    Texture(STONE_PNG, TILE_PPU, (SpriteDef("stone_block", 0, 0, 64, 64, CENTRE, border=(16, 16, 16, 16)),)),
    Texture(GOAL_FLAG_PNG, 100.0, (SpriteDef("goal_flag", 0, 0, 128, 256, CENTRE),)),
]
for _key, _path in BACKGROUND_FILES.items():
    _w, _h = Image.open(_path).size
    # 9 world units tall, a little more than the camera's 8
    TEXTURES.append(Texture(_path, _h / 9.0, (SpriteDef("background_" + _key, 0, 0, _w, _h, CENTRE),),
                            max_size=4096 if max(_w, _h) > 2048 else 2048))


def imported_textures():
    return [t.path for t in TEXTURES]


# ----------------------------------------------------------------------------
# Refs (computed without touching disk, apart from reading guids and pixels)
# ----------------------------------------------------------------------------

def relative(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def texture_guid(path):
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return re.search(r"^guid: (\w+)", meta.read_text(), re.M).group(1)
    return unity_ids.new_guid(relative(path))


def sprite_internal_id(texture_path, name):
    return unity_ids.internal_id(relative(texture_path) + "#" + name)


def resolved_rect(texture_path, sprite):
    """(x, y_from_top, w, h) after trimming to visible pixels, if asked."""
    if not sprite.trim or not Path(texture_path).exists():
        return sprite.x, sprite.y, sprite.w, sprite.h
    alpha = np.array(Image.open(texture_path).convert("RGBA"))[:, :, 3]
    region = alpha[sprite.y:sprite.y + sprite.h, sprite.x:sprite.x + sprite.w]
    ys, xs = np.nonzero(region)
    return (sprite.x + int(xs.min()), sprite.y + int(ys.min()),
            int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1))


def _refs():
    refs = {}
    for texture in TEXTURES:
        guid = texture_guid(texture.path)
        for sprite in texture.sprites:
            x, y, w, h = resolved_rect(texture.path, sprite)
            refs[sprite.name] = SpriteRef(texture.path, sprite.name, guid,
                                          sprite_internal_id(texture.path, sprite.name),
                                          texture.ppu, w, h, sprite.pivot)
    return refs


SPRITES = _refs()


def _tiles():
    tiles = {}
    names = [s.name for t in TEXTURES if t.path in (FLOOR, WATER_SHEET) for s in t.sprites if s.name != "water_body" and not s.name.endswith("_soil")]
    for name in names:
        path = TILE_DIR / (name + ".asset")
        collider = 0 if name.startswith("water") else 2
        tiles[name] = TileRef(path, unity_ids.new_guid(relative(path)), SPRITES[name], collider)
    return tiles


TILES = _tiles()
PROPS = {name: ref for name, ref in SPRITES.items()
         if name not in TILES and not name.startswith("background_")}
BACKGROUNDS = {key: SPRITES["background_" + key] for key in BACKGROUND_FILES}


# ----------------------------------------------------------------------------
# Writing
# ----------------------------------------------------------------------------

def fmt(v):
    return np.format_float_positional(np.float32(v), trim="-")


def _sprite_block(texture, sprite, height):
    x, y, w, h = resolved_rect(texture.path, sprite)
    iid = sprite_internal_id(texture.path, sprite.name)
    left, bottom, right, top = sprite.border
    return (
        "    - serializedVersion: 2\n"
        "      name: %s\n"
        "      rect:\n"
        "        serializedVersion: 2\n"
        "        x: %d\n"
        "        y: %d\n"
        "        width: %d\n"
        "        height: %d\n"
        "      alignment: 9\n"
        "      pivot: {x: %s, y: %s}\n"
        "      border: {x: %d, y: %d, z: %d, w: %d}\n"
        "      customData: \n"
        "      outline: []\n"
        "      physicsShape: []\n"
        "      tessellationDetail: -1\n"
        "      bones: []\n"
        "      spriteID: %s\n"
        "      internalID: %d\n"
        "      vertices: []\n"
        "      indices: \n"
        "      edges: []\n"
        "      weights: []\n"
        % (sprite.name, x, height - y - h, w, h, fmt(sprite.pivot[0]), fmt(sprite.pivot[1]),
           left, bottom, right, top, unity_ids.sprite_id(iid), iid))


def write_texture_meta(texture):
    meta = Path(str(texture.path) + ".meta")
    text = meta.read_text()
    height = Image.open(texture.path).size[1]

    names = [s.name for s in texture.sprites]
    ids = {n: sprite_internal_id(texture.path, n) for n in names}

    table = "".join("  - first:\n      213: %d\n    second: %s\n" % (ids[n], n) for n in names)
    text = re.sub(r"(  internalIDToNameTable:)(?: \[\])?\n(?:  - first:\n      213: -?\d+\n    second: .*?\n)*",
                  lambda m: m.group(1) + "\n" + table, text, count=1)

    blocks = "".join(_sprite_block(texture, s, height) for s in texture.sprites)
    text, n = re.subn(r"(    sprites:)(?: \[\])?\n(?:    - serializedVersion: 2\n.*?      weights: \[\]\n)*(    outline: \[\]\n)",
                      lambda m: m.group(1) + "\n" + blocks + m.group(2), text, count=1, flags=re.S)
    assert n == 1, meta

    table = "".join("      %s: %d\n" % (n, ids[n]) for n in sorted(names))
    text, n = re.subn(r"(    nameFileIdTable:)(?: \{\})?\n(?:      .*?: -?\d+\n)*",
                      lambda m: m.group(1) + "\n" + table, text, count=1)
    assert n == 1, meta

    text = re.sub(r"(\n    filterMode: )\d+", r"\g<1>0", text)
    text = re.sub(r"(\n    textureCompression: )\d+", r"\g<1>0", text)
    text = re.sub(r"(\n  spriteMode: )\d+", r"\g<1>2", text)
    text = re.sub(r"(\n  spriteMeshType: )\d+", r"\g<1>0", text)
    text = re.sub(r"(\n  spritePixelsToUnits: )\S+", r"\g<1>%s" % fmt(texture.ppu), text)
    text = re.sub(r"(\n  maxTextureSize: )\d+", r"\g<1>%d" % texture.max_size, text)
    text = re.sub(r"(\n    maxTextureSize: )\d+", r"\g<1>%d" % texture.max_size, text)
    text = re.sub(r"(\n  enableMipMap: |\n    enableMipMap: )\d+", r"\g<1>0", text)
    meta.write_text(text)


def write_tile(tile):
    tile.path.parent.mkdir(parents=True, exist_ok=True)
    tile.path.write_text(
        "%%YAML 1.1\n%%TAG !u! tag:unity3d.com,2011:\n--- !u!114 &11400000\nMonoBehaviour:\n"
        "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n  m_GameObject: {fileID: 0}\n"
        "  m_Enabled: 1\n  m_EditorHideFlags: 0\n"
        "  m_Script: {fileID: 13312, guid: 0000000000000000e000000000000000, type: 0}\n"
        "  m_Name: %s\n  m_EditorClassIdentifier: \n  m_Sprite: %s\n"
        "  m_Color: {r: 1, g: 1, b: 1, a: 1}\n"
        "  m_Transform:\n    e00: 1\n    e01: 0\n    e02: 0\n    e03: 0\n    e10: 0\n    e11: 1\n"
        "    e12: 0\n    e13: 0\n    e20: 0\n    e21: 0\n    e22: 1\n    e23: 0\n    e30: 0\n"
        "    e31: 0\n    e32: 0\n    e33: 1\n"
        "  m_InstancedGameObject: {fileID: 0}\n  m_Flags: 1\n  m_ColliderType: %d\n"
        % (tile.path.stem, tile.sprite.yaml(), tile.collider))
    Path(str(tile.path) + ".meta").write_text(
        "fileFormatVersion: 2\nguid: %s\nNativeFormatImporter:\n  externalObjects: {}\n"
        "  mainObjectFileID: 11400000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n" % tile.guid)


def write_folder_meta(folder):
    meta = Path(str(folder) + ".meta")
    if not meta.exists():
        meta.write_text("fileFormatVersion: 2\nguid: %s\nfolderAsset: yes\nDefaultImporter:\n"
                        "  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
                        % unity_ids.new_guid(relative(folder)))


def _save_piece(image, path):
    """Save a generated level-piece image, with a sprite meta the first time."""
    PIECES_DIR.mkdir(parents=True, exist_ok=True)
    write_folder_meta(PIECES_DIR)
    image.save(path)
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        template = Path(str(PLATFORMER / "sun.png") + ".meta").read_text()
        meta.write_text(re.sub(r"^guid: \w+", "guid: " + unity_ids.new_guid(relative(path)),
                               template, count=1, flags=re.M))


def make_signpost():
    """A small wooden signpost built from the drive's plank pixels."""
    other = Image.open(OTHER).convert("RGBA")
    plank = other.crop((32, 192, 64, 198))                  # 32 x 6 board
    sign = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    post = other.crop((40, 192, 44, 198)).resize((4, 18), Image.NEAREST)
    sign.alpha_composite(post, (14, 14))
    sign.alpha_composite(plank, (0, 2))
    sign.alpha_composite(plank, (0, 7))
    sign.alpha_composite(plank.crop((2, 0, 30, 6)), (2, 12))
    _save_piece(sign, SIGNPOST_PNG)


def make_stone_block():
    """The drive's rough block recoloured to grey stone, for the rocks that rain wears away."""
    block = np.array(Image.open(OTHER).convert("RGBA").crop((192, 96, 256, 160)))
    for old, new in STONE_COLOURS.items():
        block[np.all(block[..., :3] == old, axis=-1), :3] = new
    _save_piece(Image.fromarray(block, "RGBA"), STONE_PNG)


def make_goal_flag():
    """The game's exit flag with its green cloth turned yellow, keeping the shading; the pole stays white."""
    flag = np.array(Image.open(EXIT_FLAG_PNG).convert("RGBA")).astype(int)
    r, g, b = flag[..., 0], flag[..., 1], flag[..., 2]
    green = (g > r + 20) & (g > b + 20)
    flag[green, 0] = np.minimum(255, g[green] * 115 // 100)
    flag[green, 1] = g[green] * 95 // 100
    flag[green, 2] = r[green] * 30 // 100
    _save_piece(Image.fromarray(flag.astype(np.uint8), "RGBA"), GOAL_FLAG_PNG)


def main():
    make_signpost()
    make_stone_block()
    make_goal_flag()
    for texture in TEXTURES:
        write_texture_meta(texture)
    (ROOT / "Assets/Tiles").mkdir(exist_ok=True)
    write_folder_meta(ROOT / "Assets/Tiles")
    TILE_DIR.mkdir(exist_ok=True)
    write_folder_meta(TILE_DIR)
    for tile in TILES.values():
        write_tile(tile)
    print("textures: %d, sprites: %d, tiles: %d" % (len(TEXTURES), len(SPRITES), len(TILES)))


if __name__ == "__main__":
    main()
