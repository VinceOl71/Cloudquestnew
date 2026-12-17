"""Writes Unity scene files (YAML) without the editor.

A Scene holds GameObjects; each has a Transform and components. File IDs are
derived from the scene name and each object's path, so rebuilding gives the
same file. Components can refer to each other through `ref()` objects that
are resolved when the scene is written.
"""
import math
import re
from pathlib import Path

import numpy as np

import unity_ids

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "Assets/Scripts"

# URP's Sprite-Lit-Default material, as the existing scenes use it
SPRITE_MATERIAL = "{fileID: 2100000, guid: a97c105638bdf8b4a8650670310a4cd3, type: 2}"

LAYER_DEFAULT, LAYER_GROUND, LAYER_WATER, LAYER_WALL = 0, 3, 4, 6


def fmt(v):
    """A float as Unity writes it: shortest text that reads back as the same 32-bit float."""
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int):
        return str(v)
    s = np.format_float_positional(np.float32(v), trim="-")
    return "0" if s in ("-0", "") else s


class Vec2(tuple):
    def __new__(cls, x, y):
        return super().__new__(cls, (x, y))

    def yaml(self):
        return "{x: %s, y: %s}" % (fmt(self[0]), fmt(self[1]))


class Vec3(tuple):
    def __new__(cls, x, y, z=0.0):
        return super().__new__(cls, (x, y, z))

    def yaml(self):
        return "{x: %s, y: %s, z: %s}" % (fmt(self[0]), fmt(self[1]), fmt(self[2]))


class Color(tuple):
    def __new__(cls, r, g, b, a=1.0):
        return super().__new__(cls, (r, g, b, a))

    def yaml(self):
        return "{r: %s, g: %s, b: %s, a: %s}" % tuple(fmt(c) for c in self)


class LayerMask:
    def __init__(self, bits):
        self.bits = bits

    def block(self, indent):
        pad = " " * indent
        return "\n%sserializedVersion: 2\n%sm_Bits: %d" % (pad, pad, self.bits)


class Raw:
    """Text written as is (an asset reference such as a SpriteRef.yaml())."""

    def __init__(self, text):
        self.text = text

    def yaml(self):
        return self.text


WHITE = Color(1, 1, 1, 1)
EVERYTHING = LayerMask(4294967295)


def yaml_string(s):
    if s == "":
        return ""
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 .,!?'()/\-]*", s) and not s.endswith(" "):
        return s
    return "'" + s.replace("'", "''") + "'"


class Component:
    """A component document. `body(go_id)` returns the YAML lines under the type name."""

    def __init__(self, class_id, type_name, fields):
        self.class_id = class_id
        self.type_name = type_name
        self.fields = fields          # list of (name, value) after the standard header
        self.file_id = None
        self.owner = None
        self.header = True            # m_ObjectHideFlags ... m_GameObject
        self.pre = []                 # fields Unity writes before the header (serializedVersion)

    def ref(self):
        return _Ref(self)

    def render(self):
        lines = [render_field(name, value, 2) for name, value in self.pre]
        if self.header:
            lines += ["  m_ObjectHideFlags: 0", "  m_CorrespondingSourceObject: {fileID: 0}",
                      "  m_PrefabInstance: {fileID: 0}", "  m_PrefabAsset: {fileID: 0}",
                      "  m_GameObject: {fileID: %d}" % self.owner.go_id]
        for name, value in self.fields:
            lines.append(render_field(name, value, 2))
        return "--- !u!%d &%d\n%s:\n%s\n" % (self.class_id, self.file_id, self.type_name, "\n".join(lines))


class RawComponent(Component):
    """A component copied from the template scene; its fileID references are remapped on write."""

    def __init__(self, class_id, type_name, body, old_id):
        super().__init__(class_id, type_name, [])
        self.body = body
        self.old_id = old_id

    def set(self, field, value):
        text = value.yaml() if hasattr(value, "yaml") else fmt(value) if not isinstance(value, str) else value
        self.body, n = re.subn(r"(?m)^(  %s:) .*$" % re.escape(field), lambda m: m.group(1) + " " + text,
                               self.body, count=1)
        assert n == 1, field
        return self

    def get(self, field):
        return re.search(r"(?m)^  %s: (.*)$" % re.escape(field), self.body).group(1)

    def render(self):
        return "--- !u!%d &%d\n%s:\n%s" % (self.class_id, self.file_id, self.type_name, self.body)


