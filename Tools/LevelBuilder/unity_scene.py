"""Reads a Unity scene file back, for the checks in test_levels.py and for
render.py. Positions and ground are worked out from the file itself, so the
checks see what Unity will load, not what the builder meant to write.
"""
import re
from pathlib import Path

import yaml

try:
    Loader = yaml.CSafeLoader
except AttributeError:  # pragma: no cover
    Loader = yaml.SafeLoader

ROOT = Path(__file__).resolve().parents[2]
LAYER_GROUND = 3
LAYER_WALL = 6
SOLID_LAYERS = (LAYER_GROUND, LAYER_WALL)
ALIGN = {0: (.5, .5), 1: (0, 1), 2: (.5, 1), 3: (1, 1), 4: (0, .5), 5: (1, .5), 6: (0, 0), 7: (.5, 0), 8: (1, 0)}

_DOC = re.compile(r"^--- !u!(\d+) &(-?\d+)( stripped)?\n+(\w+):\n(.*?)(?=^--- |\Z)", re.S | re.M)
_REF = re.compile(r"\{fileID: (-?\d+)(?:, guid: (\w+), type: \d+)?\}")


def guid_index(root=ROOT):
    """guid -> asset path, for every .meta under Assets."""
    index = {}
    for meta in (Path(root) / "Assets").rglob("*.meta"):
        m = re.search(r"^guid: (\w+)", meta.read_text(errors="replace"), re.M)
        if m:
            index[m.group(1)] = Path(str(meta)[:-5])
    return index


_IMAGE = {".png", ".jpg", ".jpeg", ".psd", ".tga", ".gif", ".bmp"}


