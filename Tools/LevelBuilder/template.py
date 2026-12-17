"""Copies the camera, light, player and level controller out of the old
Level1.unity (kept in template/), so every new level starts from the set-up
the game already runs with. Their components are copied as text; references
between them are remapped to the new scene's fileIDs when it is written.
"""
import re
from pathlib import Path

import scene as sc

TEMPLATE = Path(__file__).resolve().parent / "template/Level1.unity"

_DOC = re.compile(r"--- !u!(\d+) &(-?\d+)\n+([A-Za-z0-9]+):\n(.*?)(?=^--- |\Z)", re.S | re.M)


def _docs():
    text = TEMPLATE.read_text()
    return {int(m.group(2)): (int(m.group(1)), m.group(3), m.group(4)) for m in _DOC.finditer(text)}


DOCS = _docs()


def settings_docs():
    """The scene-wide settings (occlusion, render, lightmap, navmesh), copied verbatim."""
    out = []
    for fid in (1, 2, 3, 4):
        class_id, type_name, body = DOCS[fid]
        out.append("--- !u!%d &%d\n%s:\n%s" % (class_id, fid, type_name, body))
    return out


def _find_object(name):
    for fid, (class_id, _, body) in DOCS.items():
        if class_id == 1 and re.search(r"(?m)^  m_Name: %s$" % re.escape(name), body):
            return fid, body
    raise KeyError(name)


def _vec(body, field):
    m = re.search(r"(?m)^  %s: \{x: (\S+), y: (\S+), z: (\S+)\}" % field, body)
    return tuple(float(v) for v in m.groups())


def copy_object(scene, name, pos=None, parent=None):
    """Adds a copy of the template object `name` to the scene. Returns (GameObject, {type: [RawComponent]})."""
    go_id, body = _find_object(name)
    layer = int(re.search(r"(?m)^  m_Layer: (\d+)", body).group(1))
    tag = re.search(r"(?m)^  m_TagString: (.*)$", body).group(1)
    comp_ids = [int(c) for c in re.findall(r"- component: \{fileID: (-?\d+)\}", body)]

    transform_id = next(c for c in comp_ids if DOCS[c][0] == 4)
    t_body = DOCS[transform_id][2]
    old_pos = _vec(t_body, "m_LocalPosition")
    scale = _vec(t_body, "m_LocalScale")

    obj = scene.add_object(name, pos if pos is not None else old_pos, parent=parent, layer=layer, tag=tag,
                           scale=scale)
    scene.remap[go_id] = obj.go_id
    scene.remap[transform_id] = obj.tf_id

    by_type = {}
    for cid in comp_ids:
        class_id, type_name, c_body = DOCS[cid]
        if class_id == 4:
            continue
        comp = sc.RawComponent(class_id, type_name, c_body, cid)
        obj.add(comp)
        scene.remap[cid] = comp.file_id
        key = type_name
        if class_id == 114:
            ident = re.search(r"(?m)^  m_EditorClassIdentifier: (.*)$", c_body)
            if ident and "::" in ident.group(1):
                key = ident.group(1).split("::")[1].split(".")[-1]
        by_type.setdefault(key, []).append(comp)
    return obj, by_type
