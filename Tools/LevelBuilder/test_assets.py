"""Checks that the imported drive art is sliced the way the levels expect."""
import re
from pathlib import Path

import yaml

import assets


def sprites_in_meta(texture):
    """name -> (rect, internal ID) for every sprite in a texture's meta."""
    text = Path(str(texture) + ".meta").read_text()
    out = {}
    for m in re.finditer(
            r"      name: (.*?)\n      rect:\n        serializedVersion: 2\n"
            r"        x: (-?[\d.]+)\n        y: (-?[\d.]+)\n        width: ([\d.]+)\n        height: ([\d.]+)\n"
            r".*?      internalID: (-?\d+)\n", text, re.S):
        name, x, y, w, h, iid = m.groups()
        out[name] = ((float(x), float(y), float(w), float(h)), int(iid))
    return out


def name_file_ids(texture):
    text = Path(str(texture) + ".meta").read_text()
    block = re.search(r"    nameFileIdTable:\n((?:      .*: -?\d+\n)+)", text).group(1)
    return {int(v) for v in re.findall(r": (-?\d+)\n", block)}


def test_tiles_slice_on_the_16px_grid():
    assert assets.TILES, "no tiles defined"
    for key, tile in assets.TILES.items():
        sprites = sprites_in_meta(tile.sprite.texture)
        assert tile.sprite.name in sprites, key
        (x, y, w, h), iid = sprites[tile.sprite.name]
        assert (w, h) == (16, 16), key
        assert x % 16 == 0 and y % 16 == 0, key
        assert iid == tile.sprite.file_id, key


def test_tile_assets_point_at_real_sprites():
    for key, tile in assets.TILES.items():
        doc = yaml.safe_load(re.sub(r"^%TAG.*\n|^--- !u!\d+ &\d+\n", "",
                                    tile.path.read_text(), flags=re.M).replace("%YAML 1.1\n", ""))
        sprite = doc["MonoBehaviour"]["m_Sprite"]
        assert sprite["guid"] == tile.sprite.guid, key
        assert sprite["fileID"] in name_file_ids(tile.sprite.texture), key
        meta = Path(str(tile.path) + ".meta").read_text()
        assert "guid: " + tile.guid in meta, key


def test_backgrounds_and_props_point_at_real_sprites():
    for key, ref in list(assets.BACKGROUNDS.items()) + list(assets.PROPS.items()):
        assert ref.texture.exists(), key
        assert ref.file_id in name_file_ids(ref.texture), key
        assert "guid: " + ref.guid in Path(str(ref.texture) + ".meta").read_text(), key


def test_imported_textures_are_crisp_and_tileable():
    for texture in assets.imported_textures():
        meta = Path(str(texture) + ".meta").read_text()
        assert "    filterMode: 0\n" in meta, texture
        assert "    textureCompression: 1\n" not in meta, texture
        assert "  spriteMeshType: 0\n" in meta, texture   # full rect, so tiled drawing works