def asset_has_file_id(path, file_id):
    """Whether Unity can find object `file_id` inside the asset at `path`."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".cs":
        return file_id == 11500000
    if suffix in _IMAGE:
        if file_id in (2800000, 21300000):
            meta = Path(str(path) + ".meta").read_text()
            return file_id == 2800000 or "spriteMode: 1" in meta
        meta = Path(str(path) + ".meta").read_text()
        return re.search(r"(?m)(internalID|second): %d$" % file_id, meta) is not None or \
            re.search(r"(?m)^\s+- first:\s*\n\s+213: %d$" % file_id, meta) is not None
    if path.is_dir():
        return False
    text = path.read_text(errors="replace")
    return re.search(r"(?m)^--- !u!\d+ &%d( stripped)?$" % file_id, text) is not None


_SPRITE_CACHE = {}


def sprite_info(file_id, guid, index):
    """(texture path, rect (x, y-from-bottom, w, h) in pixels, pivot (0..1), pixels per unit,
    border (left, bottom, right, top) in pixels) or None."""
    key = (file_id, guid)
    if key in _SPRITE_CACHE:
        return _SPRITE_CACHE[key]
    result = None
    path = index.get(guid)
    if path is not None and path.suffix.lower() == ".png":
        meta = yaml.load(Path(str(path) + ".meta").read_text(), Loader=Loader)["TextureImporter"]
        ppu = meta.get("spritePixelsToUnits", 100)
        if file_id == 21300000:
            from PIL import Image
            w, h = Image.open(path).size
            align = meta.get("alignment", 0)
            pivot = (meta["spritePivot"]["x"], meta["spritePivot"]["y"]) if align == 9 else ALIGN[align]
            b = meta.get("spriteBorder") or {"x": 0, "y": 0, "z": 0, "w": 0}
            result = (path, (0, 0, w, h), pivot, ppu, (b["x"], b["y"], b["z"], b["w"]))
        else:
            for s in (meta.get("spriteSheet") or {}).get("sprites") or []:
                if s.get("internalID") == file_id:
                    r = s["rect"]
                    align = s.get("alignment", 0)
                    pivot = (s["pivot"]["x"], s["pivot"]["y"]) if align == 9 else ALIGN[align]
                    b = s.get("border") or {"x": 0, "y": 0, "z": 0, "w": 0}
                    result = (path, (r["x"], r["y"], r["width"], r["height"]), pivot, ppu,
                              (b["x"], b["y"], b["z"], b["w"]))
                    break
    _SPRITE_CACHE[key] = result
    return result


class Doc:
    def __init__(self, class_id, file_id, type_name, body):
        self.class_id = class_id
        self.file_id = file_id
        self.type_name = type_name
        self.body = body
        self._data = None

    @property
    def data(self):
        if self._data is None:
            self._data = yaml.load(self.body, Loader=Loader) or {}
        return self._data


class Behaviour:
    def __init__(self, scene, doc):
        self.scene = scene
        self.doc = doc

    def field(self, name):
        return self.doc.data[name]

    @property
    def owner(self):
        return self.doc.data["m_GameObject"]["fileID"]

    def owner_position(self):
        return self.scene.world_position(self.owner)


class Ground:
    """Solid ground as axis-aligned boxes (tile cells and box colliders on the Ground layer)."""

    def __init__(self, boxes):
        self.boxes = boxes      # (left, bottom, right, top)

    def tops_at(self, x):
        """Every surface top at x: the top of each box at x that no other box covers."""
        hits = [b for b in self.boxes if b[0] <= x < b[2]]
        tops = set()
        for b in hits:
            above = b[3] + 1e-4
            if not any(o[1] <= above < o[3] for o in hits):
                tops.add(round(b[3], 4))
        return sorted(tops)

    def top_at(self, x):
        tops = self.tops_at(x)
        return max(tops) if tops else None

    def lowest_bottom(self):
        return min(b[1] for b in self.boxes)


class SceneFile:
    def __init__(self, path):
        self.path = Path(path)
        self.text = self.path.read_text()
        self.docs = {}
        for m in _DOC.finditer(self.text):
            doc = Doc(int(m.group(1)), int(m.group(2)), m.group(4), m.group(5))
            self.docs[doc.file_id] = doc
        self._scripts = {}

    # --- references -------------------------------------------------------

    def references(self):
        for m in _REF.finditer(self.text):
            yield int(m.group(1)), m.group(2)

    def script_guids(self):
        return {d.data["m_Script"]["guid"] for d in self.docs.values() if d.class_id == 114}

    # --- objects ----------------------------------------------------------

    def objects(self):
        return [d for d in self.docs.values() if d.class_id == 1]

    def object_named(self, name):
        found = [d for d in self.objects() if d.data["m_Name"] == name]
        assert len(found) == 1, "%d objects named %r" % (len(found), name)
        return found[0]

    def components(self, go_doc):
        return [self.docs[c["component"]["fileID"]] for c in go_doc.data["m_Component"]]

    def transform_of(self, go_id):
        return next(c for c in self.components(self.docs[go_id]) if c.class_id == 4)

    def world_position(self, go_id):
        """World (x, y) of an object, following its parents (scale and translation; no rotation)."""
        t = self.transform_of(go_id).data
        x, y = t["m_LocalPosition"]["x"], t["m_LocalPosition"]["y"]
        parent = t["m_Father"]["fileID"]
        while parent:
            p = self.docs[parent].data
            x = p["m_LocalPosition"]["x"] + x * p["m_LocalScale"]["x"]
            y = p["m_LocalPosition"]["y"] + y * p["m_LocalScale"]["y"]
            parent = p["m_Father"]["fileID"]
        return x, y

    def world_scale(self, go_id):
        t = self.transform_of(go_id).data
        sx, sy = t["m_LocalScale"]["x"], t["m_LocalScale"]["y"]
        parent = t["m_Father"]["fileID"]
        while parent:
            p = self.docs[parent].data
            sx *= p["m_LocalScale"]["x"]
            sy *= p["m_LocalScale"]["y"]
            parent = p["m_Father"]["fileID"]
        return sx, sy

    def script_guid(self, name):
        if name not in self._scripts:
            meta = ROOT / "Assets/Scripts" / (name + ".cs.meta")
            self._scripts[name] = re.search(r"^guid: (\w+)", meta.read_text(), re.M).group(1)
        return self._scripts[name]

    def behaviours(self, script):
        guid = self.script_guid(script)
        return [Behaviour(self, d) for d in self.docs.values()
                if d.class_id == 114 and d.data["m_Script"].get("guid") == guid]

    def behaviour_on(self, go_id, script):
        guid = self.script_guid(script)
        for c in self.components(self.docs[go_id]):
            if c.class_id == 114 and c.data["m_Script"].get("guid") == guid:
                return Behaviour(self, c)
        return None

    def doc(self, ref):
        """The document a {fileID: N} reference points to."""
        return self.docs[ref["fileID"]]

    def box_bounds(self, doc):
        """(left, bottom, right, top) of a BoxCollider2D in world units."""
        go = doc.data["m_GameObject"]["fileID"]
        x, y = self.world_position(go)
        sx, sy = self.world_scale(go)
        w, h = doc.data["m_Size"]["x"] * abs(sx), doc.data["m_Size"]["y"] * abs(sy)
        cx, cy = x + doc.data["m_Offset"]["x"] * sx, y + doc.data["m_Offset"]["y"] * sy
        return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2

    def collider_bounds(self, go_id):
        box = next(c for c in self.components(self.docs[go_id]) if c.class_id == 61)
        return self.box_bounds(box)

    def sprite_bounds(self, go_id, index=None):
        """(left, bottom, right, top) of the object's SpriteRenderer in world units."""
        index = index if index is not None else _index()
        r = next(c for c in self.components(self.docs[go_id]) if c.class_id == 212).data
        info = sprite_info(r["m_Sprite"]["fileID"], r["m_Sprite"]["guid"], index)
        _, rect, pivot, ppu, _ = info
        x, y = self.world_position(go_id)
        sx, sy = self.world_scale(go_id)
        if r.get("m_DrawMode", 0):
            w, h = r["m_Size"]["x"], r["m_Size"]["y"]
        else:
            w, h = rect[2] / ppu, rect[3] / ppu
        w, h = w * abs(sx), h * abs(sy)
        left, bottom = x - pivot[0] * w, y - pivot[1] * h
        return left, bottom, left + w, bottom + h

    def spots_between(self, left, right):
        return [b for b in self.behaviours("CloudSpot") if left <= b.owner_position()[0] <= right]

    def walls(self):
        return self._boxes((LAYER_WALL,), ())

    def spot(self, name):
        go = self.object_named(name)
        b = self.behaviour_on(go.file_id, "CloudSpot")
        assert b is not None, "%s has no CloudSpot" % name
        x, y = self.world_position(go.file_id)

        class Spot:
            pass
        s = Spot()
        s.x, s.y, s.width, s.height, s.kind = x, y, b.field("width"), b.field("height"), b.field("kind")
        return s

    def camera_edges(self):
        cams = self.behaviours("CameraMovement")
        assert len(cams) == 1
        return cams[0].field("levelLeftEdge"), cams[0].field("levelRightEdge")

    # --- ground -----------------------------------------------------------

    def tilemaps(self):
        """(go_id, cell size, origin x, origin y, cells {(cx, cy): tile guid}) for each Tilemap."""
        out = []
        for d in self.docs.values():
            if d.class_id != 1839735485:
                continue
            go = d.data["m_GameObject"]["fileID"]
            parent = self.transform_of(go).data["m_Father"]["fileID"]
            grid = next(c for c in self.components(self.docs[self.docs[parent].data["m_GameObject"]["fileID"]])
                        if c.class_id == 156049354)
            cell = grid.data["m_CellSize"]["x"]
            ox, oy = self.world_position(go)
            assets = [a["m_Data"]["guid"] for a in d.data["m_TileAssetArray"]]
            cells = {(e["first"]["x"], e["first"]["y"]): assets[e["second"]["m_TileIndex"]]
                     for e in d.data["m_Tiles"]}
            out.append((go, cell, ox, oy, cells))
        return out

    def ground(self, index=None, exclude=()):
        """What the player can stand on or bump into: Ground tiles and Ground and Wall box colliders."""
        index = index if index is not None else _index()
        boxes = []
        solid_tiles = {}
        for go, cell, ox, oy, cells in self.tilemaps():
            go_doc = self.docs[go]
            if go_doc.data["m_Layer"] != LAYER_GROUND or go in exclude:
                continue
            if not any(c.class_id == 19719996 and c.data["m_Enabled"] for c in self.components(go_doc)):
                continue
            for (cx, cy), guid in cells.items():
                if guid not in solid_tiles:
                    text = index[guid].read_text()
                    solid_tiles[guid] = int(re.search(r"m_ColliderType: (\d+)", text).group(1)) != 0
                if solid_tiles[guid]:
                    boxes.append((ox + cx * cell, oy + cy * cell, ox + (cx + 1) * cell, oy + (cy + 1) * cell))
        boxes += self._boxes(SOLID_LAYERS, exclude)
        return Ground(boxes)

    def _boxes(self, layers, exclude):
        boxes = []
        for go_doc in self.objects():
            if go_doc.data["m_Layer"] not in layers or not go_doc.data["m_IsActive"] or go_doc.file_id in exclude:
                continue
            for c in self.components(go_doc):
                if c.class_id != 61 or not c.data["m_Enabled"] or c.data["m_IsTrigger"]:
                    continue
                boxes.append(self.box_bounds(c))
        return boxes


_INDEX = []


def _index():
    if not _INDEX:
        _INDEX.append(guid_index())
    return _INDEX[0]