class _Ref:
    def __init__(self, target):
        self.target = target

    def yaml(self):
        target = self.target
        if isinstance(target, GameObject):
            return "{fileID: %d}" % target.go_id
        return "{fileID: %d}" % target.file_id


def render_field(name, value, indent):
    pad = " " * indent
    if isinstance(value, LayerMask):
        return "%s%s:%s" % (pad, name, value.block(indent + 2))
    if isinstance(value, (list, tuple)) and not hasattr(value, "yaml"):
        if not value:
            return "%s%s: []" % (pad, name)
        items = []
        for item in value:
            if isinstance(item, dict):
                first = True
                for k, v in item.items():
                    line = render_field(k, v, indent + 2).lstrip()
                    items.append("%s%s %s" % (pad, "-" if first else " ", line))
                    first = False
            else:
                items.append("%s- %s" % (pad, scalar(item)))
        return "%s%s:\n%s" % (pad, name, "\n".join(items))
    if isinstance(value, dict):
        inner = "\n".join(render_field(k, v, indent + 2) for k, v in value.items())
        return "%s%s:\n%s" % (pad, name, inner)
    text = scalar(value)
    return "%s%s: %s" % (pad, name, text) if text != "" else "%s%s: " % (pad, name)


def scalar(value):
    if value is None:
        return "{fileID: 0}"
    if hasattr(value, "yaml"):
        return value.yaml()
    if isinstance(value, str):
        return yaml_string(value)
    return fmt(value)


class GameObject:
    def __init__(self, scene, name, path, pos, layer, tag, parent, scale, rotation_z, active):
        self.scene = scene
        self.name = name
        self.path = path
        self.pos = Vec3(*pos) if len(pos) == 3 else Vec3(pos[0], pos[1], 0.0)
        self.layer = layer
        self.tag = tag
        self.parent = parent
        self.scale = Vec3(*scale) if len(scale) == 3 else Vec3(scale[0], scale[1], 1.0)
        self.rotation_z = rotation_z
        self.active = active
        self.children = []
        self.components = []
        self.go_id = unity_ids.file_id(scene.name, path, "go")
        self.tf_id = unity_ids.file_id(scene.name, path, "tf")
        if parent is not None:
            parent.children.append(self)

    def ref(self):
        return _Ref(self)

    def transform_ref(self):
        return Raw("{fileID: %d}" % self.tf_id)

    def add(self, component):
        component.owner = self
        component.file_id = unity_ids.file_id(self.scene.name, self.path, "c%d" % len(self.components),
                                              component.type_name)
        self.components.append(component)
        return component

    @property
    def world(self):
        x, y, z = self.pos
        p = self.parent
        while p is not None:
            x = p.pos[0] + x * p.scale[0]
            y = p.pos[1] + y * p.scale[1]
            z = p.pos[2] + z
            p = p.parent
        return x, y, z

    def render(self):
        comps = [self.tf_id] + [c.file_id for c in self.components]
        go = ("--- !u!1 &%d\nGameObject:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
              "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n  serializedVersion: 6\n"
              "  m_Component:\n%s\n  m_Layer: %d\n  m_Name: %s\n  m_TagString: %s\n  m_Icon: {fileID: 0}\n"
              "  m_NavMeshLayer: 0\n  m_StaticEditorFlags: 0\n  m_IsActive: %d\n"
              % (self.go_id, "\n".join("  - component: {fileID: %d}" % c for c in comps), self.layer,
                 yaml_string(self.name), self.tag, 1 if self.active else 0))
        half = math.radians(self.rotation_z) / 2
        children = ("\n" + "\n".join("  - {fileID: %d}" % c.tf_id for c in self.children)) if self.children else " []"
        tf = ("--- !u!4 &%d\nTransform:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
              "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n  m_GameObject: {fileID: %d}\n"
              "  serializedVersion: 2\n  m_LocalRotation: {x: 0, y: 0, z: %s, w: %s}\n  m_LocalPosition: %s\n"
              "  m_LocalScale: %s\n  m_ConstrainProportionsScale: 0\n  m_Children:%s\n  m_Father: {fileID: %d}\n"
              "  m_LocalEulerAnglesHint: {x: 0, y: 0, z: %s}\n"
              % (self.tf_id, self.go_id, fmt(math.sin(half)), fmt(math.cos(half)), self.pos.yaml(),
                 self.scale.yaml(), children, self.parent.tf_id if self.parent else 0, fmt(self.rotation_z)))
        return go + "\n" + tf + "\n" + "\n".join(c.render() for c in self.components)


class Scene:
    def __init__(self, name, settings_docs):
        self.name = name
        self.settings_docs = settings_docs     # OcclusionCulling, Render, Lightmap, NavMesh docs from the template
        self.objects = []
        self.remap = {}                       # template fileID -> new fileID
        self._paths = set()

    def add_object(self, name, pos=(0, 0, 0), components=(), parent=None, layer=0, tag="Untagged",
                   scale=(1, 1, 1), rotation_z=0.0, active=True):
        base = (parent.path + "/" if parent else "") + name
        path, n = base, 2
        while path in self._paths:
            path, n = "%s #%d" % (base, n), n + 1
        self._paths.add(path)
        obj = GameObject(self, name, path, pos, layer, tag, parent, scale, rotation_z, active)
        for c in components:
            obj.add(c)
        self.objects.append(obj)
        return obj

    def text(self):
        out = ["%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"]
        out += self.settings_docs
        for obj in self.objects:
            out.append(obj.render())
        roots = [o for o in self.objects if o.parent is None]
        out.append("--- !u!1660057539 &9223372036854775807\nSceneRoots:\n  m_ObjectHideFlags: 0\n  m_Roots:\n%s\n"
                   % "\n".join("  - {fileID: %d}" % o.tf_id for o in roots))
        text = "\n".join(s.rstrip("\n") + "\n" for s in out[1:])
        text = out[0] + text
        if self.remap:
            def swap(m):
                old = int(m.group(1))
                return "{fileID: %d}" % self.remap.get(old, old)
            # only bare local references; asset references carry a guid and are left alone
            text = re.sub(r"\{fileID: (-?\d+)\}", swap, text)
        return text

    def write(self, path):
        Path(path).write_text(self.text())

    def prefab_text(self):
        """The objects as a prefab asset: no scene settings, one root."""
        roots = [o for o in self.objects if o.parent is None]
        assert len(roots) == 1, "a prefab has one root"
        out = "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
        out += "\n".join(o.render().rstrip("\n") for o in self.objects) + "\n"
        return out


# ----------------------------------------------------------------------------
# Component builders
# ----------------------------------------------------------------------------

def script_guid(name):
    meta = SCRIPTS / (name + ".cs.meta")
    return re.search(r"^guid: (\w+)", meta.read_text(), re.M).group(1)


def behaviour(script, fields=(), namespace="CloudQuest", enabled=True):
    """A MonoBehaviour for one of the game's scripts. fields: list of (name, value)."""
    ident = "Assembly-CSharp::%s%s" % (namespace + "." if namespace else "", script)
    head = [("m_Enabled", 1 if enabled else 0), ("m_EditorHideFlags", 0),
            ("m_Script", Raw("{fileID: 11500000, guid: %s, type: 3}" % script_guid(script))),
            ("m_Name", ""), ("m_EditorClassIdentifier", ident)]
    c = Component(114, "MonoBehaviour", head + list(fields))
    c.script = script
    return c


_RENDERER_COMMON = [
    ("m_CastShadows", 0), ("m_ReceiveShadows", 0), ("m_DynamicOccludee", 1), ("m_StaticShadowCaster", 0),
    ("m_MotionVectors", 1), ("m_LightProbeUsage", 1), ("m_ReflectionProbeUsage", 1), ("m_RayTracingMode", 0),
    ("m_RayTraceProcedural", 0), ("m_RayTracingAccelStructBuildFlagsOverride", 0),
    ("m_RayTracingAccelStructBuildFlags", 1), ("m_SmallMeshCulling", 1), ("m_ForceMeshLod", -1),
    ("m_MeshLodSelectionBias", 0), ("m_RenderingLayerMask", 1), ("m_RendererPriority", 0),
    ("m_Materials", [Raw(SPRITE_MATERIAL)]),
    ("m_StaticBatchInfo", {"firstSubMesh": 0, "subMeshCount": 0}), ("m_StaticBatchRoot", None),
    ("m_ProbeAnchor", None), ("m_LightProbeVolumeOverride", None), ("m_ScaleInLightmap", 1),
    ("m_ReceiveGI", 1), ("m_PreserveUVs", 0), ("m_IgnoreNormalsForChartDetection", 0), ("m_ImportantGI", 0),
    ("m_StitchLightmapSeams", 1), ("m_SelectedEditorRenderState", 0), ("m_MinimumChartSize", 4),
    ("m_AutoUVMaxDistance", 0.5), ("m_AutoUVMaxAngle", 89), ("m_LightmapParameters", None),
    ("m_GlobalIlluminationMeshLod", 0), ("m_SortingLayerID", 0), ("m_SortingLayer", 0),
]


def sprite(sprite_ref, order=0, color=WHITE, tiled_size=None, flip_x=False, enabled=True):
    """A SpriteRenderer. tiled_size (w, h) in local units draws the sprite tiled (9-slice aware)."""
    size = Vec2(*tiled_size) if tiled_size else Vec2(*sprite_ref.size)
    fields = [("m_Enabled", 1 if enabled else 0)] + _RENDERER_COMMON + [
        ("m_SortingOrder", order), ("m_MaskInteraction", 0), ("m_Sprite", Raw(sprite_ref.yaml())),
        ("m_Color", Color(*color)), ("m_FlipX", 1 if flip_x else 0), ("m_FlipY", 0),
        ("m_DrawMode", 2 if tiled_size else 0), ("m_Size", size), ("m_AdaptiveModeThreshold", 0.5),
        ("m_SpriteTileMode", 0), ("m_WasSpriteAssigned", 1), ("m_SpriteSortPoint", 0)]
    c = Component(212, "SpriteRenderer", fields)
    c.sprite_ref = sprite_ref
    c.pre = [("serializedVersion", 2)]
    return c


def _collider_common(enabled=True, trigger=False):
    return [("m_Enabled", 1 if enabled else 0), ("serializedVersion", 3), ("m_Density", 1),
            ("m_Material", None), ("m_IncludeLayers", LayerMask(0)), ("m_ExcludeLayers", LayerMask(0)),
            ("m_LayerOverridePriority", 0), ("m_ForceSendLayers", EVERYTHING),
            ("m_ForceReceiveLayers", EVERYTHING), ("m_ContactCaptureLayers", EVERYTHING),
            ("m_CallbackLayers", EVERYTHING), ("m_IsTrigger", 1 if trigger else 0), ("m_UsedByEffector", 0)]


def box(size, offset=(0, 0), trigger=False, enabled=True, composite=0):
    fields = _collider_common(enabled, trigger) + [
        ("m_CompositeOperation", composite), ("m_CompositeOrder", 0), ("m_Offset", Vec2(*offset)),
        ("m_SpriteTilingProperty", {"border": Raw("{x: 0, y: 0, z: 0, w: 0}"), "pivot": Vec2(0.5, 0.5),
                                    "oldSize": Vec2(*size), "newSize": Vec2(*size),
                                    "adaptiveTilingThreshold": 0.5, "drawMode": 0, "adaptiveTiling": 0}),
        ("m_AutoTiling", 0), ("m_Size", Vec2(*size)), ("m_EdgeRadius", 0)]
    c = Component(61, "BoxCollider2D", fields)
    c.size, c.offset, c.trigger, c.enabled = size, offset, trigger, enabled
    return c


def rigidbody(body_type=2, gravity=1.0, freeze_rotation=True):
    """body_type: 0 dynamic, 1 kinematic, 2 static."""
    fields = [("m_BodyType", body_type), ("m_Simulated", 1),
              ("m_UseFullKinematicContacts", 0), ("m_UseAutoMass", 0), ("m_Mass", 1), ("m_LinearDamping", 0),
              ("m_AngularDamping", 0.05), ("m_GravityScale", gravity), ("m_Material", None),
              ("m_IncludeLayers", LayerMask(0)), ("m_ExcludeLayers", LayerMask(0)), ("m_Interpolate", 0),
              ("m_SleepingMode", 1), ("m_CollisionDetection", 0), ("m_Constraints", 4 if freeze_rotation else 0)]
    c = Component(50, "Rigidbody2D", fields)
    c.pre = [("serializedVersion", 5)]
    c.body_type = body_type
    return c


def grid(cell=0.5):
    return Component(156049354, "Grid", [
        ("m_Enabled", 1), ("m_CellSize", Vec3(cell, cell, 0)), ("m_CellGap", Vec3(0, 0, 0)),
        ("m_CellLayout", 0), ("m_CellSwizzle", 0)])


_IDENTITY = {"e00": 1, "e01": 0, "e02": 0, "e03": 0, "e10": 0, "e11": 1, "e12": 0, "e13": 0,
             "e20": 0, "e21": 0, "e22": 1, "e23": 0, "e30": 0, "e31": 0, "e32": 0, "e33": 1}


def tilemap(cells, color=WHITE):
    """A Tilemap. cells: dict[(cx, cy)] -> assets.TileRef; color tints every tile."""
    tiles = sorted({t.path: t for t in cells.values()}.values(), key=lambda t: t.path.name)
    tile_index = {t.path: i for i, t in enumerate(tiles)}
    sprites = sorted({t.sprite.yaml(): t.sprite for t in tiles}.values(), key=lambda s: s.name)
    sprite_index = {s.yaml(): i for i, s in enumerate(sprites)}
    counts_t = {t.path: 0 for t in tiles}
    counts_s = {s.yaml(): 0 for s in sprites}
    entries = []
    for (cx, cy) in sorted(cells, key=lambda c: (c[1], c[0])):
        t = cells[(cx, cy)]
        counts_t[t.path] += 1
        counts_s[t.sprite.yaml()] += 1
        entries.append({"first": Vec3(cx, cy, 0), "second": {
            "serializedVersion": 2, "m_TileIndex": tile_index[t.path], "m_TileSpriteIndex": sprite_index[t.sprite.yaml()],
            "m_TileMatrixIndex": 0, "m_TileColorIndex": 0, "m_TileObjectToInstantiateIndex": 65535,
            "dummyAlignment": 0, "m_AllTileFlags": 1073741825}})
    xs = [c[0] for c in cells] or [0]
    ys = [c[1] for c in cells] or [0]
    fields = [
        ("m_Enabled", 1),
        ("m_Tiles", entries),
        ("m_AnimatedTiles", Raw("{}")),
        ("m_TileAssetArray", [{"m_RefCount": counts_t[t.path], "m_Data": Raw(t.yaml())} for t in tiles]),
        ("m_TileSpriteArray", [{"m_RefCount": counts_s[s.yaml()], "m_Data": Raw(s.yaml())} for s in sprites]),
        ("m_TileMatrixArray", [{"m_RefCount": len(cells), "m_Data": dict(_IDENTITY)}] if cells else []),
        ("m_TileColorArray", [{"m_RefCount": len(cells), "m_Data": WHITE}] if cells else []),
        ("m_TileObjectToInstantiateArray", []),
        ("m_AnimationFrameRate", 1),
        ("m_Color", Color(*color)),
        ("m_Origin", Vec3(min(xs), min(ys), 0)),
        ("m_Size", Vec3(max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, 1)),
        ("m_TileAnchor", Vec3(0.5, 0.5, 0)),
        ("m_TileOrientation", 0),
        ("m_TileOrientationMatrix", dict(_IDENTITY)),
    ]
    c = Component(1839735485, "Tilemap", fields)
    c.cells = cells
    return c


def tilemap_renderer(order=0):
    fields = [("m_Enabled", 1)] + [f for f in _RENDERER_COMMON if f[0] not in ("m_DynamicOccludee",)] + [
        ("m_DynamicOccludee", 0), ("m_SortingOrder", order), ("m_ChunkSize", Vec3(32, 32, 32)),
        ("m_ChunkCullingBounds", Vec3(0, 0, 0)), ("m_MaxChunkCount", 16), ("m_MaxFrameAge", 16),
        ("m_SortOrder", 0), ("m_Mode", 0), ("m_DetectChunkCullingBounds", 0), ("m_MaskInteraction", 0)]
    return Component(483693784, "TilemapRenderer", fields)


def tilemap_collider():
    fields = _collider_common() + [
        ("m_CompositeOperation", 1), ("m_CompositeOrder", 0), ("m_Offset", Vec2(0, 0)),
        ("m_MaximumTileChangeCount", 1000), ("m_ExtrusionFactor", 0), ("m_UseDelaunayMesh", 0)]
    return Component(19719996, "TilemapCollider2D", fields)


def composite_collider():
    fields = _collider_common() + [
        ("m_CompositeOperation", 0), ("m_CompositeOrder", 0), ("m_Offset", Vec2(0, 0)),
        ("m_GeometryType", 0), ("m_GenerationType", 0), ("m_EdgeRadius", 0),
        ("m_ColliderPaths", []), ("m_CompositePaths", {"m_Paths": []}),
        ("m_VertexDistance", 0.0005), ("m_OffsetDistance", 0.000005), ("m_UseDelaunayMesh", 0)]
    return Component(66, "CompositeCollider2D", fields)
